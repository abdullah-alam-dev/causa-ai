#!/usr/bin/env python3
"""Hugging Face (Gradio SDK) Space launcher for CausaAI.

The Space serves this repo's files; this launcher makes sure the Python
dependencies and the prebuilt frontend are present, then serves the real
FastAPI app (backend.main:app) on port 7860 in the foreground. If the app
files are somehow missing next to this file, it downloads the `hf-space`
branch of the public GitHub repo and runs from there instead.
"""

import os
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

REPO = "causa-ai"
BRANCH = "hf-space"
ZIP_URL = f"https://github.com/abdullah-alam-dev/{REPO}/archive/refs/heads/{BRANCH}.zip"
PORT = "7860"


def app_root() -> Path:
    here = Path(__file__).resolve().parent
    if (here / "backend" / "main.py").is_file() and (here / "frontend" / "dist").is_dir():
        return here
    dest = Path(tempfile.mkdtemp(prefix="causa-space-"))
    archive = dest / "repo.zip"
    print(f"[launcher] app files not found locally; downloading {ZIP_URL}", flush=True)
    urllib.request.urlretrieve(ZIP_URL, archive)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(dest)
    return dest / f"{REPO}-{BRANCH}"


def ensure_deps(root: Path) -> None:
    try:
        import dotenv  # noqa: F401
        import fastapi  # noqa: F401
        import uvicorn  # noqa: F401
    except ImportError:
        req = root / "requirements.txt"
        print(f"[launcher] installing dependencies from {req}", flush=True)
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-q", "-r", str(req)]
        )


def main() -> None:
    root = app_root()
    ensure_deps(root)
    os.chdir(root)
    # Offline (deterministic) mode is the app default; no API key required.
    os.environ.setdefault("PORT", PORT)
    cmd = [
        sys.executable, "-m", "uvicorn", "backend.main:app",
        "--host", "0.0.0.0", "--port", PORT,
    ]
    print(f"[launcher] starting CausaAI: {' '.join(cmd)} (cwd={root})", flush=True)
    os.execvpe(cmd[0], cmd, os.environ)


if __name__ == "__main__":
    main()
