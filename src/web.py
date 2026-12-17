"""Keep the original local demo command and address."""
from pathlib import Path
import subprocess
import sys


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    raise SystemExit(subprocess.call([
        sys.executable, "-m", "streamlit", "run", "streamlit_app.py",
        "--server.address=127.0.0.1", "--server.port=8765",
        "--server.headless=true", "--browser.gatherUsageStats=false",
    ], cwd=root))
