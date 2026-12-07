<p align="center"><a href="https://abdullah-code-causa-ai.hf.space"><img src="docs/assets/card.svg" width="100%" alt="CausaAI — open the live demo"/></a></p>

<p align="center"><a href="https://abdullah-code-causa-ai.hf.space"><img src="https://img.shields.io/badge/%E2%96%B6_Open_the_live_demo_%E2%80%94_pick_an_incident,_choose_Gemini_%2B_skeptic-1d6b5a?style=for-the-badge&logoColor=white" alt="Open the live demo"/></a></p>

<div align="center">

# CausaAI
### Evidence-Driven AI Incident Investigator

Investigate software failures. Challenge explanations. Trace conclusions to evidence.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-Native_tool_calling-8E75B2?logo=googlegemini&logoColor=white)
![Tests](https://img.shields.io/badge/Regression_tests-58_passed-2EA44F)

[**▶ Live demo**](https://abdullah-code-causa-ai.hf.space) · [Quick start](#quick-start) · [Architecture](#architecture) · [Measured results](#measured-results) · [Evaluation evidence](docs/evaluation.md)

<sub>The hosted demo has live Gemini configured: choose <strong>Gemini + skeptic</strong> for a real model investigation. If the model is unavailable or over quota, the run falls back to offline analysis with a visible notice.</sub>

</div>

CausaAI is an Applied AI Engineering workbench for investigating software incidents. It combines bounded Gemini tool calling, local evidence retrieval, adversarial synthesis and deterministic provenance checks. An interactive React dashboard makes hypotheses, source records, timelines and conditional counterfactuals inspectable.

**The engineering focus:** useful diagnosis without universal abstention, traceable evidence without pretending that a valid citation proves causality, and evaluation that preserves failures alongside successes.

![Actual CausaAI dashboard showing a live Gemini investigation](docs/screenshots/investigation.png)

*Actual application capture: a supported checkout incident diagnosis, source citations, causal assumptions and a two-call investigation trace.*

## What makes it distinctive

- **Bounded investigation:** one native `investigate_incident` call plans support/counterevidence searches; the second model call independently synthesizes from the returned records. Maximum two request attempts, no retries.
- **Open-ended synthesis:** the reviewer can revise, replace or introduce mechanisms instead of being locked to the first call's candidates. It first identifies the actual failed production operation to reduce goal drift.
- **Explicit evidence strength:** supported diagnosis, probable diagnosis, tentative hypothesis and insufficient evidence are separate outcomes. Tentative answers are never scored as successful diagnoses.
- **Inspectable evidence:** TF-IDF retrieval, explicit-ID priority, diversity and temporal/context coverage. Source IDs, exact excerpts and rational quantity normalization are checked locally. Semantic support remains a model judgment.
- **Counterfactuals with exposed assumptions:** a deterministic dependency model recomputes node states, load, capacity and incident thresholds after interventions. It does not claim to discover or prove real-world causality.
- **Honest failure handling:** invalid live output restores the local evidence/search/hypothesis snapshot atomically. Offline mode offers conservative record-dependent leads and tools, without claiming general semantic understanding.
- **A complete local application:** three demo incidents, custom JSON records and optional causal models, evidence inspection, timeline, search, report export and responsive layouts. No database, authentication or external infrastructure; Docker is optional (see [Deployment](#deployment)).

## Measured results

The final frozen diagnostic set contains **six unfamiliar positive incidents and six adversarial/ambiguous incidents**, with randomized source IDs. Expected answers are excluded from inference. The baseline uses the same `gemini-3.5-flash-lite` model, synthesis instructions, reference domains and two-call output ceilings, and receives full source context.

| Final live run | CausaAI | Direct LLM baseline |
|---|---:|---:|
| Correct supported root-event diagnoses | **6/6** | 5/6 |
| False supported adversarial diagnoses | **0/6** | 1/6 |
| Supported answer coverage | 50.0% | 58.3% |
| Supported selective accuracy | 100.0% | 71.4% |
| Live structured completions | 12/12 | 12/12 |
| Returned citation validity | 100% | 100% |
| Explicit contradiction discovery | 1/3 | 2/3 |
| Mean duration, including request pacing | 10.18 s | 10.39 s |
| Total provider-reported tokens | 46,611 | 27,243 |

CausaAI returned six supported diagnoses, five tentative hypotheses and one insufficient-evidence result. The baseline additionally returned two probable answers; including supported/probable answers, its selective accuracy was 55.6%. No tentative answer or fallback was counted as a correct supported diagnosis.

**Important limitations:** this is one small, synthetic diagnostic run, not statistically established superiority or production reliability. The historical replay still produced supported answers on **2/6 cases expected to abstain**, and **1/3 forged-input reviews** promoted an unsupported symptom restatement to diagnosis after rejecting the forged cause. Probable-level calibration is not established. Valid citations do not establish semantic entailment. CausaAI used more tokens and tagged fewer designated contradictions than the baseline.

Read the [full evaluation report](docs/evaluation.md), [sanitized live traces and metrics](artifacts/correction-final-comparison.json), [historical failures](artifacts/correction-final-historical.json), and [publication provenance](artifacts/publication-manifest.json). Recorded provider signatures and workstation paths were removed; incident text and numeric results were preserved. Frozen holdout bytes and hashes remain intact.

## Architecture

```mermaid
flowchart TD
    UI[React investigation dashboard] --> API[FastAPI]
    API --> Input[Validate and project incident records]
    Input --> Retrieval[Local TF-IDF and bounded coverage]
    Retrieval --> Plan[Gemini call 1: investigate and request tools]
    Plan --> Tools[Execute native investigation plan locally]
    Tools --> Sources[Supporting and competing evidence]
    Sources --> Synthesis[Gemini call 2: independent synthesis]
    Synthesis --> Checks[Reference, provenance and chronology checks]
    Checks --> Decision[Explicit decision level and evidence]
    Decision --> UI
    Checks -. invalid response .-> Offline[Atomic local fallback]
    Offline --> UI
    API --> SCM[Explicit dependency and resource model]
    SCM --> Simulation[Deterministic interventions and outcomes]
    Simulation --> UI
```

```mermaid
sequenceDiagram
    participant B as Backend
    participant R as Local retrieval
    participant I as Gemini investigator
    participant S as Gemini synthesis
    B->>R: Retrieve bootstrap and build source manifest
    B->>I: Retrieved records and manifest
    I-->>B: Native tool call with searches and tentative proposals
    B->>R: Execute support and counterevidence searches
    R-->>B: Bounded evidence set and coverage
    B->>S: Original model turn and authentic function response
    Note over I,S: Two model calls maximum; no candidate whitelist
    S-->>B: Outcome, revised hypotheses, competing explanations and level
    B->>B: Verify defensible constraints or restore fallback
```

The first call sees up to six retrieved records plus an ID/time/title/kind manifest. The second sees the union with up to 24 adaptively retrieved records. Small incidents can be retrieved in full; omitted records remain explicitly unreviewed. No evaluation labels or simulation graphs enter investigation reasoning.

Causal event edges impose source-time ordering; observation, intervention and recovery references are distinct. No connected graph, mandatory assumptions or arbitrary edge count is required for a diagnosis. These checks constrain output integrity; they are not a semantic oracle.

<details>
<summary><strong>Counterfactual and mobile screenshots</strong></summary>

![Actual deterministic counterfactual workflow](docs/screenshots/counterfactual.png)

![Actual mobile investigation layout](docs/screenshots/mobile.png)

</details>

## Quick start

Requirements: **Python 3.11+**, **Node.js 20.19+** and npm. CI uses Python 3.11 and Node.js 22 on Linux. Windows is the primary locally verified environment; Linux/macOS use the standard Python/npm commands below. The optional browser QA script currently targets installed Windows Chrome/Edge.

```bash
git clone https://github.com/abdullah-alam-dev/causa-ai.git
cd causa-ai
```

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\start.cmd
```

**Linux / macOS**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. Interactive API documentation: **http://127.0.0.1:8000/docs**. Stop with Ctrl+C. For frontend development, run `npm run dev` in `frontend` alongside FastAPI; Vite proxies `/api` to port 8000.

### Gemini and offline mode

Offline is the default and requires no API key. To enable live investigation, copy `.env.example` to `.env`, set the key on the server, restart FastAPI, select **Gemini + skeptic**, then investigate.

```dotenv
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never use a `VITE_` variable for credentials. Gemini receives retrieved records and the manifest; avoid confidential incident data. The server serializes requests, spaces them by 5.2 seconds and conservatively budgets input/output against 225,000 tokens/minute. Other processes, daily account usage and provider availability are not tracked. Errors produce explicit fallback; browser cancellation does not guarantee cancellation of an in-flight request.

### Your records and causal assumptions

Use **Investigate your records** with a JSON array or `{ "events": [...] }`. Records require unique `id`, `time` and `text`; optional fields are `title`, `kind` and `context`. See [incident.json](examples/incident.json). Up to 200 records, 4,000 characters each; do not mix time-only and ISO timestamps.

An optional explicit simulation `model` can accompany the records; see [modelled-incident.json](examples/modelled-incident.json). Simulation applies each active node's load/capacity effects and compares computed impact with a threshold. Removing downstream failure does not erase upstream or disconnected degradation. The model is an uncalibrated assumption, not a learned forecast. Models are excluded from investigation inputs.

The API exposes `decision_level`. `conclusion` and `root_event` are populated for supported **and probable** answers; consumers must inspect the level. Tentative leads are separate.

## Tests and reproducibility

After installing dependencies and building the frontend:

```bash
# Windows: replace .venv/bin/python with .\.venv\Scripts\python
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/verify_evidence.py
.venv/bin/python scripts/scan_secrets.py --history
```

The verified suite has **58 passing tests** covering protocol handling, atomic fallback, provenance, quantities, chronology, retrieval failure, decision levels, custom records/models and simulation/API validation. Tests and CI require **no paid API or live inference**. Evidence verification recomputes scores from saved results without calling a model. GitHub Actions builds React, runs the tests and checks evidence/secrets on pushes and pull requests.

Optional live reproduction, with a configured key:

```bash
# Approximately 48 provider requests. No retries; consumes your quota.
.venv/bin/python scripts/evaluate_live.py --output artifacts/runs/comparison.json
# Approximately 27 requests, including three historical forged-input reviews.
.venv/bin/python scripts/replay_historical.py --output artifacts/runs/historical.json
```

Run live scripts sequentially to respect process-local pacing. Results can vary; scripts refuse to overwrite an existing run. Reruns write ignored files under `artifacts/runs/`. The dashboard Evaluation lab is a separate **offline historical regression benchmark**, not the live benchmark above.

Optional Windows browser QA, with the server running and Chrome/Edge installed: `node scripts/browser-check.mjs`. Adding `--live` performs one real Gemini UI investigation and consumes quota. Browser captures and exports go to ignored run output.

## Deployment

The root `Dockerfile` builds the React frontend and serves it from FastAPI on `${PORT:-7860}`, in offline mode unless `GEMINI_API_KEY` is set as a host secret. `render.yaml` is a Render Blueprint for the same image. The [live demo](https://abdullah-code-causa-ai.hf.space) is hosted on Hugging Face Spaces; see [deploy/HF_SPACES.md](deploy/HF_SPACES.md).

## Repository map

```text
backend/             FastAPI, retrieval, reasoning, verification and simulation
frontend/            React dashboard, Tailwind CSS and Vite
examples/            Importable incident records and explicit simulation model
tests/               58 regressions; synthetic historical fixtures
scripts/             Evidence checks, secret scan, live evaluation and browser QA
artifacts/           Sanitized frozen benchmarks, traces and publication manifest
docs/                Evaluation methodology, limitations and actual screenshots
deploy/              Hugging Face Spaces deployment notes
Dockerfile           Single-image build (frontend + API); render.yaml for Render
.github/workflows/   API-free automated verification
```

## Scope and security

- The same model can share errors across stages. Supported is an evidence-strength judgment, not proven causality.
- Counterevidence can be omitted in larger corpora under the 30-record ceiling. Current evidence does not establish large-scale production generalization.
- Offline reasoning is explicitly limited. Simulation assumptions and source authenticity are not independently validated.
- `.env`, credentials, virtual environments, installed packages and local archives are excluded. A lightweight scan checks tracked content and Git history; this does not replace careful review.
- No open-source license has been assigned. No license grant is implied by the technology badges.
