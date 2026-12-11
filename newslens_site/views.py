from django.db import connection
from django.http import JsonResponse


def healthz(request):
    """Used by Render to check the site is alive. Only touches the database, never the model."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})
