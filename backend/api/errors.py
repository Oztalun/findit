"""Every error response is {"detail": "<Korean message>"}."""

from rest_framework import exceptions, views


def _first_message(detail):
    if isinstance(detail, dict):
        return _first_message(next(iter(detail.values())))
    if isinstance(detail, list):
        return _first_message(detail[0])
    return str(detail)


def exception_handler(exc, context):
    response = views.exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, exceptions.ValidationError):
        response.data = {"detail": _first_message(exc.detail)}
    return response
