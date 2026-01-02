import logging
from time import time
from flask import Flask, request
from config import Config
from db import engine, Base
from extensions import jwt, cache, limiter, cel_init_app, celery_app
from metrics import metrics_bp, REQUEST_COUNT, REQUEST_LATENCY
from routes.auth import auth_bp
from routes.tasks import tasks_bp

# Создание таблиц
Base.metadata.create_all(bind=engine)

# Применение настроек логирования
logging.config.dictConfig(Config.LOGGING_CONFIG)

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Инициализация расширений
    jwt.init_app(app)
    cache.init_app(app)
    limiter.init_app(app)

    # Инициализируем Celery
    cel_init_app(app)

    # Регистрация Блупринтов
    app.register_blueprint(metrics_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)

    # Логирование
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler("app.log", encoding="utf-8"),
            logging.StreamHandler()
        ]                    
    )

    @app.before_request
    def start_timer():
        request.start_time = time()

    @app.after_request
    def record_metrics(response):
        if request.path == '/metrics':
            return response
        
        if hasattr(request, 'start_time'):
            duration = time() - request.start_time
            endpoint = request.url_rule.rule if request.url_rule else "unknown"

            REQUEST_COUNT.labels(method=request.method, endpoint=endpoint, status=response.status_code).inc()
            REQUEST_LATENCY.labels(endpoint=endpoint).observe(duration)

            app.logger.info(f"{request.method} {request.path} {response.status_code} {duration:.3f}s")
        return response

    @app.errorhandler(404)
    def handle_404(e): return {"error": "Not found"}, 404

    @app.errorhandler(400)
    def handle_400(e): return {"error": "Bad request"}, 400

    @app.errorhandler(401)
    def handle_401(e): return {"error": "Unauthorized"}, 401

    @app.errorhandler(409)
    def handle_409(e): return {"error": "Conflict"}, 409

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)