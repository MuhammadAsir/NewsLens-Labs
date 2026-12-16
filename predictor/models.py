import os

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from .constants import CATEGORIES

CATEGORY_CHOICES = [(name, name) for name in CATEGORIES]


class ModelVersion(models.Model):
    """One trained model and the scores it got. Filled by a seed command, not by hand."""

    class Kind(models.TextChoices):
        LSTM = "lstm", "LSTM"
        LR = "lr", "Logistic Regression"

    name = models.CharField(max_length=100)  # exactly the "model" column of model_comparison.csv
    kind = models.CharField(max_length=4, choices=Kind.choices)
    test_accuracy = models.FloatField()
    test_macro_f1 = models.FloatField()
    fresh_accuracy = models.FloatField()
    fresh_macro_f1 = models.FloatField()
    artifact_sha256 = models.CharField(max_length=64)  # hash of the model file it came from
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["kind"], condition=Q(is_active=True), name="one_active_per_kind"),
        ]

    def __str__(self):
        return self.name


class PredictionQuerySet(models.QuerySet):
    def for_user(self, user):
        """Only this user's predictions. Always use this in views, never .all()."""
        return self.filter(user=user)


class Prediction(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.TextField()
    word_count = models.PositiveIntegerField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    confidence = models.FloatField()
    probabilities = models.JSONField()
    warnings = models.JSONField(default=list)
    model_version = models.ForeignKey(ModelVersion, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = PredictionQuerySet.as_manager()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(confidence__gte=0) & Q(confidence__lte=1), name="prediction_confidence_0_to_1"
            ),
        ]
        indexes = [
            models.Index(fields=["user", "-created_at"], name="pred_user_created_idx"),
            models.Index(fields=["user", "category", "-created_at"], name="pred_user_cat_created_idx"),
        ]

    def __str__(self):
        return f"{self.category} ({self.confidence:.2f}) for {self.user}"

    @property
    def category_key(self):
        """The data-cat value in app.css: first word in lower case ("International Affairs" -> "international")."""
        return self.category.split()[0].lower()

    @property
    def confidence_percent(self):
        return round(self.confidence * 100, 1)


def validate_basename(value):
    if os.path.basename(value) != value or "\\" in value:
        raise ValidationError("Use only the file name, without a folder path.")


class BatchJob(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    filename = models.CharField(max_length=255, validators=[validate_basename])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    total_rows = models.PositiveIntegerField(default=0)
    done_rows = models.PositiveIntegerField(default=0)
    error_rows = models.PositiveIntegerField(default=0)
    error_message = models.CharField(max_length=200, blank=True)  # short, safe to show to the user
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["user", "-created_at"], name="batch_user_created_idx")]

    def __str__(self):
        return f"{self.filename} ({self.status})"


class BatchResult(models.Model):
    job = models.ForeignKey(BatchJob, on_delete=models.CASCADE, related_name="results")
    row_number = models.PositiveIntegerField()
    text_preview = models.CharField(max_length=120)
    category = models.CharField(max_length=50, blank=True)  # empty when the row had an error
    confidence = models.FloatField(null=True, blank=True)  # empty when the row had an error
    error = models.CharField(max_length=200, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["job", "row_number"], name="one_result_per_row"),
        ]

    def __str__(self):
        return f"{self.job_id} row {self.row_number}: {self.category or 'error'}"

    @property
    def category_key(self):
        """The same data-cat value as Prediction.category_key ("" for an error row)."""
        return self.category.split()[0].lower() if self.category else ""

    @property
    def confidence_percent(self):
        return None if self.confidence is None else round(self.confidence * 100, 1)
