from db import Base, SessionLocal, engine

from flask import Flask, request, jsonify, abort
from models import Task
from contextlib import contextmanager
from constants import ALLOWED_STATUSES

Base.metadata.create_all(bind=engine)

app = Flask(__name__)

@app.errorhandler(404)
def not_found(error):
    return {"error": "Resource not found"}, 404

@app.errorhandler(400)
def bad_request(error): 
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