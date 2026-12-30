from functools import wraps
from django.db import OperationalError
from rest_framework.response import Response

def retry_on_database_unavailable(view):
    """Leave transaction rollback to Django and let clients resynchronize."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        try:
            return view(*args, **kwargs)
        except OperationalError:
            return Response({'detail':'Database temporarily unavailable; refresh match state before retrying.'},status=503)
    return wrapped
