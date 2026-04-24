"""
Systems Routes — Persistent database storage
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime
import os

router = APIRouter()

from database import get_db
from models.system import MonitoredSystem


STALE_AFTER_SECONDS = int(os.getenv("SYSTEM_STALE_AFTER_SECONDS", 60))


def _effective_status(system: MonitoredSystem) -> str:
    status = (system.status or "").lower()

    if status in {"alert", "suspicious"}:
        return status

    if not system.last_seen:
        return "offline"

    age = (datetime.utcnow() - system.last_seen).total_seconds()
    if age > STALE_AFTER_SECONDS:
        return "stale"

    return "online"


class SystemUpdate(BaseModel):
    system_name: Optional[str] = None
    system_description: Optional[str] = None
    status: Optional[str] = None


@router.get("/")
async def get_all_systems(owner_email: Optional[str] = None, db: Session = Depends(get_db)):
    """Get all systems or filter by owner"""
    query = db.query(MonitoredSystem)
    if owner_email:
        query = query.filter(MonitoredSystem.owner_email == owner_email)

    systems = query.all()

    return {
        "total": len(systems),
        "systems": [
            {
                "system_id": s.system_id,
                "system_name": s.system_name,
                "system_description": s.system_description,
                "owner_email": s.owner_email,
                "status": _effective_status(s),
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "last_seen": s.last_seen.isoformat() if s.last_seen else None,
                "device_info": s.device_info
            }
            for s in systems
        ]
    }


@router.get("/{system_id}")
async def get_system(system_id: str, db: Session = Depends(get_db)):
    system = db.query(MonitoredSystem).filter(MonitoredSystem.system_id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")

    return {
        "system_id": system.system_id,
        "system_name": system.system_name,
        "system_description": system.system_description,
        "owner_email": system.owner_email,
        "status": _effective_status(system),
        "created_at": system.created_at.isoformat() if system.created_at else None,
        "last_seen": system.last_seen.isoformat() if system.last_seen else None,
        "device_info": system.device_info
    }


@router.put("/{system_id}")
async def update_system(system_id: str, update: SystemUpdate, db: Session = Depends(get_db)):
    system = db.query(MonitoredSystem).filter(MonitoredSystem.system_id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")

    if update.system_name is not None:
        system.system_name = update.system_name
    if update.system_description is not None:
        system.system_description = update.system_description
    if update.status is not None:
        system.status = update.status

    db.commit()
    db.refresh(system)

    return {"status": "success", "system": {
        "system_id": system.system_id,
        "system_name": system.system_name,
        "status": system.status
    }}


@router.delete("/{system_id}")
async def delete_system(system_id: str, db: Session = Depends(get_db)):
    system = db.query(MonitoredSystem).filter(MonitoredSystem.system_id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")

    db.delete(system)
    db.commit()
    return {"status": "success", "message": f"System {system_id} deleted"}
