"""
Configuration principale du projet Django (P19 - Généalogie : familles et patrimoine oral).
Tous les paramètres sensibles sont lus depuis le fichier .env à la racine du dépôt.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# src/
BASE_DIR = Path(__file__).resolve().parent.parent
# Racine du dépôt (ProjetNoSQL/)
PROJECT_ROOT = BASE_DIR.parent

# Chargement des variables d'environnement depuis .env
load_dotenv(PROJECT_ROOT / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("DJANGO_SECRET_KEY est manquant dans le fichier .env")

DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() in ("true", "1", "yes")

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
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

# Base SQLite locale uniquement pour les tables internes éventuelles de Django (sessions/admin)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Douala"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"

# Ajout du répertoire de build React aux fichiers statiques
STATICFILES_DIRS = [PROJECT_ROOT / "frontend" / "build" / "static"]

# Le répertoire contenant le template index.html généré par React
TEMPLATES[0]["DIRS"] = [PROJECT_ROOT / "frontend" / "build"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
