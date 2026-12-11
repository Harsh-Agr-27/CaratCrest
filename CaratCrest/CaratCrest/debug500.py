"""Temporary diagnostic middleware to surface 500 tracebacks. Remove after debugging."""

import os
import traceback

from django.http import HttpResponse


class Debug500Middleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            return self.get_response(request)
        except Exception:
            tb = traceback.format_exc()
            for key in ("DJANGO_SECRET_KEY", "SECRET_KEY", "DATABASE_URL", "DB_PASSWORD"):
                val = os.environ.get(key, "")
                if val and len(val) > 8:
                    tb = tb.replace(val, "***REDACTED***")
            return HttpResponse(tb, content_type="text/plain; charset=utf-8", status=500)
