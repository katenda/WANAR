from pathlib import Path

import environ
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, True),
    EMBEDDING_DIMENSIONS=(int, 768),
    RAG_CHUNK_SIZE=(int, 1000),
    RAG_CHUNK_OVERLAP=(int, 150),
    RAG_EMBED_BATCH_SIZE=(int, 32),
    RAG_TOP_K=(int, 8),
    RAG_MIN_SCORE=(float, 0.50),
    RAG_MAX_CONTEXT_CHARS=(int, 24000),
    RAG_KEYWORD_MIN_SCORE=(float, 0.35),
)

environ.Env.read_env(ROOT_DIR / ".env")

SECRET_KEY = env.str("DJANGO_SECRET_KEY", default=get_random_secret_key())
DEBUG = env.bool("DJANGO_DEBUG")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "accounts",
    "rag",
]

AUTH_USER_MODEL = "accounts.Learner"
AUTHENTICATION_BACKENDS = [
    "accounts.backends.LearnerAuthBackend",
    "django.contrib.auth.backends.ModelBackend",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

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

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# SQLite is the zero-config default. Set POSTGRES_DB to use PostgreSQL instead.
if env.str("POSTGRES_DB", default=""):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env.str("POSTGRES_DB"),
            "USER": env.str("POSTGRES_USER", default="wanar"),
            "PASSWORD": env.str("POSTGRES_PASSWORD", default="wanar"),
            "HOST": env.str("POSTGRES_HOST", default="127.0.0.1"),
            "PORT": env.str("POSTGRES_PORT", default="5434"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 4},
    },
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/Los_Angeles"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# OpenAI (GPT)
OPENAI_API_KEY = env.str("OPENAI_API_KEY", default="")
OPENAI_CHAT_MODEL = env.str("OPENAI_CHAT_MODEL", default="gpt-4o-mini")
OPENAI_EMBEDDING_MODEL = env.str("OPENAI_EMBEDDING_MODEL", default="text-embedding-3-small")
EMBEDDING_DIMENSIONS = env.int("EMBEDDING_DIMENSIONS")
RAG_CHUNK_SIZE = env.int("RAG_CHUNK_SIZE")
RAG_CHUNK_OVERLAP = env.int("RAG_CHUNK_OVERLAP")
RAG_EMBED_BATCH_SIZE = env.int("RAG_EMBED_BATCH_SIZE")
RAG_TOP_K = env.int("RAG_TOP_K")
RAG_MIN_SCORE = env.float("RAG_MIN_SCORE")
RAG_MAX_CONTEXT_CHARS = env.int("RAG_MAX_CONTEXT_CHARS")
RAG_KEYWORD_MIN_SCORE = env.float("RAG_KEYWORD_MIN_SCORE")

# Chroma — local vector store
CHROMA_PATH = ROOT_DIR / env.str("CHROMA_PATH", default="chroma_data")
DOCUMENTS_DIR = ROOT_DIR / "documents"

CORS_ALLOWED_ORIGINS = env.list(
    "CORS_ALLOWED_ORIGINS",
    default=["http://localhost:5173", "http://127.0.0.1:5173"],
)
CORS_ALLOW_CREDENTIALS = True

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "accounts.authentication.LearnerTokenAuthentication",
    ],
}
