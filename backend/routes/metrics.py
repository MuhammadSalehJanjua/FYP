"""
Metrics Routes — Persistent DB + Real ML Inference
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from datetime import datetime
import joblib
import numpy as np
import os
import sys

router = APIRouter()

# VirusTotal
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '..'))
try:
    from data_collection.api_clients.virustotal_client import VirusTotalClient
    vt_api_key = os.getenv("VIRUSTOTAL_API_KEY")
    vt_client = VirusTotalClient(api_key=vt_api_key) if vt_api_key else None
    VT_ENABLED = vt_client is not None
except:
    VT_ENABLED = False

# Load ML model
MODEL_LOADED = False
ml_model = None
scaler = None
feature_names = None

_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_model_paths = [
    os.path.join(_project_root, '..', 'ml_models', 'saved_models', 'xgboost.pkl'),
    os.path.join(_project_root, 'ml_models', 'saved_models', 'xgboost.pkl'),
]

for _path in _model_paths:
    _path = os.path.abspath(_path)
    if os.path.exists(_path):
        try:
            model_data = joblib.load(_path)
            ml_model = model_data['model']
            scaler = model_data['scaler']
            feature_names = model_data['feature_names']
            MODEL_LOADED = True
            print(f"ML model loaded: {_path}")
            break
        except Exception as e:
            print(f"Model load error: {e}")

if not MODEL_LOADED:
    print("ML model not found - using heuristic fallback")


class MetricsBatch(BaseModel):
    system_id: str
    metrics: List[dict]


from database import get_db
from models.metric import SystemMetric
from models.alert import Alert
from models.system import MonitoredSystem
from .auth import verify_agent_identity, verify_token


def analyze_processes(processes: List[dict]) -> List[Dict]:
    suspicious = []
    for proc in processes:
        if proc.get('cpu_percent', 0) > 50:
            suspicious.append({
                'name': proc['name'],
                'cpu': proc['cpu_percent'],
                'memory': proc.get('memory_percent', 0),
                'vt_result': None
            })
    return suspicious


def perform_ml_inference(metrics: dict) -> tuple:
    cpu_percent = metrics.get('cpu', {}).get('cpu_percent', 0)
    memory_percent = metrics.get('memory', {}).get('memory_percent', 0)
    network = metrics.get('network', {})
    processes = metrics.get('processes', [])
    suspicious_procs = analyze_processes(processes)
    high_cpu_count = sum(1 for p in processes if p.get('cpu_percent', 0) > 30)

    if MODEL_LOADED:
        try:
            features = {
                'cpu_percent': cpu_percent,
                'memory_percent': memory_percent,
                'network_bytes_sent': network.get('bytes_sent', 0),
                'network_bytes_recv': network.get('bytes_recv', 0),
                'high_cpu_process_count': high_cpu_count,
                'total_processes': len(processes),
                'cpu_variance': 3.0 if cpu_percent > 70 else 12.0,
                'memory_variance': 3.0 if memory_percent > 60 else 8.0,
                'cpu_trend': 1.0 if cpu_percent > 70 else 0.0,
                'memory_trend': 0.5 if memory_percent > 60 else 0.0,
                'process_name_entropy': 4.0 if high_cpu_count > 2 else 2.5,
                'suspicious_connections': len(suspicious_procs),
                'gpu_usage': 0.0,
            }
            feature_vector = np.array([[features.get(f, 0) for f in feature_names]])
            feature_vector_scaled = scaler.transform(feature_vector)
            prediction = ml_model.predict(feature_vector_scaled)[0]
            proba = ml_model.predict_proba(feature_vector_scaled)[0]
            confidence = float(proba[1])
            is_cryptojacking = prediction == 1
            return is_cryptojacking, confidence, suspicious_procs
        except Exception as e:
            print(f"  ML error: {e}")

    # Heuristic fallback
    high_cpu = cpu_percent > 80
    many_suspicious = len(suspicious_procs) > 0
    is_cryptojacking = high_cpu and many_suspicious
    confidence = 0.75 if is_cryptojacking else 0.0
    return is_cryptojacking, confidence, suspicious_procs


@router.post("/batch")
async def receive_metrics_batch(
    batch: MetricsBatch,
    agent_identity: dict = Depends(verify_agent_identity),
    db: Session = Depends(get_db)
):
    """Receive batch metrics from agent — stores in DB, runs ML"""
    if agent_identity.get('system_id') != batch.system_id:
        raise HTTPException(status_code=403, detail="Not authorized for this system")

    system = db.query(MonitoredSystem).filter(MonitoredSystem.system_id == batch.system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found in database")

    alerts_generated = []

    for metrics in batch.metrics:
        # Store metric in DB
        cpu = metrics.get('cpu', {}).get('cpu_percent', 0)
        mem = metrics.get('memory', {}).get('memory_percent', 0)
        net = metrics.get('network', {})

        db_metric = SystemMetric(
            system_id=batch.system_id,
            timestamp=datetime.fromisoformat(metrics.get('timestamp', datetime.utcnow().isoformat())),
            cpu_percent=cpu,
            memory_percent=mem,
            network_bytes_sent=net.get('bytes_sent', 0),
            network_bytes_recv=net.get('bytes_recv', 0),
            processes_data=metrics.get('processes', []),
            raw_metrics=metrics
        )
        db.add(db_metric)

        # ML inference
        is_cryptojacking, confidence, suspicious_procs = perform_ml_inference(metrics)

        if is_cryptojacking:
            db_alert = Alert(
                system_id=batch.system_id,
                timestamp=datetime.fromisoformat(metrics.get('timestamp', datetime.utcnow().isoformat())),
                alert_type='cryptojacking_detected',
                confidence=confidence,
                detection_method='ml_model' if MODEL_LOADED else 'heuristic',
                metrics={'cpu_usage': cpu, 'memory_usage': mem},
                suspicious_processes=[p['name'] for p in suspicious_procs],
                virustotal_results=[],
                status='unread'
            )
            db.add(db_alert)
            db.flush()

            alert_dict = {
                'alert_id': db_alert.id,
                'system_id': batch.system_id,
                'timestamp': db_alert.timestamp.isoformat(),
                'alert_type': 'cryptojacking_detected',
                'confidence': confidence,
                'detection_method': db_alert.detection_method,
                'suspicious_processes': [p['name'] for p in suspicious_procs],
                'status': 'unread'
            }
            alerts_generated.append(alert_dict)
            print(f"ALERT detected | system={batch.system_id} | confidence={confidence:.0%}")

    # Update system status
    system.status = 'online'
    system.last_seen = datetime.utcnow()

    db.commit()

    return {
        'status': 'success',
        'metrics_received': len(batch.metrics),
        'model_used': 'xgboost' if MODEL_LOADED else 'heuristic',
        'alerts': alerts_generated
    }


@router.get("/{system_id}")
async def get_system_metrics(
    system_id: str,
    limit: int = 100,
    email: str = Depends(verify_token),
    db: Session = Depends(get_db)
):
    system = db.query(MonitoredSystem).filter(MonitoredSystem.system_id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    if system.owner_email != email:
        raise HTTPException(status_code=403, detail="Not authorized for this system")

    metrics = db.query(SystemMetric)\
        .filter(SystemMetric.system_id == system_id)\
        .order_by(SystemMetric.timestamp.desc())\
        .limit(limit)\
        .all()

    return {
        "system_id": system_id,
        "metrics_count": len(metrics),
        "metrics": [m.raw_metrics for m in reversed(metrics)]
    }


@router.get("/{system_id}/latest")
async def get_latest_metrics(
    system_id: str,
    email: str = Depends(verify_token),
    db: Session = Depends(get_db)
):
    system = db.query(MonitoredSystem).filter(MonitoredSystem.system_id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    if system.owner_email != email:
        raise HTTPException(status_code=403, detail="Not authorized for this system")

    metric = db.query(SystemMetric)\
        .filter(SystemMetric.system_id == system_id)\
        .order_by(SystemMetric.timestamp.desc())\
        .first()

    if not metric:
        raise HTTPException(status_code=404, detail="No metrics found")

    return metric.raw_metrics
