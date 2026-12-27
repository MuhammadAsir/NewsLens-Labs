"""Small display helpers for the sidebar (DESIGN.md U.5)."""
from django import template

register = template.Library()


@register.filter
def email_name(user):
    """The part of the user's email before "@"; the username when there is no email."""
    email = user.email or ""
    name = email.split("@", 1)[0] if "@" in email else ""
    return name or user.get_username()
