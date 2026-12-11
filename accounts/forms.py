from django.contrib.auth.forms import UserCreationForm


class RegisterForm(UserCreationForm):
    """Django's sign-up form (username + two passwords) plus an optional email."""

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")
