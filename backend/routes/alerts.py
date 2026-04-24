"""
Alerts Routes — Persistent database storage
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

router = APIRouter()

from database import get_db
from models.alert import Alert


class AlertUpdate(BaseModel):
    status: str


@router.get("/")
async def get_all_alerts(
    status: Optional[str] = None,
    system_id: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    query = db.query(Alert)
    if status:
        query = query.filter(Alert.status == status)
    if system_id:
        query = query.filter(Alert.system_id == system_id)

    alerts = query.order_by(Alert.timestamp.desc()).limit(limit).all()

    return {
        "total": len(alerts),
        "alerts": [
            {
                "alert_id": a.id,
                "system_id": a.system_id,
                "timestamp": a.timestamp.isoformat() if a.timestamp else None,
                "alert_type": a.alert_type,
                "confidence": a.confidence,
                "detection_method": a.detection_method,
                "metrics": a.metrics,
                "suspicious_processes": a.suspicious_processes,
                "virustotal_results": a.virustotal_results,
                "status": a.status
            }
            for a in alerts
        ]
    }


@router.get("/stats/summary")
async def get_alert_stats(db: Session = Depends(get_db)):
    total = db.query(Alert).count()
    unread = db.query(Alert).filter(Alert.status == "unread").count()
    acknowledged = db.query(Alert).filter(Alert.status == "acknowledged").count()

    latest = db.query(Alert).order_by(Alert.timestamp.desc()).first()

    return {
        "total_alerts": total,
        "unread_alerts": unread,
        "acknowledged_alerts": acknowledged,
        "latest_alert": {
            "alert_id": latest.id,
            "system_id": latest.system_id,
            "confidence": latest.confidence,
            "timestamp": latest.timestamp.isoformat()
        } if latest else None
    }


@router.get("/system/{system_id}")
async def get_system_alerts(system_id: str, limit: int = 50, db: Session = Depends(get_db)):
    alerts = db.query(Alert)\
        .filter(Alert.system_id == system_id)\
        .order_by(Alert.timestamp.desc())\
        .limit(limit)\
        .all()

    return {
        "system_id": system_id,
        "total_alerts": len(alerts),
        "alerts": [
            {
                "alert_id": a.id,
                "system_id": a.system_id,
                "timestamp": a.timestamp.isoformat() if a.timestamp else None,
                "alert_type": a.alert_type,
                "confidence": a.confidence,
                "detection_method": a.detection_method,
                "metrics": a.metrics,
                "suspicious_processes": a.suspicious_processes,
                "status": a.status
            }
            for a in alerts
        ]
    }


@router.get("/{alert_id}")
async def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    return {
        "alert_id": alert.id,
        "system_id": alert.system_id,
        "timestamp": alert.timestamp.isoformat(),
        "alert_type": alert.alert_type,
        "confidence": alert.confidence,
        "metrics": alert.metrics,
        "suspicious_processes": alert.suspicious_processes,
        "status": alert.status
    }


@router.put("/{alert_id}")
async def update_alert(alert_id: int, update: AlertUpdate, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = update.status
    db.commit()
    return {"status": "success", "alert": {"alert_id": alert.id, "status": alert.status}}
