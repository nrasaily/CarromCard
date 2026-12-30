import os
from pathlib import Path
from datetime import timedelta
from django.core.exceptions import ImproperlyConfigured
BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv('CARROM_DEBUG', '1') == '1'
SECRET_KEY = os.getenv('CARROM_SECRET_KEY','').strip()
if not SECRET_KEY and DEBUG and (BASE_DIR / '.secret_key').is_file():
    SECRET_KEY = (BASE_DIR / '.secret_key').read_text().strip()
if not SECRET_KEY:
    raise ImproperlyConfigured('Set CARROM_SECRET_KEY or a local development .secret_key')
ALLOWED_HOSTS = [host.strip() for host in os.getenv('CARROM_ALLOWED_HOSTS','localhost,127.0.0.1' if DEBUG else '').split(',') if host.strip()]
INSTALLED_APPS = ['daphne','django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','rest_framework','channels','game']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware','config.middleware.NoStoreAPIMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'config.urls'
ASGI_APPLICATION = 'config.asgi.application'
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3','NAME':os.getenv('CARROM_SQLITE_PATH',str(BASE_DIR/'db.sqlite3'))}}
if os.getenv('POSTGRES_DB'):
    if not os.getenv('POSTGRES_USER') or not os.getenv('POSTGRES_PASSWORD'):
        raise ImproperlyConfigured('PostgreSQL requires explicit user and password')
    DATABASES['default'] = {'ENGINE':'django.db.backends.postgresql','NAME':os.environ['POSTGRES_DB'],'USER':os.environ['POSTGRES_USER'],'PASSWORD':os.environ['POSTGRES_PASSWORD'],'HOST':os.getenv('POSTGRES_HOST','127.0.0.1'),'PORT':os.getenv('POSTGRES_PORT','5432')}
CHANNEL_LAYERS = {'default': {'BACKEND':'channels.layers.InMemoryChannelLayer'}}
if os.getenv('REDIS_URL'):
    CHANNEL_LAYERS = {'default': {'BACKEND':'channels_redis.core.RedisChannelLayer','CONFIG':{'hosts':[os.environ['REDIS_URL']]}}}
    # Presence, throttle counters and single-use tokens must be shared across workers.
    CACHES = {'default': {'BACKEND':'django.core.cache.backends.redis.RedisCache','LOCATION':os.environ['REDIS_URL'],'KEY_PREFIX':'carromcard'}}
if not DEBUG:
    if not os.getenv('CARROM_SECRET_KEY') or len(SECRET_KEY)<50 or not os.getenv('POSTGRES_DB') or not os.getenv('REDIS_URL'):
        raise ImproperlyConfigured('Production requires a strong explicit secret, PostgreSQL and Redis')
    if not ALLOWED_HOSTS or any('*' in host for host in ALLOWED_HOSTS):
        raise ImproperlyConfigured('Production requires specific CARROM_ALLOWED_HOSTS')
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SECURE_HSTS_PRELOAD = False
    # Only enable behind a trusted proxy that strips client-supplied forwarded headers.
    if os.getenv('CARROM_TRUST_PROXY_HTTPS')=='1':
        SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO','https')
    CSRF_TRUSTED_ORIGINS = [url.strip() for url in os.getenv('CARROM_CSRF_TRUSTED_ORIGINS','').split(',') if url.strip()]
AUTH_PASSWORD_VALIDATORS = [{'NAME':'django.contrib.auth.password_validation.'+name} for name in ['UserAttributeSimilarityValidator','MinimumLengthValidator','CommonPasswordValidator','NumericPasswordValidator']]
REST_FRAMEWORK = {'DEFAULT_AUTHENTICATION_CLASSES':['rest_framework_simplejwt.authentication.JWTAuthentication'],'DEFAULT_PERMISSION_CLASSES':['rest_framework.permissions.IsAuthenticated'],'DEFAULT_THROTTLE_CLASSES':['rest_framework.throttling.UserRateThrottle','rest_framework.throttling.AnonRateThrottle'],'DEFAULT_THROTTLE_RATES':{'user':'120/min','anon':'20/min'},'DEFAULT_PAGINATION_CLASS':'rest_framework.pagination.PageNumberPagination','PAGE_SIZE':30}
SIMPLE_JWT = {'ACCESS_TOKEN_LIFETIME':timedelta(minutes=15),'REFRESH_TOKEN_LIFETIME':timedelta(days=7)}
STATIC_URL = 'static/'
USE_TZ = True
TIME_ZONE = 'UTC'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
