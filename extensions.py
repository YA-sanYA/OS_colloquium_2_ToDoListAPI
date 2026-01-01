from flask_jwt_extended import JWTManager
from flask_caching import Cache
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from celery import Celery, Task as CeleryTask
from flask import Flask

jwt = JWTManager()
cache = Cache()
limiter = Limiter(key_func=get_remote_address)

celery_app = Celery(__name__)

def cel_init_app(app):
    class FlaskTask(CeleryTask):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery_app.conf.update(
        broker_url=app.config["CELERY_BROKER_URL"],
        result_backend=app.config["CELERY_RESULT_BACKEND"],
    )
    celery_app.Task = FlaskTask
    return celery_app