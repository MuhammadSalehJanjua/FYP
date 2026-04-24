from sqlalchemy import Column, String, DateTime, Integer
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime
import secrets
import random
import string


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    system_id = Column(String, unique=True, index=True, nullable=False)
    api_key = Column(String, unique=True, index=True, nullable=False)
    role = Column(String, default="user", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    monitored_systems = relationship("MonitoredSystem", back_populates="owner", cascade="all, delete-orphan")

    @staticmethod
    def generate_system_id():
        chars = string.ascii_uppercase + string.digits
        return f"SYS-{''.join(random.choices(chars, k=8))}"

    @staticmethod
    def generate_api_key():
        return secrets.token_urlsafe(32)
