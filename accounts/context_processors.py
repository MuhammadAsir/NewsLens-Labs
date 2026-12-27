from .permissions import is_analyst


def roles(request):
    """Give every template the existing is_analyst() answer (used by the drawer)."""
    return {"is_analyst": is_analyst(request.user)}
