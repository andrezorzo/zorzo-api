"""Django settings. Fails fast when DATABASE_URL is missing or DASH_CACHE_TTL is invalid.

One module for both processes of the dashboard image: the public pages and, with `DASH_ADMIN=on`, the owner's
admin (LLD "3. Security", admin). The admin's apps and context processors are installed in both, since
`migrate` runs Django's admin checks; its session, CSRF, auth and message middleware run only in the admin
process, the session's before `CommonMiddleware` (see MIDDLEWARE), so no public response sets a cookie or
varies on `Cookie`.
"""

import os
from pathlib import Path

import dj_database_url
from csp.constants import NONE, SELF

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DASH_CACHE_TTL_S = 60  # LLD "9. Values and configuration"

APP_ENV = os.environ.get("APP_ENV", "production")
DEBUG = APP_ENV == "local"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "local-only-not-secret" if DEBUG else "")
if not SECRET_KEY:
    raise RuntimeError("DJANGO_SECRET_KEY is required outside APP_ENV=local")

_database_url = os.environ.get("DATABASE_URL")
if not _database_url:
    raise RuntimeError("DATABASE_URL is required")

DATABASES = {"default": dj_database_url.parse(_database_url)}
# Read by the retention command (LLD "6.11 Retention") and, for the budget's cap and cutoff, by the served
# pages once at start (`wsgi.py`). The default is the repository's file, wherever the process runs from
# (gunicorn serves with `--chdir apps/dashboard`).
LIMITS_FILE = Path(os.environ.get("LIMITS_FILE", BASE_DIR.parent.parent / "config" / "limits.yaml"))
# Read by `/dash/` for the active chain (F02-T07), by the API's rule (LLD "Configuration"): the variable, else
# config/models.local.yaml with APP_ENV=local, else config/models.yaml (blank counts as unset: the API can't
# start on one). A relative path is read from the repository root, where the API runs (`/app` in the image),
# not from gunicorn's `--chdir apps/dashboard`, so both read the same file. An unreadable file never fails a
# page.
_models_file = Path(
    os.environ.get("MODELS_FILE")
    or ("config/models.local.yaml" if APP_ENV == "local" else "config/models.yaml")
)
MODELS_FILE = _models_file if _models_file.is_absolute() else BASE_DIR.parent.parent / _models_file
# The snapshot pull (LLD "7. Background processes"). The key is UptimeRobot's read-only key, a secret of the
# env file; unset or blank skips the pull. Django's error reporter masks settings whose name holds `KEY`.
UPTIMEROBOT_API_KEY = os.environ.get("UPTIMEROBOT_API_KEY", "").strip() or None
UPTIMEROBOT_MONITOR_ID = os.environ.get("UPTIMEROBOT_MONITOR_ID", "").strip() or None
UPTIMEROBOT_ENDPOINT = os.environ.get("UPTIMEROBOT_ENDPOINT", "").strip() or "https://api.uptimerobot.com/v3"
# Its LangSmith source (F03-T06): the key the API traces with, a secret of the env file; unset or blank skips
# it, and a key without a project fails it.
LANGSMITH_API_KEY = os.environ.get("LANGSMITH_API_KEY", "").strip() or None
LANGSMITH_PROJECT = os.environ.get("LANGSMITH_PROJECT", "").strip() or None
LANGSMITH_ENDPOINT = os.environ.get("LANGSMITH_ENDPOINT", "").strip() or "https://api.smith.langchain.com"
# `on` makes this the admin process, serving only `/dash/admin/`; unset or anything else serves only the
# public pages, which have no admin route (LLD "9. Values and configuration").
DASH_ADMIN = os.environ.get("DASH_ADMIN") == "on"
# The admin's own cookie names, not Django's `sessionid` and `csrftoken`: cookies don't keep ports apart, so
# any other Django app on 127.0.0.1 would read and overwrite the admin's (LLD "3. Security", admin). Only the
# admin process runs the middleware that reads and sets them.
SESSION_COOKIE_NAME = "zorzo_admin_session"
CSRF_COOKIE_NAME = "zorzo_admin_csrf"
# The admin's messages (the removal's confirmation) live in its session, so it sets no generic `messages`
# cookie either; read only where the message middleware runs, after the session's.
MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
INSTALLED_APPS = [
    # No autodiscovery: the owner's admin site (`data.admin.owner_site`) is the only admin, so the user and
    # group admins `django.contrib.auth` registers on the default site exist nowhere.
    "django.contrib.admin.apps.SimpleAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "csp",
    "data",
    "pages",
]
# The admin's session, CSRF, auth and message middleware run only in the admin process: on an empty or short
# session cookie Django deletes it, and on a malformed CSRF cookie it sets a new one, each with `Vary: Cookie`,
# which on a public page would reach the edge cache. In Django's documented order: Session before Common, so
# Common's APPEND_SLASH redirect (`/dash/admin`) keeps the session's `Set-Cookie` and `Vary: Cookie`; the
# others after it. WhiteNoise stays right after Security, so a static file never gets a cookie. Every admin
# view, its login and logout are also `csrf_protect`ed by Django (`AdminSite.admin_view`, `LoginView`,
# `LogoutView`).
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",  # nosniff, Referrer-Policy: same-origin
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *(["django.contrib.sessions.middleware.SessionMiddleware"] if DASH_ADMIN else []),
    "django.middleware.common.CommonMiddleware",
    *(
        [
            "django.middleware.csrf.CsrfViewMiddleware",
            "django.contrib.auth.middleware.AuthenticationMiddleware",
            "django.contrib.messages.middleware.MessageMiddleware",
        ]
        if DASH_ADMIN
        else []
    ),
    "django.middleware.clickjacking.XFrameOptionsMiddleware",  # X-Frame-Options: DENY
    "csp.middleware.CSPMiddleware",
]
# The public process serves no admin route, so the admin's checks for the middleware above don't apply there
# (`django/contrib/admin/checks.py`: E408 auth, E409 messages, E410 sessions).
SILENCED_SYSTEM_CHECKS = [] if DASH_ADMIN else ["admin.E408", "admin.E409", "admin.E410"]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],  # the admin's header without the password change link
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]
# Django's four standard validators, checked by `createsuperuser` and `changepassword` (LLD "3. Security").
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
# The pages load only the dashboard's own files: no inline script or style, no CDN (F02-T01).
CONTENT_SECURITY_POLICY = {
    "DIRECTIVES": {
        "default-src": [SELF],
        "script-src": [SELF],
        "style-src": [SELF],
        "font-src": [SELF],
        "img-src": [SELF],
        "object-src": [NONE],
        "base-uri": [NONE],
        "form-action": [SELF],
        "frame-ancestors": [NONE],
    }
}
STATIC_URL = "/dash/static/"
STATIC_ROOT = Path(os.environ.get("STATIC_ROOT", BASE_DIR / "staticfiles"))
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
LANGUAGE_CODE = "en"
LANGUAGES = [("pt", "Português"), ("en", "English")]  # the switcher's order, as in the prototype
USE_I18N = True
LOCALE_PATHS = [BASE_DIR / "pages" / "locale"]

_dash_cache_ttl = os.environ.get("DASH_CACHE_TTL", str(DEFAULT_DASH_CACHE_TTL_S))
if not _dash_cache_ttl.isdigit() or int(_dash_cache_ttl) <= 0:
    raise RuntimeError("DASH_CACHE_TTL must be a whole number of seconds above zero")
# The `max-age` every page sends; the edge cache honors it (LLD "Dashboard pages").
DASH_CACHE_TTL = int(_dash_cache_ttl)
ALLOWED_HOSTS = (
    ["*"]
    if DEBUG
    else [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h.strip()]
)
USE_TZ = True
TIME_ZONE = "UTC"
ROOT_URLCONF = "rag_dashboard.admin_urls" if DASH_ADMIN else "rag_dashboard.urls"
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "root": {"level": os.environ.get("LOG_LEVEL", "INFO").upper()},
    # At info they log every request URL (LLD "3. Logs").
    "loggers": {"httpx": {"level": "WARNING"}, "httpcore": {"level": "WARNING"}},
}
