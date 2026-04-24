"""
Authentication Routes — Persistent database storage
"""
from fastapi import APIRouter, Depends, HTTPException, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import os
import platform
from typing import Optional

router = APIRouter()
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

# Import DB dependencies
from database import get_db
from models.user import User
from models.system import MonitoredSystem


class UserRegister(BaseModel):
    email: str
    password: str
    full_name: str

class UserLogin(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        return email
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")


def verify_api_key(x_api_key: str = Header(None, alias="X-API-Key"), db: Session = Depends(get_db)):
    """Verify API key for monitoring agent — queries real database"""
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key required")

    user = db.query(User).filter(User.api_key == x_api_key).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return {
        "email": user.email,
        "full_name": user.full_name,
        "system_id": user.system_id,
        "api_key": user.api_key
    }


def verify_agent_identity(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    x_system_id: Optional[str] = Header(None, alias="X-System-ID"),
    db: Session = Depends(get_db)
):
    """Verify agent identity using API key and/or system ID from database."""
    if not x_api_key and not x_system_id:
        raise HTTPException(
            status_code=401,
            detail="Either X-API-Key or X-System-ID header is required"
        )

    user_by_key = None
    user_by_system = None

    if x_api_key:
        user_by_key = db.query(User).filter(User.api_key == x_api_key).first()
        if not user_by_key:
            raise HTTPException(status_code=401, detail="Invalid API key")

    if x_system_id:
        user_by_system = db.query(User).filter(User.system_id == x_system_id).first()
        if not user_by_system:
            raise HTTPException(status_code=401, detail="Invalid system ID")

    if user_by_key and user_by_system and user_by_key.id != user_by_system.id:
        raise HTTPException(
            status_code=403,
            detail="API key and system ID do not belong to the same account"
        )

    user = user_by_key or user_by_system

    system = db.query(MonitoredSystem).filter(MonitoredSystem.system_id == user.system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="Registered system not found")

    auth_mode = "api_key_and_system_id"
    if x_api_key and not x_system_id:
        auth_mode = "api_key"
    elif x_system_id and not x_api_key:
        auth_mode = "system_id"

    return {
        "email": user.email,
        "full_name": user.full_name,
        "system_id": user.system_id,
        "api_key": user.api_key,
        "auth_mode": auth_mode
    }


@router.post("/register", response_model=Token)
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """Register user, create system, return credentials"""
    # Check if email already exists
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user
    system_id = User.generate_system_id()
    api_key = User.generate_api_key()

    new_user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=pwd_context.hash(user_data.password),
        system_id=system_id,
        api_key=api_key
    )
    db.add(new_user)

    # Auto-create monitored system
    device_info = {
        "system": platform.system(),
        "node": platform.node(),
        "processor": platform.processor() or "Unknown"
    }

    new_system = MonitoredSystem(
        system_id=system_id,
        system_name=f"{user_data.full_name}'s {device_info['system']} Device",
        system_description=f"Auto-registered from {device_info['node']}",
        owner_email=user_data.email,
        status="offline",
        device_info=device_info
    )
    db.add(new_system)
    db.commit()

    access_token = create_access_token(data={"sub": user_data.email})

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "email": user_data.email,
            "full_name": user_data.full_name,
            "system_id": system_id,
            "api_key": api_key
        }
    }


@router.post("/login", response_model=Token)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """Login — queries persistent database"""
    user = db.query(User).filter(User.email == user_data.email).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not pwd_context.verify(user_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_access_token(data={"sub": user.email})

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "email": user.email,
            "full_name": user.full_name,
            "system_id": user.system_id,
            "api_key": user.api_key
        }
    }


@router.post("/agent/verify")
async def verify_agent_credentials(identity: dict = Depends(verify_agent_identity)):
    """Credential validation endpoint used by downloadable monitoring agent."""
    return {
        "status": "ok",
        "owner_email": identity["email"],
        "system_id": identity["system_id"],
        "auth_mode": identity["auth_mode"]
    }


@router.get("/profile")
async def get_profile(email: str = Depends(verify_token), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "email": user.email,
        "full_name": user.full_name,
        "system_id": user.system_id,
        "created_at": user.created_at.isoformat() if user.created_at else None
    }
