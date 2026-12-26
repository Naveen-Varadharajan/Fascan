from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent

for module in ("backend.setup_models", "backend.register_faces", "backend.recognize"):
    subprocess.run([sys.executable, "-m", module], cwd=str(ROOT), check=True)
