"""Convenience wrapper to reset BudgetFlow AI demo data from repo root."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND_PY = ROOT / "backend" / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
PYTHON = str(BACKEND_PY) if BACKEND_PY.exists() else sys.executable

raise SystemExit(
    subprocess.call([PYTHON, "-m", "app.scripts.reset_demo", *sys.argv[1:]], cwd=ROOT / "backend")
)
