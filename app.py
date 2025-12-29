import logging
from time import time
from flask import Flask, request, jsonify, abort
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_caching import Cache

from contextlib import contextmanager
from db import Base, SessionLocal, engine
from models import Task, User
from constants import ALLOWED_STATUSES
from metrics import REQUEST_COUNT, REQUEST_LATENCY

Base.metadata.create_all(bind=engine)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("app.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

app = Flask(__name__)

app.config["JWT_SECRET_KEY"] = "super-secret-key"  # потом вынести в .env
jwt = JWTManager(app)

app.config['CACHE_TYPE'] = 'RedisCache'
app.config['CACHE_REDIS_HOST'] = 'localhost'
app.config['CACHE_REDIS_PORT'] = 6379
app.config['CACHE_REDIS_DB'] = 0
app.config['CACHE_DEFAULT_TIMEOUT'] = 60

cache = Cache(app)

@app.before_request
def start_timer():
    request.start_time = time()

@app.after_request
def record_metrics(response):
    try:
        duration = time() - request.start_time
    except AttributeError:
        duration = 0

    endpoint = request.url_rule.rule if request.url_rule else "unknown"

    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=endpoint,
        status=response.status_code
    ).inc()

    REQUEST_LATENCY.labels(
        endpoint=endpoint
    ).observe(duration)

    logging.info(
        f"{request.method} {endpoint} {response.status_code} {duration:.3f}s"
    )

    return response

@app.errorhandler(Exception)
def handle_exception(e):
    logging.exception(
        f"Unhandled Exception Occurred | path={request.path} | method={request.method}"
        )
    return {"error": "Internal server error"}, 500

@app.errorhandler(404)
def not_found(error):
    logging.info(
        f"404 Not Found | path={request.path} | method={request.method}"
        )
    return {"error": "Resource not found"}, 404

@app.errorhandler(400)
def bad_request(error): 
    logging.warning(
        f"400 Bad Request | path={request.path} | method={request.method}"
        )
    return {"error": "Bad request"}, 400

@app.errorhandler(401)
def unauthorized(error):
    logging.warning(
        f"401 Unauthorized | path={request.path} | method={request.method}"
        )
    return {"error": "Unauthorized"}, 401

@app.errorhandler(409)
def conflict(error):
    logging.warning(
        f"409 Conflict | path={request.path} | method={request.method}"
        )
    return {"error": "Conflict"}, 409

@contextmanager
def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

def invalidate_cache(user_id, task_id=None):
    cache.delete(f"task_list_{user_id}")

    if task_id:
        cache.delete(f"task_detail_{user_id}_{task_id}")

@app.route("/metrics", methods=["GET"])
def get_metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

@app.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json()

    if not data or "username" not in data or "password" not in data:
        abort(400)

    with get_session() as session:
        if session.query(User).filter_by(username=data["username"]).first():
            abort(409)

        user = User(username=data["username"])
        user.set_password(data["password"])

        session.add(user)
        session.commit()

    return {"message": "User created"}, 201

@app.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json()

    if not data or "username" not in data or "password" not in data:
        abort(400)

    with get_session() as session:
        user = session.query(User).filter_by(username=data["username"]).first()

        if not user or not user.check_password(data["password"]):
            abort(401)

        token = create_access_token(identity=str(user.id))

    return {"access_token": token}, 200

@app.route("/tasks", methods=["GET"])
@jwt_required()
def get_tasks():
    user_id = get_jwt_identity()
    cache_key = f"task_list_{user_id}"

    cached_tasks = cache.get(cache_key)
    if cached_tasks:
        return jsonify(cached_tasks), 200

    with get_session() as session:
        tasks = session.query(Task).filter_by(user_id=user_id).all()
        tasks_data = [task.to_dict() for task in tasks]

        cache.set(cache_key, tasks_data, timeout=300)
        return jsonify(tasks_data), 200

@app.route("/tasks/<int:task_id>", methods=["GET"])
@jwt_required()
def get_task(task_id):
    user_id = get_jwt_identity()
    cache_key = f"task_detail_{user_id}_{task_id}"

    cached_task = cache.get(cache_key)
    if cached_task:
        return jsonify(cached_task), 200

    with get_session() as session:
        task = session.query(Task).filter(
        Task.id == task_id,
        Task.user_id == user_id
        ).first()

        if not task:
            abort(404)

        task_data = task.to_dict()
        cache.set(cache_key, task_data, timeout=300)
        return jsonify(task.to_dict()), 200

@app.route("/tasks", methods=["POST"])
@jwt_required()
def create_task():
    data = request.get_json()
    user_id = get_jwt_identity()

    if not data or "title" not in data or "status" not in data or data["status"] not in ALLOWED_STATUSES:
        abort(400)
    
    task = Task(
        title = data["title"],
        description =  data.get("description", ""),
        status = data["status"],
        user_id = user_id
    )

    with get_session() as session:
        session.add(task)
        session.commit()

        invalidate_cache(user_id)

        return jsonify(task.to_dict()), 201

@app.route("/tasks/<int:task_id>", methods=["PUT"])
@jwt_required()
def update_task(task_id):
    data = request.get_json()
    user_id = get_jwt_identity()

    if not data or "title" not in data or "status" not in data or data["status"] not in ALLOWED_STATUSES:
        abort(400)

    with get_session() as session:
        task = session.query(Task).filter(
        Task.id == task_id,
        Task.user_id == user_id
        ).first()

        if not task:
            abort(404)

        task.title = data["title"]
        task.description = data.get("description", "")
        task.status = data["status"]

        session.commit()

        invalidate_cache(user_id, task_id)

        return jsonify(task.to_dict()), 200

@app.route("/tasks/<int:task_id>", methods=["DELETE"])
@jwt_required()
def delete_task(task_id):
    user_id = get_jwt_identity()

    with get_session() as session:
        task = session.query(Task).filter(
        Task.id == task_id,
        Task.user_id == user_id
        ).first()

        if not task:
            abort(404)

        session.delete(task)
        session.commit()

        invalidate_cache(user_id, task_id)

        return {"message": "Task deleted successfully"}, 200

@app.route("/tasks/<int:task_id>", methods=["PATCH"])
@jwt_required()
def update_status(task_id):
    data = request.get_json()
    user_id = get_jwt_identity()

    if not data or "status" not in data or data["status"] not in ALLOWED_STATUSES:
        abort(400)

    with get_session() as session:
        task = session.query(Task).filter(
        Task.id == task_id,
        Task.user_id == user_id
        ).first()

        if not task:
            abort(404)

        task.status = data["status"]
        session.commit()

        invalidate_cache(user_id, task_id)

        return jsonify(task.to_dict()), 200

if __name__ == "__main__":
    app.run(debug=True)