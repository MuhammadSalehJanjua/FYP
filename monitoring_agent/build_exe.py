# Build script for creating Windows .exe from enhanced_agent.py
# Uses PyInstaller

# Install PyInstaller first:
# pip install pyinstaller

import subprocess
import sys
from pathlib import Path

def build_exe():
    """Build Windows executable"""
    
    print("="*60)
    print("  BUILDING CRYPTODETECT AGENT .EXE")
    print("="*60)
    
    # Check if PyInstaller is installed
    try:
        import PyInstaller
        print("[OK] PyInstaller found")
    except ImportError:
        print("[FAIL] PyInstaller not found. Installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # Build command
    command = [
        "pyinstaller",
        "--onefile",  # Single executable
        "--name=CryptoDetect-Agent",  #Output name
        "--hidden-import=psutil",
        "--hidden-import=requests",
        "--hidden-import=hashlib",
        "--add-data=README.txt:.",  # Include readme
        "enhanced_agent.py"
    ]
    
    # Add icon if exists
    icon_path = Path("agent_icon.ico")
    if icon_path.exists():
        command.insert(2, f"--icon={icon_path}")
        print("[OK] Using custom icon")
    
    print(f"\n Building executable...")
    print(f"   Command: {' '.join(command)}\n")
    
    try:
        subprocess.check_call(command)
        print("\n" + "="*60)
        print("[OK] BUILD SUCCESSFUL!")
        print("   Output: dist/CryptoDetect-Agent.exe")
        print("="*60)
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n[FAIL] Build failed: {e}")
        return False

if __name__ == "__main__":
    build_exe()
