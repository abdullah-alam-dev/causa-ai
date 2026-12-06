# Deploying CausaAI to Hugging Face Spaces (Docker)

Status: prepared and locally verified 2026-12-06. Not yet deployed — deployment requires
account access (Hugging Face login + the GitHub publishing step).

## What was verified locally (same steps the Docker build runs)

- `npm ci && npm run build` in `frontend/` — succeeds (Vite 6, dist ~310 KB total).
- `pip install -r requirements.txt` in a clean venv — succeeds.
- `uvicorn backend.main:app` serving the built frontend:
  - `GET /api/health` → `200 {"status":"ok","gemini_configured":false,...}`
  - `GET /` → `200`, page title "CausaAI — Evidence-driven Incident Investigation"
  - `GET /api/incidents` → `200`, 3 bundled incidents.
- Full test suite: **58/58 passed** (with the frontend built first — see repo CI, which
  builds the frontend before running tests; without `frontend/dist`, `GET /` returns the
  app's deliberate `503 "Build frontend first"` and one smoke test fails by design).

> The Dockerfile itself has **not** been build-tested: Docker is not available on the
> audit machine. Every command inside it was run and verified directly on the host.

## Steps

1. Create a new Space on huggingface.co → SDK: **Docker**, hardware: CPU Basic (free).
2. Push this repository to the Space (or mirror it), keeping the root `Dockerfile`.
3. The Space README must carry this frontmatter (add above the existing README content
   in the *Space* copy only):

   ```yaml
   ---
   title: CausaAI
   emoji: 🔎
   colorFrom: indigo
   colorTo: blue
   sdk: docker
   app_port: 7860
   pinned: false
   ---
   ```

4. Optional secret: `GEMINI_API_KEY` (Space → Settings → Variables and secrets).
   Without it the demo runs in offline/deterministic mode and still works end to end.
5. After the build finishes, verify: open the Space URL, then check
   `<space-url>/api/health` returns `{"status":"ok",...}`.

## Notes

- The container listens on `${PORT:-7860}`; HF Spaces injects no PORT, so it uses 7860.
- Runs as non-root user `appuser` (uid 10001), as HF Spaces requires.
