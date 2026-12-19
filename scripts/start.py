"""Inicio o container com os artefatos preparados; depois substituo o processo pelo Streamlit."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
if not all(
    (ROOT / "artifacts" / name).exists()
    for name in ["model.joblib", "knowledge.faiss", "index.json"]
):
    subprocess.run([sys.executable, "-m", "guardia", "prepare"], check=True)
os.execvp(
    sys.executable,
    [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "app.py",
        "--server.address=0.0.0.0",
        "--server.port=8501",
        "--server.headless=true",
        "--browser.serverAddress=localhost",
        "--browser.gatherUsageStats=false",
    ],
)
