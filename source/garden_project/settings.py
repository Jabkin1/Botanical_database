from __future__ import annotations

import os
import secrets
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

# Prostředí: dev = lokální vývoj na SQLite; test/prod = cloudová instance na PostgreSQL.
APP_ENV = os.environ.get("APP_ENV", "dev").strip().lower()
if APP_ENV not in {"dev", "test", "prod"}:
    raise RuntimeError(f"APP_ENV must be dev, test or prod, not {APP_ENV!r}")
CLOUD_ENV = APP_ENV in {"test", "prod"}

DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR / "data")).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_PATH = Path(os.environ.get("DATABASE_PATH", DATA_DIR / "botanical_garden.sqlite3")).resolve()
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY and CLOUD_ENV:
    raise RuntimeError("SECRET_KEY must be set when APP_ENV is test or prod")
if not SECRET_KEY:
    secret_path = DATA_DIR / ".secret_key"
    if secret_path.exists():
        SECRET_KEY = secret_path.read_text(encoding="utf-8").strip()
    else:
        SECRET_KEY = secrets.token_urlsafe(48)
        secret_path.write_text(SECRET_KEY, encoding="utf-8")
        try:
            secret_path.chmod(0o600)
        except OSError:
            pass

DEBUG = os.environ.get("DEBUG", "false").lower() in {"1", "true", "yes"}
ALLOWED_HOSTS = [host.strip() for host in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if host.strip()]
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if origin.strip()]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "garden.apps.GardenConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "garden.middleware.GardenIdentityMiddleware",
]

ROOT_URLCONF = "garden_project.urls"
WSGI_APPLICATION = "garden_project.wsgi.application"
ASGI_APPLICATION = "garden_project.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.jinja2.Jinja2",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": False,
        "OPTIONS": {
            "environment": "garden.jinja2.environment",
            "context_processors": [
                "django.template.context_processors.request",
                "garden.context_processors.garden_context",
            ],
        },
    },
]

if CLOUD_ENV:
    _missing = [name for name in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD") if not os.environ.get(name)]
    if _missing:
        raise RuntimeError(f"APP_ENV={APP_ENV} needs PostgreSQL settings, missing: {', '.join(_missing)}")
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "HOST": os.environ["DB_HOST"],
            "PORT": os.environ.get("DB_PORT", "5432"),
            "NAME": os.environ["DB_NAME"],
            "USER": os.environ["DB_USER"],
            "PASSWORD": os.environ["DB_PASSWORD"],
            "CONN_MAX_AGE": 60,
            "CONN_HEALTH_CHECKS": True,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": DATABASE_PATH,
            "OPTIONS": {"timeout": 30},
        }
    }

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
LANGUAGE_CODE = "cs"
LANGUAGES = (("cs", "Čeština"), ("en", "English"))
TIME_ZONE = "Europe/Prague"
USE_I18N = False
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() in {"1", "true", "yes"}
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
MESSAGE_TAGS = {40: "error"}
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
