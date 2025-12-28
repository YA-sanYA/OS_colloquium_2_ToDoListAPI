from sqlalchemy import Column, Integer, String, ForeignKey
from db import Base
from werkzeug.security import generate_password_hash, check_password_hash

class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key = True, autoincrement=True)
    title = Column(String, nullable=False)
    description = Column(String, default="")
    status = Column(String, nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"))

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status
        }

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)
