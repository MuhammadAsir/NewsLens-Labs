from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from .models import Prediction


@login_required
def prediction_detail(request, pk):
    # for_user: someone else's prediction gives 404 (not 403), so ids of other users are not revealed.
    prediction = get_object_or_404(Prediction.objects.for_user(request.user).select_related("model_version"), pk=pk)
    probabilities = sorted(prediction.probabilities.items(), key=lambda item: item[1], reverse=True)
    return render(request, "predictor/prediction_detail.html", {
        "prediction": prediction,
        "probabilities": [(name, round(value * 100, 1)) for name, value in probabilities],
        "confidence_percent": round(prediction.confidence * 100, 1),
    })
