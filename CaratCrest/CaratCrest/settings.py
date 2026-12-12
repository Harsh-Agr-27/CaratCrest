"""
Django settings for CaratCrest project.

Generated for Django 6.1 and configured for local development and Vercel
serverless deployment.
"""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = lambda *args, **kwargs: False


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


# Quick-start development settings
# On Vercel, prefer the environment variables configured in the project.
# Locally we keep convenient defaults so `runserver` works out of the box.

IS_VERCEL = os.getenv("VERCEL") == "1"

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or os.getenv(
    "SECRET_KEY",
    "django-insecure-10+ngnwjgfr@#g6(qsvc@9e3q38qk7cpr_fv-6mm$+z#lhwig=",
)

DEBUG = os.getenv("DEBUG", "False" if IS_VERCEL else "True").lower() in (
    "1",
    "true",
    "yes",
    "on",
)


def _split_csv_env(name, default=""):
    raw = os.getenv(name, default)
    return [value.strip() for value in raw.split(",") if value.strip()]


ALLOWED_HOSTS = _split_csv_env("ALLOWED_HOSTS", "127.0.0.1,localhost,.vercel.app")

# Vercel provides the deployment/production hostnames at runtime.
for _host_env in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
    _host = os.getenv(_host_env, "").strip()
    if _host and _host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_host)

CSRF_TRUSTED_ORIGINS = _split_csv_env(
    "CSRF_TRUSTED_ORIGINS",
    "https://*.vercel.app,http://127.0.0.1:8000,http://localhost:8000",
)

_vercel_url = os.getenv("VERCEL_URL", "").strip()
if _vercel_url:
    _origin = f"https://{_vercel_url}"
    if _origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_origin)

_vercel_prod_url = os.getenv("VERCEL_PROJECT_PRODUCTION_URL", "").strip()
if _vercel_prod_url:
    _origin = f"https://{_vercel_prod_url}"
    if _origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_origin)


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "loans",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "CaratCrest.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "CaratCrest.wsgi.application"


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases
#
# Priority:
#   1. DATABASE_URL (preferred on Vercel / Supabase)
#   2. DB_ENGINE + DB_* discrete variables (legacy/local)

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

if DATABASE_URL:
    import dj_database_url

    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=int(os.getenv("DB_CONN_MAX_AGE", "600")),
            conn_health_checks=True,
        )
    }

    _db_host = (DATABASES["default"].get("HOST") or "").lower()
    _db_options = DATABASES["default"].setdefault("OPTIONS", {})

    # Supabase Postgres requires TLS.
    if _db_host.endswith(".supabase.co") or _db_host.endswith(".supabase.com"):
        _db_options.setdefault("sslmode", "require")

    # Allow an explicit override (e.g. DB_SSLMODE=require/disable).
    _db_sslmode = os.getenv("DB_SSLMODE", "").strip()
    if _db_sslmode:
        _db_options["sslmode"] = _db_sslmode

    # Supavisor transaction pooler (port 6543) does not support server-side
    # cursors. Keep connections short-lived when using the pooler.
    _db_port = str(DATABASES["default"].get("PORT") or "")
    if _db_port == "6543" or os.getenv("DB_POOLER", "").lower() in (
        "1",
        "true",
        "yes",
        "transaction",
    ):
        DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
        DATABASES["default"]["CONN_MAX_AGE"] = 0

    # NOTE: on Vercel, DATABASE_URL must use Supabase's shared pooler
    # (aws-<n>-<region>.pooler.supabase.com) because Vercel has no IPv6 egress
    # and db.<ref>.supabase.co only resolves to IPv6 (ENETUNREACH).
else:
    # Legacy/local fallback. Accept DB_ENGINE (documented in README) as well as
    # DATABASE_ENGINE. With no env vars at all this yields SQLite, which is what
    # README and the committed db.sqlite3 describe as the default.
    DATABASE_ENGINE = (
        os.getenv("DB_ENGINE") or os.getenv("DATABASE_ENGINE") or ""
    ).strip().lower()
    if not DATABASE_ENGINE:
        DATABASE_ENGINE = "postgresql" if os.getenv("DB_HOST") or os.getenv("DB_NAME") else "sqlite"

    if DATABASE_ENGINE == "postgresql":
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": os.environ.get("DB_NAME", "caratcrest"),
                "USER": os.environ.get("DB_USER", "caratcrest"),
                "PASSWORD": os.environ.get("DB_PASSWORD", ""),
                "HOST": os.environ.get("DB_HOST", "localhost"),
                "PORT": os.environ.get("DB_PORT", "5432"),
                "CONN_MAX_AGE": int(os.getenv("DB_CONN_MAX_AGE", "600")),
                "CONN_HEALTH_CHECKS": True,
            }
        }
        _db_sslmode = os.getenv("DB_SSLMODE", "").strip()
        _db_host = DATABASES["default"]["HOST"].lower()
        if _db_sslmode:
            DATABASES["default"].setdefault("OPTIONS", {})["sslmode"] = _db_sslmode
        elif _db_host.endswith(".supabase.co") or _db_host.endswith(".supabase.com"):
            DATABASES["default"].setdefault("OPTIONS", {})["sslmode"] = "require"
    elif DATABASE_ENGINE == "sqlite":
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": BASE_DIR / "db.sqlite3",
            }
        }
    else:
        raise ValueError(
            f"DB_ENGINE/DATABASE_ENGINE must be 'sqlite' or 'postgresql', got {DATABASE_ENGINE!r}."
        )


# Primary keys in existing migrations are BigAutoField.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}


# Behind Vercel's proxy the original scheme is forwarded.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# Only send secure cookies over HTTPS in production.
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}
