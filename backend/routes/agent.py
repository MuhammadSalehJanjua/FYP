"""
Agent Download Route - Serves agent installer and provides setup endpoint
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pathlib import Path
import os
import platform

router = APIRouter()

# Path to agent executable
AGENT_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / '..' / 'monitoring_agent'
AGENT_EXE = AGENT_DIR / 'dist' / 'CryptoDetect-Agent.exe'

@router.get("/download")
async def download_agent():
    """Download the monitoring agent executable"""
    exe_path = AGENT_EXE.resolve()
    
    if not exe_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Agent executable not built yet. Run 'python build_exe.py' in monitoring_agent/"
        )
    
    return FileResponse(
        path=str(exe_path),
        filename="CryptoDetect-Agent.exe",
        media_type="application/octet-stream"
    )

@router.get("/status")
async def agent_download_status():
    """Check if agent executable is available for download"""
    exe_path = AGENT_EXE.resolve()
    
    return {
        "available": exe_path.exists(),
        "filename": "CryptoDetect-Agent.exe",
        "size_bytes": exe_path.stat().st_size if exe_path.exists() else 0,
        "platform": "Windows",
        "download_url": "/api/agent/download"
    }

@router.get("/setup-instructions")
async def setup_instructions():
    """Get agent setup instructions"""
    return {
        "steps": [
            {
                "step": 1,
                "title": "Download Agent",
                "description": "Download CryptoDetect-Agent.exe from the button above"
            },
            {
                "step": 2,
                "title": "Run Agent",
                "description": "Double-click the downloaded file to run it"
            },
            {
                "step": 3,
                "title": "Enter Credentials",
                "description": "Enter your System ID and/or API Key when prompted (at least one must match database records)"
            },
            {
                "step": 4,
                "title": "Monitoring Starts",
                "description": "The agent will begin collecting metrics and sending them to the dashboard"
            }
        ],
        "notes": [
            "The agent runs in a console window - keep it open for monitoring",
            "Metrics are collected every 5 seconds",
            "Data is sent to the backend every 30 seconds",
            "Close the console window to stop monitoring"
        ]
    }
