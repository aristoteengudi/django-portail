import msal
from django.conf import settings

_app = None


def app():
    global _app
    if _app is None:
        _app = msal.ConfidentialClientApplication(settings.CLIENT_ID, client_credential=settings.CLIENT_SECRET,
                                                  authority=f"https://login.microsoftonline.com/{settings.TENANT_ID}")
    return _app


def scopes():
    return ["https://graph.microsoft.com/Sites.Read.All"] if settings.MODE == "graph" else ["User.Read"]
