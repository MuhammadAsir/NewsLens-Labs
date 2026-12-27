"""One error shape for every API response: {"error": {"code": ..., "message": ...}}."""
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)  # DRF's own handler builds the response
    if response is None:
        return None  # not an API error, let Django show its 500 page

    code = exc.default_code if isinstance(exc, APIException) else "error"
    message = response.data.get("detail") if isinstance(response.data, dict) else None
    if message is None:
        message = response.data  # e.g. validation errors per field

    response.data = {"error": {"code": code, "message": message}}
    return response
