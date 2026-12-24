import os, sys, tempfile
from pathlib import Path
from .provision import BASE, HOME, MODE, install

if "test" in sys.argv:
    _temp = tempfile.TemporaryDirectory()
    HOME = Path(_temp.name)
    MODE = "test"
    install(HOME, MODE)
KEYS = HOME / "keys"
if (KEYS / "mode").read_text() != MODE:
    raise RuntimeError("Incorrect private directory for mode")
SECRET_KEY = (KEYS / "django").read_text()
if len(SECRET_KEY) < 60:
    raise RuntimeError("Missing secret")
DEBUG = False
HTTPS = MODE in ("lab", "hosted")
ALLOWED_HOSTS = (
    [os.environ["SV_HOST"]] if HTTPS else ["127.0.0.1", "localhost", "testserver"]
)
if HTTPS:
    CSRF_TRUSTED_ORIGINS = ["https://" + ALLOWED_HOSTS[0]]
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = 3600
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = False
SECURE_SSL_REDIRECT = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = HTTPS
SESSION_COOKIE_HTTPONLY = CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = CSRF_COOKIE_SAMESITE = "Strict"
SESSION_COOKIE_AGE = 8 * 3600
SESSION_COOKIE_NAME = "sv_" + MODE
CSRF_COOKIE_NAME = "csrf_" + MODE
IDLE = 900
ATTEMPTS = 5
COOLDOWN = 600
PENDING = 300
SECURE_REFERRER_POLICY = "same-origin"
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "vault",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "vault.guard.Headers",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
CSRF_FAILURE_VIEW = "vault.guard.csrf_failure"
ROOT_URLCONF = "vault.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "vault.guard.context",
            ]
        },
    }
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": HOME / "vault.sqlite3",
        "OPTIONS": {"timeout": 12, "transaction_mode": "IMMEDIATE"},
        "TEST": {"NAME": HOME / "checks.sqlite3"},
    }
}
AUTH_USER_MODEL = "vault.User"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.Argon2PasswordHasher"]
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation." + name + "Validator",
        "OPTIONS": opts,
    }
    for name, opts in [
        ("MinimumLength", {"min_length": 12}),
        ("UserAttributeSimilarity", {}),
        ("CommonPassword", {}),
        ("NumericPassword", {}),
    ]
]
USE_TZ = True
TIME_ZONE = "UTC"
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE / "static"]
STATIC_ROOT = HOME / "static"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FILES = 1
FILE_UPLOAD_TEMP_DIR = str(HOME / "files")
FILE_UPLOAD_PERMISSIONS = 0o600
# Avoid exception emails with request data. Service events carry only IDs.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"quiet": {"class": "logging.NullHandler"}},
    "loggers": {
        "django.request": {"handlers": ["quiet"], "propagate": False},
        "django.security": {"handlers": ["quiet"], "propagate": False},
    },
}
