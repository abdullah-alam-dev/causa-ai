#!/usr/bin/env python3
"""Hugging Face (Gradio SDK, ZeroGPU) Space launcher v2 for CausaAI.

Why v2: ZeroGPU kills any Space whose startup registers no @spaces.GPU
function, so the bare FastAPI app cannot be served directly. This launcher
(1) makes sure the app files are present (local files preferred, else it
downloads the `hf-space` branch of the public GitHub repo), (2) ALWAYS
pip-installs the project's pinned requirements.txt, (3) imports the real
FastAPI app (backend.main:app), mounts a minimal Gradio Blocks app carrying
one @spaces.GPU no-op function onto it at /gradio, and (4) serves the
combined app with uvicorn on 0.0.0.0:7860 in the foreground.

Top-level imports are stdlib-only so pip can freely (re)install every
third-party package before any of them is imported in this process.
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
PORT = 7860
MOUNT_PATH = "/gradio"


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


def install_deps(root: Path) -> None:
    # Always install the pinned requirements (v1's sentinel check let a
    # preinstalled-but-wrong package version slip through on HF images).
    req = root / "requirements.txt"
    print(f"[launcher] installing dependencies from {req}", flush=True)
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "-r", str(req)])


def build_combined(fastapi_app):
    """Mount a minimal Gradio app with one @spaces.GPU no-op onto the API."""
    import gradio as gr
    import spaces

    @spaces.GPU(duration=10)
    def _zero_gpu_noop(text: str) -> str:
        return text

    with gr.Blocks() as demo:
        gr.Markdown("ZeroGPU registration endpoint — the demo itself is the API app at `/`.")
        _in = gr.Textbox(label="Input")
        _out = gr.Textbox(label="Output")
        gr.Button("Run").click(_zero_gpu_noop, inputs=_in, outputs=_out)

    combined = gr.mount_gradio_app(fastapi_app, demo, path=MOUNT_PATH)
    # Make sure the Gradio mount stays reachable even if the API app has
    # catch-all routes: a Starlette Mount only matches its own prefix,
    # so moving it to the front changes nothing for other paths.
    routes = combined.router.routes
    for i, route in enumerate(routes):
        if type(route).__name__ == "Mount" and getattr(route, "path", None) == MOUNT_PATH:
            routes.insert(0, routes.pop(i))
            break
    return combined


def main() -> None:
    root = app_root()
    os.chdir(root)
    install_deps(root)
    # Offline (deterministic) mode is the app default; no API key required.
    os.environ.setdefault("PORT", str(PORT))
    sys.path.insert(0, str(root))

    import uvicorn

    from backend.main import app as fastapi_app

    combined = build_combined(fastapi_app)
    print(f"[launcher] starting CausaAI on 0.0.0.0:{PORT} (cwd={root})", flush=True)
    uvicorn.run(combined, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
