from flask import Blueprint, request, jsonify, abort
from flask_jwt_extended import jwt_required, get_jwt_identity
from db import SessionLocal
from models import Task
from constants import ALLOWED_STATUSES
from extensions import cache, limiter
from utils import invalidate_task_cache
from background_tasks import process_heavy_task

tasks_bp = Blueprint('tasks', __name__, url_prefix='/tasks')

@tasks_bp.route("", methods=["GET"])
@limiter.limit("180 per minute")
@jwt_required()
def get_tasks():
    user_id = int(get_jwt_identity())
    cache_key = f"task_list_{user_id}"

    cached = cache.get(cache_key)
    if cached: return jsonify(cached), 200

    with SessionLocal() as session:
        tasks = session.query(Task).filter_by(user_id=user_id).all()
        data = [t.to_dict() for t in tasks]
        cache.set(cache_key, data)
        return jsonify(data), 200

@tasks_bp.route("/<int:task_id>", methods=["GET"])
@limiter.limit("180 per minute")
@jwt_required()
def get_task(task_id):
    user_id = int(get_jwt_identity())
    cache_key = f"task_detail_{user_id}_{task_id}"

    cached = cache.get(cache_key)
    if cached: return jsonify(cached), 200

    with SessionLocal() as session:
        task = session.query(Task).filter_by(id=task_id, user_id=user_id).first()
        if not task: abort(404)
        data = task.to_dict()
        cache.set(cache_key, data)
        return jsonify(data), 200

@tasks_bp.route("", methods=["POST"])
@limiter.limit("60 per minute; 5 per second")
@jwt_required()
def create_task():
    data = request.get_json()
    user_id = int(get_jwt_identity())

    if not data or "title" not in data or data.get("status") not in ALLOWED_STATUSES:
        abort(400)

    with SessionLocal() as session:
        task = Task(
            title=data["title"], 
            description=data.get("description", ""),
            status=data["status"], 
            user_id=user_id
        )
        session.add(task)
        session.commit()
        invalidate_task_cache(user_id)
        return jsonify(task.to_dict()), 201

@tasks_bp.route("/<int:task_id>", methods=["PUT"])
@limiter.limit("60 per minute; 5 per second")
@jwt_required()
def update_task(task_id):
    data = request.get_json()
    user_id = int(get_jwt_identity())
    
    with SessionLocal() as session:
        task = session.query(Task).filter_by(id=task_id, user_id=user_id).first()
        if not task: abort(404)

        task.title = data.get("title", task.title)
        task.description = data.get("description", task.description)
        if "status" in data and data["status"] in ALLOWED_STATUSES:
            task.status = data["status"]
            
        session.commit()
        invalidate_task_cache(user_id, task_id)
        return jsonify(task.to_dict()), 200

@tasks_bp.route("/<int:task_id>", methods=["DELETE"])
@limiter.limit("60 per minute; 5 per second")
@jwt_required()
def delete_task(task_id):
    user_id = int(get_jwt_identity())
    with SessionLocal() as session:
        task = session.query(Task).filter_by(id=task_id, user_id=user_id).first()
        if not task: abort(404)
        session.delete(task)
        session.commit()
        invalidate_task_cache(user_id, task_id)
        return {"message": "Deleted"}, 200
    
@tasks_bp.route("/<int:task_id>", methods=["PATCH"])
@limiter.limit("60 per minute; 5 per second")
@jwt_required()
def update_status(task_id):
    data = request.get_json()
    user_id = int(get_jwt_identity())
    with SessionLocal() as session:
        task = session.query(Task).filter_by(id=task_id, user_id=user_id).first()
        if not task: abort(404)
        task.status = data["status"]
        session.commit()
        invalidate_task_cache(user_id, task_id)
        return jsonify(task.to_dict()), 200
    
@tasks_bp.route("/export-report", methods=["POST"])
@jwt_required()
def export_report():
    user_id = get_jwt_identity()
    
    process_heavy_task.delay(f"Отчет для пользователя {user_id}")
    
    return {"message": "Генерация отчета запущена в фоновом режиме"}, 202