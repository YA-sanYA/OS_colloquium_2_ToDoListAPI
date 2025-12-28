import logging
from time import time
from flask import Flask, request, jsonify, abort
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from contextlib import contextmanager
from db import Base, SessionLocal, engine
from models import Task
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

@app.route("/metrics", methods=["GET"])
def get_metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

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

@contextmanager
def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

@app.route("/tasks", methods=["GET"])
def get_tasks():
    with get_session() as session:
        tasks = session.query(Task).all()

        return jsonify([task.to_dict() for task in tasks]), 200

@app.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    with get_session() as session:
        task = session.get(Task, task_id)

        if not task:
            abort(404)

        return jsonify(task.to_dict()), 200

@app.route("/tasks", methods=["POST"])
def create_task():
    data = request.get_json()

    if not data or "title" not in data or "status" not in data or data["status"] not in ALLOWED_STATUSES:
        abort(400)
    
    task = Task(
        title = data["title"],
        description =  data.get("description", ""),
        status = data["status"]
    )

    with get_session() as session:
        session.add(task)
        session.commit()

        return jsonify(task.to_dict()), 201

@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json()

    if not data or "title" not in data or "status" not in data or data["status"] not in ALLOWED_STATUSES:
        abort(400)

    with get_session() as session:
        task = session.get(Task, task_id)

        if not task:
            abort(404)

        task.title = data["title"]
        task.description = data.get("description", "")
        task.status = data["status"]

        session.commit()

        return jsonify(task.to_dict()), 200

@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    with get_session() as session:
        task = session.get(Task, task_id)

        if not task:
            abort(404)

        session.delete(task)
        session.commit()

        return {"message": "Task deleted successfully"}, 200

@app.route("/tasks/<int:task_id>", methods=["PATCH"])
def update_status(task_id):
    data = request.get_json()

    if not data or "status" not in data or data["status"] not in ALLOWED_STATUSES:
        abort(400)

    with get_session() as session:
        task = session.get(Task, task_id)

        if not task:
            abort(404)

        task.status = data["status"]
        session.commit()

        return jsonify(task.to_dict()), 200

if __name__ == "__main__":
    app.run(debug=True)