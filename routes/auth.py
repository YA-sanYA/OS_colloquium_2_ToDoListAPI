from flask import Blueprint, request, abort
from flask_jwt_extended import create_access_token
from db import SessionLocal
from models import User
from extensions import limiter

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route("/register", methods=["POST"])
@limiter.limit("6 per minute")
def register():
    data = request.get_json()
    if not data or "username" not in data or "password" not in data:
        abort(400)

    with SessionLocal() as session:
        if session.query(User).filter_by(username=data["username"]).first():
            abort(409)
        user = User(username=data["username"])
        user.set_password(data["password"])
        session.add(user)
        session.commit()
    return {"message": "User created"}, 201

@auth_bp.route("/login", methods=["POST"])
@limiter.limit("6 per minute")
def login():
    data = request.get_json()
    if not data or "username" not in data or "password" not in data:
        abort(400)

    with SessionLocal() as session:
        user = session.query(User).filter_by(username=data["username"]).first()
        if not user or not user.check_password(data["password"]):
            abort(401)
        # identity ДОЛЖЕН быть строкой
        token = create_access_token(identity=str(user.id))
    return {"access_token": token}, 200