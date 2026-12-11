from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

from .models import UserProfile


def is_analyst(user):
    """True for analysts and superusers. Guests are never analysts."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return UserProfile.objects.filter(user=user, role=UserProfile.Role.ANALYST).exists()


def analyst_required(view):
    """Guest -> login page. Logged-in non-analyst -> 403. Analyst -> the view."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not is_analyst(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper
