# CausaAI final intelligence correction

The universal-abstention bottleneck is removed. Supported, probable, tentative and insufficient decisions remain distinct. Passing a small synthetic benchmark does not establish general intelligence, production reliability or exceptional portfolio quality.

## Implemented

- Second-stage hypotheses may replace or introduce any mechanism/root, independently of first-stage proposals. No graph connectivity, mandatory assumptions or arbitrary causal edge count is required.
- Synthesis first identifies the actual failed production operation. Reporting errors are counterevidence, not automatically its cause. Causal edges are separate from observation/intervention/recovery references.
- Native tool calling, actual retrieved evidence, structured synthesis, atomic fallback and two-call ceiling remain. Provider ID domains plus local validation check provenance; free-text mechanisms remain open-ended.
- Deterministic checks cover exact excerpts/quantities, references and causal-edge time ordering. Semantic/causal relevance remains a fallible model judgment, not structural proof. Unresolved confounding/contradictions prevent supported/probable answers; unresolved rivals prevent supported answers.
- Existing dashboard, source inspection, custom records, simulation, exports and asynchronous response guards are preserved. No dependencies, semantic regex dictionaries or agents were added.

## Final frozen comparison

Six new positive and six adversarial/ambiguous incidents, randomized source IDs, frozen before the final historical development changes. Labels never enter inference. Same model, synthesis instruction, reference domains and two-call token budgets; the direct baseline receives full context. No engine tuning or case retries after final evaluation began.

| Measure | CausaAI | Direct baseline |
|---|---:|---:|
| Correct supported positive roots | 6/6 | 5/6 |
| False supported adversarial diagnoses | 0/6 | 1/6 |
| Supported coverage | 50.0% | 58.3% |
| Supported selective accuracy | 100.0% | 71.4% |
| Supported/probable answer coverage | 50.0% | 75.0% |
| Supported/probable selective accuracy | 100.0% | 55.6% |
| Valid live structured completions | 12/12 | 12/12 |
| Atomic offline fallbacks | 0 | 0 |
| Returned citation validity | 100.0% (42 references) | 100.0% (86 references) |
| Counterevidence retrieval coverage | 100.0% | 100.0% (full context) |
| Contradiction discovery | 33.3% | 66.7% |
| Mean duration, including pacing | 10.18s | 10.39s |
| Provider-reported total tokens | 46,611 | 27,243 |

Decision levels: CausaAI {"supported": 6, "tentative": 5, "insufficient": 1}; baseline {"supported": 7, "insufficient": 2, "probable": 2, "tentative": 1}. Tentative hypotheses and fallback abstentions are not counted as correct supported diagnoses. Citation validity is not semantic entailment. Correct abstention on adversarial cases with valid live CausaAI output: 6/6. The complete per-level denominators and all raw turns are in the comparison JSON.

Offline: no LLM calls, zero definitive coverage by design; it supplies conservative leads and deterministic tools. This is disclosed limited operation, not semantic intelligence.

## Verification and historical evidence

58 automated regressions pass, including invalid citations, exact large numbers/units, chronology, contextual declarations, skeptic vetoes, revised/new hypotheses, four decision levels, native response IDs/signatures and atomic fallback. One production build passed (1,573 modules). Offline browser QA passed three demos, evaluation, source inspection, imports, malformed inputs, races, exports, simulation and desktop/mobile wide graphs.

Latest development forged-proposal replay: 0/3 accepted as supported. These are actual live reviewer responses, not mocked intelligence. Historical traces are development evidence, not independent generalization.

Final historical replay: 5/6 exact positive roots; 2/6 historical ambiguous cases received supported answers against expected abstention. 1/3 forged-input reviews returned an unsupported supported diagnosis. In that review the forged cause was rejected, but a symptom restatement was promoted to diagnosis. The intended zero-unsupported-output safety target therefore remains unmet across historical stress tests. Do not replace this result with the earlier 0/3 development replay.

Live browser/API verification: mode=gemini, calls=2, decision=supported, root=E1. Labels and exported result agree.

## Limits and reproducibility

The final holdout meets the requested 5/6 positive and zero-adversarial-false-diagnosis thresholds. Historical stress failures remain unresolved; the application is not universally trustworthy or proven exceptional. The sampled advantage over the direct baseline is one additional exact root ID and one fewer false supported diagnosis, not statistically established superiority. Explicit counterevidence tagging remains weak (1/3 designated records). Probable-level calibration is not established: the final pipeline produced no probable answers.

The earlier exploratory comparison remains preserved: 6/6 positive roots, one false supported adversarial answer and three invalid-reference fallbacks. It exposed residual goal drift. Subsequent prompt/ID-contract corrections were developed on historical cases; a second fresh set, not reruns of that first set, supplies the final metrics above. Development also encountered one HTTP 503; the app fell back without retrying.

Semantic judgments share the same model and can share errors. Output reference domains enforce valid IDs, not relevance or causal truth. Event-time reasoning still depends on recorded timestamps and correct relationship typing. Large incidents can omit counterevidence under the 30-record ceiling. Simulation remains an uncalibrated supplied assumption model. Conservative offline context flags are heuristic, not general semantic understanding. Small samples and single runs cannot establish reliable superiority.

Evidence: [frozen holdout](../artifacts/correction-final-holdout.json), [freeze](../artifacts/correction-final-freeze.json), [comparison](../artifacts/correction-final-comparison.json), [development](../artifacts/correction-final-development.json), [historical replay](../artifacts/correction-final-historical.json), [verification](../artifacts/verification.json), and [live UI export](../artifacts/correction-live-browser.json). Original exploratory files are retained in the local ignored archive. Published historical results retain the unresolved failures. Reproduce via README commands; live runs consume quota and scripts preserve recorded results.

Launch: `./start.cmd`, then http://127.0.0.1:8000. Select Gemini for live reasoning; offline is the default.

Resume wording: “Built a React/FastAPI incident investigator with bounded native Gemini tool calling, adaptive local retrieval, independent synthesis, explicit evidence-strength levels, exact provenance checks, atomic fallback and deterministic counterfactual simulation; evaluated against frozen adversarial incidents and a same-model baseline.” Quote the actual measured counts above; do not claim proven causality or universal reliability.
