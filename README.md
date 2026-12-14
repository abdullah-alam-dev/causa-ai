<div align="center">

<a href="https://abdullah-code-causa-ai.hf.space"><img src="docs/readme/hero-causa.svg" width="100%" alt="CausaAI cinematic evidence board: deploy, latency, errors and queue nodes wired to a pulsing ROOT CAUSE core under a sweeping magnifier — cross-examines its own conclusions"/></a>

# 🔍 CausaAI
### *The AI investigator that cross-examines its own conclusions.*

**A checkout service is failing. Logs everywhere, answers nowhere.<br/>CausaAI reads the evidence, argues with itself, and shows you exactly why it believes what it believes.**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Gemini](https://img.shields.io/badge/Gemini-native_tool_calling-8E75B2?logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![Tests](https://img.shields.io/badge/tests-58_passing-2EA44F?logo=pytest&logoColor=white)](#-the-proof)

<img src="docs/readme/proof-strip.svg" width="100%" alt="Proof strip: 6/6 root causes, 0/6 false accusations, 100% valid citations, max 2 model calls, 58 tests"/>

| 🕵️ 2 model calls max | 🎯 6/6 root causes found | 🛡️ 0/6 false accusations | 📎 100% valid citations | ✅ 58 tests |
|:---:|:---:|:---:|:---:|:---:|
| bounded, no retries | on the frozen diagnostic set | on adversarial cases | checked locally, every run | no API key needed to run them |

## [▶ Open the live demo — pick an incident, choose *Gemini + skeptic*](https://abdullah-code-causa-ai.hf.space)

[**Your first 60 seconds**](#-your-first-60-seconds) · [**How it investigates**](#-how-it-investigates) · [**Gallery**](#-gallery) · [**The proof**](#-the-proof) · [**Quick start**](#-quick-start) · [**Architecture**](#-architecture) · [**Honest limitations**](#-honest-limitations)

<sub>The hosted demo has live Gemini configured. If the model is unavailable or over quota, the run falls back to offline analysis — with a visible notice, never silently.</sub>

<br/>

<img src="docs/readme/investigation-story.svg" width="100%" alt="Animated investigation story: alert fires, tools gather evidence, the skeptic challenges the hypothesis, counterfactual branches split, verdict with citations"/>

<img src="docs/screenshots/investigation.png" alt="CausaAI dashboard showing a live Gemini investigation with citations and causal assumptions" width="94%"/>

<sub><i>A real investigation: supported diagnosis, source citations, causal assumptions, and the two-call trace that produced them.</i></sub>

</div>

---

## ✨ Your first 60 seconds

1. **Open the [live demo](https://abdullah-code-causa-ai.hf.space)** and pick one of the three built-in incidents — a failing checkout, a mystery outage, a system lying to itself.
2. **Choose *Gemini + skeptic*** and hit investigate. Watch the first model call plan its own evidence searches: what would *support* each theory, and what would *kill* it.
3. **Read the verdict like a detective's notebook.** Every conclusion carries an explicit strength — *supported*, *probable*, *tentative*, or *insufficient evidence* — and every claim points at the exact source record behind it.
4. **Ask "what if?"** The counterfactual lab recomputes the system under your intervention — remove a failure, add capacity — with every assumption exposed, not hidden.

No sign-up. No API key. Sixty seconds from incident to interrogation.

---

## 🧠 How it investigates

Most AI incident tools ask a model once and print whatever it says. CausaAI runs a **two-call adversarial protocol** — and then checks the homework deterministically.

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

- **Bounded investigation.** One native `investigate_incident` call plans support *and* counterevidence searches; a second call synthesizes independently from the returned records. **Maximum two model calls, no retries** — the budget is part of the design.
- **Open-ended synthesis.** The reviewer can revise, replace, or invent mechanisms instead of being locked to the first call's candidates. It first identifies the actual failed production operation, which strangles goal drift early.
- **Explicit evidence strength.** *Supported diagnosis*, *probable diagnosis*, *tentative hypothesis*, and *insufficient evidence* are separate outcomes. A tentative answer is **never** scored as a successful diagnosis.
- **Inspectable evidence.** TF-IDF retrieval with explicit-ID priority, diversity, and temporal/context coverage. Source IDs, exact excerpts, and rational quantity normalization are verified locally; semantic support remains a model judgment — and the README of a lesser project wouldn't tell you that.
- **Counterfactuals with exposed assumptions.** A deterministic dependency model recomputes node states, load, capacity, and incident thresholds after interventions. It does not claim to discover or prove real-world causality.
- **Honest failure handling.** Invalid live output restores the local evidence/search/hypothesis snapshot **atomically**. Offline mode offers conservative, record-dependent leads without pretending to general semantic understanding.
- **A complete local application.** Three demo incidents, custom JSON records, optional causal models, evidence inspection, timeline, search, report export, responsive layouts. No database, no authentication, no external infrastructure.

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

The first call sees up to six retrieved records plus an ID/time/title/kind manifest; the second sees the union with up to 24 adaptively retrieved records. Small incidents can be retrieved in full; omitted records remain explicitly unreviewed. No evaluation labels or simulation graphs leak into investigation reasoning. Causal event edges impose source-time ordering; observation, intervention, and recovery references stay distinct. These checks constrain output integrity — they are not a semantic oracle, and CausaAI never pretends otherwise.

---

## 📸 Gallery

| The investigation | The counterfactual lab |
|:---:|:---:|
| ![CausaAI dashboard showing a live Gemini investigation with citations and causal assumptions](docs/screenshots/investigation.png) | ![Deterministic counterfactual workflow](docs/screenshots/counterfactual.png) |
| *Supported diagnosis, source citations, causal assumptions, two-call trace.* | *Intervene on the model; every assumption exposed, outcomes recomputed.* |

<div align="center">

<img src="docs/screenshots/mobile.png" alt="Mobile investigation layout" width="46%"/>

<sub><i>The same interrogation, pocket-sized — responsive mobile layout.</i></sub>

<img src="docs/readme/counterfactual.svg" width="100%" alt="Animated counterfactual branches splitting from one incident into three simulated outcomes"/>

</div>

---

## 📊 The proof

The final frozen diagnostic set: **six unfamiliar positive incidents and six adversarial/ambiguous incidents**, randomized source IDs, expected answers excluded from inference. The baseline is the same `gemini-3.5-flash-lite` model with the same synthesis instructions and two-call ceilings, given full source context.

| Final live run | CausaAI | Direct LLM baseline |
|---|---:|---:|
| Correct supported root-event diagnoses | **6/6** | 5/6 |
| False supported adversarial diagnoses | **0/6** | 1/6 |
| Supported answer coverage | 50.0% | 58.3% |
| Supported selective accuracy | **100.0%** | 71.4% |
| Live structured completions | 12/12 | 12/12 |
| Returned citation validity | 100% | 100% |
| Explicit contradiction discovery | 1/3 | 2/3 |
| Mean duration, including request pacing | 10.18 s | 10.39 s |
| Total provider-reported tokens | 46,611 | 27,243 |

CausaAI returned six supported diagnoses, five tentative hypotheses, and one insufficient-evidence result. The baseline additionally returned two probable answers; including supported/probable, its selective accuracy was 55.6%. No tentative answer or fallback was counted as a correct supported diagnosis.

> **Read this before you quote the table.** This is one small, synthetic diagnostic run — not statistically established superiority or production reliability. The historical replay still produced supported answers on **2/6 cases expected to abstain**, and **1/3 forged-input reviews** promoted an unsupported symptom restatement to diagnosis after rejecting the forged cause. Probable-level calibration is not established. Valid citations do not establish semantic entailment. CausaAI used more tokens and tagged fewer designated contradictions than the baseline. The failures are published next to the successes, on purpose.

Full evidence: [evaluation report](docs/evaluation.md) · [sanitized live traces and metrics](artifacts/correction-final-comparison.json) · [historical failures](artifacts/correction-final-historical.json) · [publication provenance](artifacts/publication-manifest.json). Recorded provider signatures and workstation paths were removed; incident text and numeric results preserved. Frozen holdout bytes and hashes remain intact.

**58 regression tests** cover protocol handling, atomic fallback, provenance, quantities, chronology, retrieval failure, decision levels, custom records/models, and simulation/API validation. Tests and CI require **no paid API and no live inference**; evidence verification recomputes scores from saved results without calling a model. GitHub Actions builds React, runs the tests, and checks evidence/secrets on pushes and pull requests.

---

## 🚀 Quick start

Requirements: **Python 3.11+**, **Node.js 20.19+** and npm. CI uses Python 3.11 and Node.js 22 on Linux. Windows is the primary locally verified environment.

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

Open **http://127.0.0.1:8000** (API docs at **/docs**). Stop with Ctrl+C. For frontend development, run `npm run dev` in `frontend` alongside FastAPI; Vite proxies `/api` to port 8000.

### Gemini and offline mode

Offline is the default and needs no key. For live investigation, copy `.env.example` to `.env`, set the key server-side, restart, and select **Gemini + skeptic**:

```dotenv
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never use a `VITE_` variable for credentials. Gemini receives retrieved records and the manifest — avoid confidential incident data. The server serializes requests, spaces them by 5.2 seconds, and conservatively budgets against 225,000 tokens/minute. Errors produce explicit fallback; browser cancellation does not guarantee cancellation of an in-flight request.

### Bring your own incident

Use **Investigate your records** with a JSON array or `{ "events": [...] }`. Records require unique `id`, `time`, and `text`; optional `title`, `kind`, `context`. See [incident.json](examples/incident.json). Up to 200 records, 4,000 characters each; don't mix time-only and ISO timestamps.

An optional explicit simulation `model` can accompany the records — see [modelled-incident.json](examples/modelled-incident.json). The model is an uncalibrated assumption, not a learned forecast, and models are excluded from investigation inputs. The API exposes `decision_level`; `conclusion` and `root_event` are populated for supported **and probable** answers, so consumers must inspect the level. Tentative leads are separate.

### Tests and reproducibility

```bash
# Windows: replace .venv/bin/python with .\.venv\Scripts\python
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/verify_evidence.py
.venv/bin/python scripts/scan_secrets.py --history
```

Optional live reproduction (consumes your quota, no retries, run sequentially):

```bash
.venv/bin/python scripts/evaluate_live.py --output artifacts/runs/comparison.json      # ~48 requests
.venv/bin/python scripts/replay_historical.py --output artifacts/runs/historical.json  # ~27 requests
```

Results can vary; scripts refuse to overwrite an existing run. The dashboard Evaluation lab is a separate **offline historical regression benchmark**, not the live benchmark above. Optional Windows browser QA: `node scripts/browser-check.mjs` (adding `--live` performs one real Gemini UI investigation).

### Deployment

The root `Dockerfile` builds the React frontend and serves it from FastAPI on `${PORT:-7860}`, offline unless `GEMINI_API_KEY` is set as a host secret. `render.yaml` is a Render Blueprint for the same image. The [live demo](https://abdullah-code-causa-ai.hf.space) runs on Hugging Face Spaces; see [deploy/HF_SPACES.md](deploy/HF_SPACES.md).

---

## 🗂️ Architecture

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

---

<img src="docs/readme/divider-tape.svg" width="100%" alt="Evidence tape divider: evidence, skeptic, verdict, proof"/>

## ⚖️ Honest limitations

- The same model can share errors across stages. *Supported* is an evidence-strength judgment, not proven causality.
- Counterevidence can be omitted in larger corpora under the 30-record ceiling. Current evidence does not establish large-scale production generalization.
- Offline reasoning is explicitly limited. Simulation assumptions and source authenticity are not independently validated.
- `.env`, credentials, virtual environments, installed packages, and local archives are excluded. A lightweight scan checks tracked content and Git history; it does not replace careful review. See [SECURITY.md](SECURITY.md).
- No open-source license has been assigned; no license grant is implied by the technology badges.

---

<div align="center">

### *Anyone can ask an AI what broke. CausaAI makes it prove it.*

**[▶ Run an investigation](https://abdullah-code-causa-ai.hf.space)** · Built by [Abdullah Alam](https://github.com/abdullah-alam-dev)

</div>
