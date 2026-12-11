from django.contrib import admin

from .models import BatchJob, BatchResult, ModelVersion, Prediction


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    """Read-only: model versions are created by the seed command, not by hand."""

    list_display = ("name", "kind", "is_active", "test_accuracy", "fresh_accuracy", "created_at")
    list_filter = ("kind", "is_active")
    search_fields = ("name",)

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "category", "confidence", "short_text", "model_version", "created_at")
    list_filter = ("category", "model_version")
    search_fields = ("user__username", "category")
    fields = ("user", "short_text", "word_count", "category", "confidence", "probabilities",
              "warnings", "model_version", "created_at")
    readonly_fields = fields  # the full text is never shown in the admin

    @admin.display(description="Text (first 80 characters)")
    def short_text(self, obj):
        return obj.text[:80]

    def has_add_permission(self, request):
        return False


class BatchResultInline(admin.TabularInline):
    model = BatchResult
    extra = 0
    can_delete = False
    fields = readonly_fields = ("row_number", "text_preview", "category", "confidence", "error")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(BatchJob)
class BatchJobAdmin(admin.ModelAdmin):
    list_display = ("filename", "user", "status", "total_rows", "done_rows", "error_rows", "created_at")
    list_filter = ("status",)
    search_fields = ("filename", "user__username")
    inlines = [BatchResultInline]


@admin.register(BatchResult)
class BatchResultAdmin(admin.ModelAdmin):
    list_display = ("job", "row_number", "category", "confidence", "error")
    list_filter = ("category",)
    search_fields = ("text_preview", "job__filename")
