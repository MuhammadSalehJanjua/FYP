"""
FastAPI Backend - Main Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import os
import sys
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="Cryptojacking Detection API",
    description="Backend API for real-time cryptojacking detection system",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    """Initialize database tables on first run"""
    from database import init_db
    init_db()


@app.get("/")
async def root():
    return {
        "message": "Cryptojacking Detection API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


# Import route modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from routes import auth, systems, metrics, alerts, reports, agent

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(systems.router, prefix="/api/systems", tags=["Systems"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["Metrics"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["Alerts"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
app.include_router(agent.router, prefix="/api/agent", tags=["Agent"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        reload=os.getenv("DEBUG", "True") == "True"
    )
