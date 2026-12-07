"""Django settings for the DroidGate dashboard.

The dashboard has no models of its own: it reads the prediction log written
by the service (see ../schema.sql) through psycopg.
"""
import os
import sys
from pathlib import Path

WEB_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WEB_DIR.parent))  # make ../config.py importable
import config  # noqa: E402

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "insecure-development-key")
DEBUG = os.getenv("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

INSTALLED_APPS = ["django.contrib.staticfiles", "dashboard"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "kangal_web.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
}]
WSGI_APPLICATION = "kangal_web.wsgi.application"
DATABASES = {}

STATIC_URL = "/static/"
USE_TZ = False
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"

KANGAL_DB = config.DB
KANGAL_SERVICE_NAME = os.getenv("KANGAL_SERVICE_NAME", "kangal.service")
KANGAL_WATCH_DIR = str(config.WATCH_DIR)
