import os
from pathlib import Path
from urllib.parse import urlparse
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
env = lambda k, d="": os.getenv(k, d)

DEBUG = env("DEBUG") == "1"
SECRET_KEY = env("APP_SECRET")
if len(SECRET_KEY) < 32:
    raise ImproperlyConfigured("APP_SECRET doit contenir au moins 32 caractères (voir .env.example).")

# --- Microsoft Entra ID ---
TENANT_ID, CLIENT_ID, CLIENT_SECRET = env("TENANT_ID"), env("CLIENT_ID"), env("CLIENT_SECRET")
BASE_URL = env("BASE_URL", "http://localhost:8000").rstrip("/")
REDIRECT_URI = BASE_URL + "/callback"
MODE = env("MODE", "base")          # base | graph
PREFIXE_URL = env("PREFIXE_URL")
REDIRECTION_AUTO = env("REDIRECTION_AUTO", "1") == "1"
# --- Marque ---
ORGANISATION, NOM_PORTAIL, CONTACT_EMAIL = env("ORGANISATION", "Portail"), env("NOM_PORTAIL", "Portail"), env("CONTACT_EMAIL")
RECAPTCHA_SITE_KEY, RECAPTCHA_SECRET = env("RECAPTCHA_SITE_KEY"), env("RECAPTCHA_SECRET")
ADMIN_URL = env("ADMIN_URL", "gestion/").strip("/") + "/"

SECURE = BASE_URL.startswith("https://")
ALLOWED_HOSTS = [h.strip() for h in (env("ALLOWED_HOSTS") or urlparse(BASE_URL).hostname or "localhost").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [BASE_URL]

INSTALLED_APPS = ["django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions",
                  "django.contrib.messages", "django.contrib.staticfiles", "portal"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware",
              "django.contrib.sessions.middleware.SessionMiddleware", "django.middleware.common.CommonMiddleware",
              "django.middleware.csrf.CsrfViewMiddleware", "django.contrib.auth.middleware.AuthenticationMiddleware",
              "django.contrib.messages.middleware.MessageMiddleware", "django.middleware.clickjacking.XFrameOptionsMiddleware",
              "portal.middleware.PortalMiddleware"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True, "DIRS": [],
              "OPTIONS": {"context_processors": ["django.template.context_processors.request", "django.contrib.auth.context_processors.auth",
                                                 "django.contrib.messages.context_processors.messages", "portal.context.base"]}}]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": env("DB_PATH") or BASE_DIR / "db.sqlite3"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE, TIME_ZONE, USE_TZ = "fr", "Africa/Kinshasa", True

# --- Sessions : stockées en base, le navigateur ne reçoit qu'un identifiant ---
SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_NAME, SESSION_COOKIE_AGE = "portail", 8 * 3600
SESSION_COOKIE_HTTPONLY, SESSION_COOKIE_SAMESITE, SESSION_COOKIE_SECURE = True, "Lax", SECURE  # Lax : retour depuis Microsoft
CSRF_COOKIE_SECURE, CSRF_COOKIE_SAMESITE, CSRF_COOKIE_HTTPONLY = SECURE, "Lax", True
CSRF_FAILURE_VIEW = "portal.views.csrf_failure"
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_HSTS_SECONDS = 31536000 if SECURE else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE
SECURE_SSL_REDIRECT = env("SSL_REDIRECT") == "1"
if env("PROXY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

STATIC_URL, STATIC_ROOT = "static/", BASE_DIR / "staticfiles"
STATIC_ROOT.mkdir(exist_ok=True)
STORAGES = {"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"}}
WHITENOISE_USE_FINDERS = True
# LOGGING = {"version": 1, "disable_existing_loggers": False,
#            "handlers": {"console": {"class": "logging.StreamHandler"}},
#            "loggers": {"portal": {"handlers": ["console"], "level": "INFO"}}}
LOGGING = {"version": 1, "disable_existing_loggers": False,
           "handlers": {"console": {"class": "logging.StreamHandler"}},
           "loggers": {"portal": {"handlers": ["console"], "level": "INFO"},
                       "django.request": {"handlers": ["console"], "level": "ERROR"}}}
