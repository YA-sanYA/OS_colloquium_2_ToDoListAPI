from sqlalchemy import Column, Integer, String
from db import Base

class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key = True, autoincrement=True)
    title = Column(String, nullable=False)
    description = Column(String, default="")
    status = Column(String, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status
        }