import os
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
SECRET_KEY = os.environ["SECRET_KEY"]
DEBUG = os.getenv("DEBUG") == "1"
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
INSTALLED_APPS = [f"django.contrib.{a}" for a in ("admin","auth","contenttypes","sessions","messages","staticfiles")] + ["rest_framework", "core"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware","django.contrib.sessions.middleware.SessionMiddleware","django.middleware.common.CommonMiddleware","django.middleware.csrf.CsrfViewMiddleware","django.contrib.auth.middleware.AuthenticationMiddleware","django.contrib.messages.middleware.MessageMiddleware"]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{"BACKEND":"django.template.backends.django.DjangoTemplates","DIRS":[BASE_DIR/"templates"],"APP_DIRS":True,"OPTIONS":{"context_processors":[f"django.{p}" for p in ("template.context_processors.request","contrib.auth.context_processors.auth","contrib.messages.context_processors.messages")]}}]
DATABASES = {"default":{"ENGINE":"django.db.backends.postgresql", **{k: os.getenv("DB_"+k, "") for k in ("NAME","USER","PASSWORD","HOST","PORT")}}}
AUTH_USER_MODEL = "core.User"
AUTH_PASSWORD_VALIDATORS = [{"NAME":f"django.contrib.auth.password_validation.{v}"} for v in ("MinimumLengthValidator","CommonPasswordValidator","NumericPasswordValidator")]
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "home"
TIME_ZONE = "Asia/Kolkata"
USE_TZ = True
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR/"static"]
MEDIA_ROOT = BASE_DIR/"media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
CHROMA_DIR = BASE_DIR / "chroma_data"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
