import os

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-key-123")
    SQLALCHEMY_DATABASE_URI = "sqlite:///./tasks.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "super-secret-key")
    
    # Настройки Redis для кэша
    CACHE_TYPE = 'RedisCache'
    CACHE_REDIS_HOST = os.getenv("CACHE_REDIS_HOST", "localhost")
    CACHE_REDIS_PORT = 6379
    CACHE_REDIS_DB = 0
    CACHE_DEFAULT_TIMEOUT = 300

    # Настройки Limiter
    RATELIMIT_STORAGE_URI = f"redis://{os.getenv('CACHE_REDIS_HOST', 'localhost')}:6379/1"

    # Настройки Celery
    CELERY_BROKER_URL = f"redis://{os.getenv('CACHE_REDIS_HOST', 'localhost')}:6379/2"
    CELERY_RESULT_BACKEND = f"redis://{os.getenv('CACHE_REDIS_HOST', 'localhost')}:6379/2"

     # Настройки логов
    LOGGING_CONFIG = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'standard': {
                'format': '%(asctime)s | %(levelname)s | %(name)s | %(message)s'
            },
        },
        'handlers': {
            'default': {
                'level': 'INFO',
                'formatter': 'standard',
                'class': 'logging.StreamHandler',
                'stream': 'ext://sys.stdout',
            },
            'file': {
                'level': 'INFO',
                'formatter': 'standard',
                'class': 'logging.FileHandler',
                'filename': 'app.log',
                'mode': 'a',
                'encoding': 'utf-8',
            },
        },
        'loggers': {
            '': {
                'handlers': ['default', 'file'],
                'level': 'INFO',
                'propagate': True
            },
            'werkzeug': {
                'handlers': ['default', 'file'],
                'level': 'INFO',
                'propagate': False
            },
        }
    }