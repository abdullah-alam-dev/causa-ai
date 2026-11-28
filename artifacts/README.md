# Evaluation artifacts

These are sanitized publication copies of completed runs, not fresh API calls made during repository preparation.

| File | Purpose |
|---|---|
| `correction-final-holdout.json` | Final frozen six-positive / six-adversarial inputs and evaluation-only labels |
| `correction-final-freeze.json` | Holdout hash recorded before final historical development corrections |
| `correction-final-comparison.json` | Actual pipeline/baseline/offline outputs, model turns, usage and metrics |
| `correction-final-historical.json` | Historical regression replay, including remaining unsafe supported outputs |
| `correction-final-development.json` | Development checks; not independent generalization evidence |
| `correction-live-browser.json` | Real UI-exported live investigation |
| `publication-manifest.json` | Original/sanitized hashes and CRLF-to-LF source provenance |
| `verification.json` | Repository-preparation tests, build and security-check receipt |

Opaque provider signatures and workstation paths were removed. Incident wording, expected answers, model judgments, numeric metrics, usage and timings were retained. Frozen holdout bytes are unchanged. Original iteration clutter is archived locally outside Git. The application source was normalized to LF only; the manifest records evaluated Windows-byte hashes and publication hashes. Runnable evaluation scripts were relocated to `scripts/` and save sanitized results under ignored `artifacts/runs/`.

`python scripts/verify_evidence.py` verifies hashes and recomputes key reported scores. It does not claim that the recorded benchmark establishes universal reliability. See [the full report](../docs/evaluation.md) for the historical stress failures.
