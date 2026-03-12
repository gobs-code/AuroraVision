import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Text, DateTime, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base


def generate_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    nickname = Column(String(50), default="")
    avatar = Column(String(500), default="")
    credits = Column(Integer, default=50)
    created_at = Column(DateTime, default=datetime.utcnow)

    tasks = relationship("Task", back_populates="user")
    credit_logs = relationship("CreditLog", back_populates="user")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    task_type = Column(String(20), default="generate")  # generate / video_clone
    scene_type = Column(String(30), default="main_image")  # product_video/talking_head/main_image/detail_page/viral_clone/livestream_clip
    status = Column(String(20), default="pending")  # pending/processing/analyzing/analyzed/success/failed
    progress = Column(Integer, default=0)
    input_images = Column(JSON, default=list)
    selling_points = Column(Text, default="")
    style = Column(String(50), default="简约白底")
    platform = Column(String(50), default="淘宝800×800")
    output_types = Column(JSON, default=list)
    results = Column(JSON, default=dict)  # {main_images:[], detail_pages:[], video:null}
    credits_cost = Column(Integer, default=5)
    extra_config = Column(JSON, default=dict)  # 存储场景特有配置
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="tasks")


class CreditLog(Base):
    __tablename__ = "credit_logs"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    amount = Column(Integer, nullable=False)  # positive=add, negative=deduct
    reason = Column(String(200), default="")
    task_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="credit_logs")
