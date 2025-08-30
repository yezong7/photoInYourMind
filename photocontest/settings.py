from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'dev-secret-change-me')
DEBUG = os.getenv('DJANGO_DEBUG', '1') == '1'
ALLOWED_HOSTS = os.getenv('DJANGO_ALLOWED_HOSTS', '*').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'contest',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'photocontest.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'photocontest.wsgi.application'
ASGI_APPLICATION = 'photocontest.asgi.application'

# DB: 默认 SQLite；生产建议 PostgreSQL（配置环境变量切换）
if os.getenv('USE_POSTGRES', '0') == '1':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('POSTGRES_DB', 'photocontest'),
            'USER': os.getenv('POSTGRES_USER', 'postgres'),
            'PASSWORD': os.getenv('POSTGRES_PASSWORD', ''),
            'HOST': os.getenv('POSTGRES_HOST', '127.0.0.1'),
            'PORT': os.getenv('POSTGRES_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Cache：默认本地内存；生产建议 Redis（设置 REDIS_URL 启用）
if os.getenv('REDIS_URL'):
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': os.getenv('REDIS_URL'),
            'OPTIONS': {'client_class': 'django_redis.client.DefaultClient'},
            'TIMEOUT': 60,
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'photocontest-local',
            'TIMEOUT': 60
        }
    }

LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# 上传限制与输出规范
# 最终存储：最长边不超过 2048（2K）；过大将自动裁剪/缩放；过小拒绝
CONTEST_MAX_IMAGE_MB = float(os.getenv('CONTEST_MAX_IMAGE_MB', '5'))  # 业务上限（处理后目标大小）
CONTEST_MIN_IMAGE_MB = float(os.getenv('CONTEST_MIN_IMAGE_MB', '0.05'))  # 过小判定（约50KB）
CONTEST_HARD_MAX_IMAGE_MB = float(os.getenv('CONTEST_HARD_MAX_IMAGE_MB', '20'))  # 原始硬上限
CONTEST_MAX_IMAGE_SIDE = int(os.getenv('CONTEST_MAX_IMAGE_SIDE', '2048'))  # 输出最大边（2K）
CONTEST_MIN_IMAGE_SIDE = int(os.getenv('CONTEST_MIN_IMAGE_SIDE', '512'))   # 最小边
CONTEST_HARD_MAX_IMAGE_SIDE = int(os.getenv('CONTEST_HARD_MAX_IMAGE_SIDE', '8000'))  # 原始硬上限

# 限流配置（单位：每 period 秒允许的请求数）
CACHE_TTL = 60
RATE_LIMIT_VOTE_LIMIT = int(os.getenv('RATE_LIMIT_VOTE_LIMIT', '30'))
RATE_LIMIT_VOTE_PERIOD = int(os.getenv('RATE_LIMIT_VOTE_PERIOD', '60'))

# 是否允许匿名投票（保留配置开关）
ALLOW_ANONYMOUS_VOTE = True
