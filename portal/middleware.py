from django.conf import settings
from .i18n import LANG


class PortalMiddleware:
    """Langue (FR/EN) et en-têtes de sécurité (CSP stricte hors administration)."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        q, c = request.GET.get("lang"), request.COOKIES.get("lang")
        request.set_lang = q if q in LANG else None
        request.lang = request.set_lang or (c if c in LANG else "fr")
        resp = self.get_response(request)
        if not request.path.lstrip("/").startswith(settings.ADMIN_URL):
            rc = bool(settings.RECAPTCHA_SITE_KEY)

            resp["Content-Security-Policy"] = """default-src 'self' https:; script-src 'self' 'unsafe-inline' 'unsafe-eval' https://www.google.com https://www.gstatic.com https://login.microsoftonline.com https://msauth.net https://msftauth.net; style-src * 'unsafe-inline'; img-src * data:; font-src * data:; frame-src 'self' https://www.google.com https://login.microsoftonline.com; frame-ancestors 'none'; form-action 'self' https://login.microsoftonline.com;"""

        resp["Cache-Control"] = "no-store"
        if request.set_lang:
            resp.set_cookie("lang", request.set_lang, httponly=True, samesite="Lax", secure=settings.SECURE)
        return resp
