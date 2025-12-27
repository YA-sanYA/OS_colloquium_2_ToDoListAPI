from db import Base, SessionLocal, engine

from flask import Flask, request, jsonify
from models import Task

Base.metadata.create_all(bind=engine)

app = Flask(__name__)

def get_session():
    return SessionLocal()

@app.route("/tasks", methods=["GET"])
def get_tasks():
    session = get_session()
    tasks = session.query(Task).all()
    return jsonify([task.to_dict() for task in tasks]), 200

@app.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    session = get_session()
    task = session.query(Task).get(task_id)
    if not task:
        return {"error": "Task not found"}, 404
    return jsonify(task.to_dict()), 200

@app.route("/tasks", methods=["POST"])
def create_task():
    data = request.get_json()
    if not data or "title" not in data or "status" not in data:
        return {"error": "Invalid data"}, 400
    
    task = Task(
        title = data["title"],
        description =  data.get("description", ""),
        status = data["status"]
    )

    session = get_session()
    session.add(task)
    session.commit()

    return jsonify(task.to_dict()), 201

@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json()

    if not data or "title" not in data or "status" not in data:
        return {"error": "Invalid data"}, 400

    session = get_session()
    task = session.query(Task).get(task_id)

    if not task:
        return {"error": "Task not found"}, 404

    task.title = data["title"]
    task.description = data.get("description", "")
    task.status = data["status"]

    session.commit()

    return jsonify(task.to_dict()), 200

@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    session = get_session()
    task = session.query(Task).get(task_id)

    if not task:
        return {"error": "Task not found"}, 404

    session.delete(task)
    session.commit()

    return {"message": "Task deleted successfully"}, 200

@app.route("/tasks/<int:task_id>", methods=["PATCH"])
def update_status(task_id):
    data = request.get_json()

    if not data or "status" not in data:
        return {"error": "Invalid data"}, 400

    session = get_session()
    task = session.query(Task).get(task_id)

    if not task:
        return {"error": "Task not found"}, 404

    task.status = data["status"]
    session.commit()

    return jsonify(task.to_dict()), 200

if __name__ == "__main__":
    app.run(debug=True)