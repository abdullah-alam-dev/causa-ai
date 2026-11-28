import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowUpRight,
  AudioLines,
  Beaker,
  BookOpen,
  Check,
  CheckCheck,
  ChevronDown,
  ChevronRight,
  Clock3,
  Code2,
  Download,
  FileText,
  Fingerprint,
  FlaskConical,
  GitBranch,
  Info,
  Layers3,
  LoaderCircle,
  Play,
  RotateCcw,
  Search,
  ShieldCheck,
  ShieldQuestion,
  Sparkles,
  Terminal,
  Waypoints,
  X,
  Zap,
} from "lucide-react";
import "./style.css";

const icons = {
  change: GitBranch,
  log: Terminal,
  metric: Activity,
  alert: Zap,
};
const tabs = [
  ["investigation", "Investigation", Fingerprint],
  ["counterfactual", "Time machine", Clock3],
  ["evidence", "Evidence locker", Layers3],
  ["evaluation", "Evaluation lab", FlaskConical],
];
async function api(path, options) {
  const r = await fetch("/api" + path, options);
  if (!r.ok) {
    let msg;
    try {
      msg = (await r.json()).detail;
    } catch {
      msg = "Request failed";
    }
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return r.json();
}
const post = (body) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});
const pct = (n) => (n == null ? "—" : `${Math.round(n * 100)}%`);

function App() {
  const [incidents, setIncidents] = useState([]),
    [incident, setIncident] = useState(null),
    [tab, setTab] = useState("investigation"),
    [result, setResult] = useState(null),
    [progress, setProgress] = useState([]),
    [running, setRunning] = useState(false),
    [mode, setMode] = useState("offline"),
    [health, setHealth] = useState(null),
    [error, setError] = useState(""),
    [selected, setSelected] = useState(null),
    [interventions, setInterventions] = useState({}),
    [sim, setSim] = useState(null),
    [simBusy, setSimBusy] = useState(false),
    [evaluation, setEvaluation] = useState(null),
    [evalBusy, setEvalBusy] = useState(false),
    [query, setQuery] = useState(""),
    [hits, setHits] = useState(null),
    [searchBusy, setSearchBusy] = useState(false),
    [showTrace, setShowTrace] = useState(false),
    [showImport, setShowImport] = useState(false),
    [recordText, setRecordText] = useState(""),
    [simulationInputs, setSimulationInputs] = useState({});
  const controller = useRef(null),
    simVersion = useRef(0),
    searchVersion = useRef(0),
    importVersion = useRef(0);
  useEffect(() => {
    let alive = true;
    Promise.all([api("/incidents"), api("/health")])
      .then(([list, h]) => {
        if (alive) {
          setIncidents(list);
          setIncident(list[0]);
          setHealth(h);
          investigate(list[0], "offline");
        }
      })
      .catch((e) =>
        setError(
          "Backend unavailable. Start FastAPI on port 8000. " + e.message,
        ),
      );
    return () => {
      alive = false;
      importVersion.current++;
      controller.current?.abort();
    };
  }, []);
  async function investigate(s = incident, m = mode) {
    controller.current?.abort();
    const c = new AbortController();
    controller.current = c;
    setRunning(true);
    setError("");
    setResult(null);
    setProgress([]);
    try {
      const r = await fetch(
        s.id === "custom"
          ? "/api/investigate"
          : `/api/incidents/${s.id}/investigate`,
        {
          ...post(
            s.id === "custom" ? { mode: m, events: s.events } : { mode: m },
          ),
          signal: c.signal,
        },
      );
      if (!r.ok) {
        const data = await r.json();
        throw new Error(
          JSON.stringify(data.detail || "Investigation request failed"),
        );
      }
      const reader = r.body.getReader(),
        decoder = new TextDecoder();
      let buffer = "";
      const consume = (line) => {
        if (controller.current !== c || c.signal.aborted) return;
        if (!line.trim()) return;
        const item = JSON.parse(line);
        if (item.type === "progress") setProgress((p) => [...p, item]);
        if (item.type === "result") setResult(item.data);
      };
      while (true) {
        const { value, done } = await reader.read();
        buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
        let index;
        while ((index = buffer.indexOf("\n")) >= 0) {
          consume(buffer.slice(0, index));
          buffer = buffer.slice(index + 1);
        }
        if (done) {
          consume(buffer);
          break;
        }
      }
    } catch (e) {
      if (controller.current === c && e.name !== "AbortError")
        setError(e.message);
    } finally {
      if (controller.current === c) setRunning(false);
    }
  }
  function switchIncident(id) {
    importVersion.current++;
    const s = incidents.find((s) => s.id === id);
    simVersion.current++;
    searchVersion.current++;
    setSearchBusy(false);
    setSimulationInputs({});
    setIncident(s);
    setSelected(null);
    setInterventions({});
    setSim(null);
    setSimBusy(false);
    setHits(null);
    setQuery("");
    investigate(s, mode);
  }
  async function changeIntervention(id, value) {
    const next = { ...interventions };
    if (value === "auto") delete next[id];
    else next[id] = value === "on";
    setInterventions(next);
    setSimBusy(true);
    const version = ++simVersion.current;
    try {
      const r = await api(
        incident.id === "custom"
          ? "/simulate"
          : `/incidents/${incident.id}/simulate`,
        post({
          interventions: next,
          ...simulationInputs,
          ...(incident.id === "custom" ? { model: incident.model } : {}),
        }),
      );
      if (version === simVersion.current) setSim(r);
    } catch (e) {
      if (version === simVersion.current) {
        setError(e.message);
        setSim(null);
        setInterventions({});
      }
    } finally {
      if (version === simVersion.current) setSimBusy(false);
    }
  }
  async function evaluate() {
    setEvalBusy(true);
    setError("");
    try {
      setEvaluation(await api("/evaluation"));
    } catch (e) {
      setError(e.message);
    } finally {
      setEvalBusy(false);
    }
  }
  async function search(e) {
    e.preventDefault();
    const version = ++searchVersion.current;
    setSearchBusy(true);
    try {
      const next = await api(
        incident.id === "custom"
          ? `/evidence?q=${encodeURIComponent(query)}`
          : `/incidents/${incident.id}/evidence?q=${encodeURIComponent(query)}`,
        incident.id === "custom"
          ? post({ events: incident.events })
          : undefined,
      );
      if (version === searchVersion.current) setHits(next);
    } catch (e) {
      if (version === searchVersion.current) setError(e.message);
    } finally {
      if (version === searchVersion.current) setSearchBusy(false);
    }
  }
  async function importRecords() {
    const version = ++importVersion.current;
    try {
      const parsed = JSON.parse(recordText),
        events = Array.isArray(parsed) ? parsed : parsed.events;
      if (!Array.isArray(events) || events.length < 2 || events.length > 200)
        throw new Error(
          "Provide 2–200 records as a JSON array or {events:[…]}",
        );
      if (
        events.some(
          (e) =>
            !e ||
            typeof e.id !== "string" ||
            typeof e.time !== "string" ||
            typeof e.text !== "string" ||
            (e.title != null && typeof e.title !== "string") ||
            (e.kind != null && !Object.hasOwn(icons, e.kind)) ||
            (e.context != null &&
              !["observed", "example", "untrusted", "hypothetical"].includes(
                e.context,
              )) ||
            !/^[a-zA-Z0-9_-]{1,40}$/.test(e.id) ||
            !e.text.trim() ||
            e.text.length > 4000,
        ) ||
        new Set(events.map((e) => e.id)).size !== events.length
      )
        throw new Error(
          "Each record needs a unique string id, time and text. kind must be change, log, metric or alert.",
        );
      const validated = await api(
        "/validate",
        post({
          events,
          model: Array.isArray(parsed) ? null : (parsed.model ?? null),
        }),
      );
      if (version !== importVersion.current) return;
      const s = {
        id: "custom",
        name: "Your incident records",
        service: "user-supplied",
        severity: "CUSTOM",
        date: "User supplied",
        summary:
          "User-supplied records · processed in memory, not stored on the server.",
        events: validated.events.map((e) => ({
          ...e,
          title: e.title || e.id,
          kind: e.kind || "log",
        })),
        nodes: validated.model?.nodes || [],
        model: validated.model,
        simulation: validated.model?.simulation,
        simulated_baseline: validated.simulated_baseline,
        baseline: "—",
        unit: validated.model?.unit || "",
        metric: "No observed impact supplied",
      };
      controller.current?.abort();
      searchVersion.current++;
      simVersion.current++;
      setSearchBusy(false);
      setSimBusy(false);
      setSimulationInputs({});
      setIncidents((list) => [...list.filter((i) => i.id !== "custom"), s]);
      setIncident(s);
      setSelected(null);
      setHits(null);
      setQuery("");
      setSim(null);
      setInterventions({});
      setShowImport(false);
      setTab("investigation");
      investigate(s, mode);
    } catch (e) {
      if (version === importVersion.current) setError(e.message);
    }
  }
  function exportReport() {
    const data = {
      incident: incident.id,
      records: incident.events,
      causal_model: incident.model || {
        nodes: incident.nodes,
        simulation: incident.simulation,
        unit: incident.unit,
      },
      investigation: result,
      counterfactual: sim,
    };
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = `causaai-${incident.id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }
  async function recomputeSimulation(e) {
    e.preventDefault();
    setSimBusy(true);
    const version = ++simVersion.current;
    try {
      const next = await api(
        incident.id === "custom"
          ? "/simulate"
          : `/incidents/${incident.id}/simulate`,
        post({
          interventions,
          ...simulationInputs,
          ...(incident.id === "custom" ? { model: incident.model } : {}),
        }),
      );
      if (version === simVersion.current) setSim(next);
    } catch (e) {
      if (version === simVersion.current) {
        setError(e.message);
        setSim(null);
      }
    } finally {
      if (version === simVersion.current) setSimBusy(false);
    }
  }
  const conclusion = result?.hypotheses.find((h) => h.id === result.conclusion),
    lead = result?.hypotheses.find((h) => h.id === result.tentative_lead),
    evidence = incident?.events.find((e) => e.id === selected);
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            setTab("investigation");
          }}
        >
          <span className="brand-symbol">
            <Fingerprint size={26} />
          </span>
          Causa<span className="mint">AI</span>
          <span className="brand-dot" />
        </a>
        <div className="workspace-label">INVESTIGATION WORKSPACE</div>
        <nav>
          {tabs.map(([id, label, Icon]) => (
            <button
              key={id}
              className={`nav-item ${tab === id ? "active" : ""}`}
              onClick={() => setTab(id)}
            >
              <Icon size={19} />
              {label}
              {id === "investigation" && <span className="nav-count">03</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-divider" />
        <div className="workspace-label">
          CASE FILES <span>{incidents.length}</span>
        </div>
        <div className="case-list">
          {incidents.map((s, i) => (
            <button
              key={s.id}
              className={`case-item ${incident?.id === s.id ? "selected" : ""}`}
              onClick={() => switchIncident(s.id)}
              disabled={running}
            >
              <span className="case-index">0{i + 1}</span>
              <span>
                {s.name}
                <small>{s.service}</small>
              </span>
              {incident?.id === s.id && <span className="live-dot" />}
            </button>
          ))}
        </div>
        <div className="sidebar-bottom">
          <div className="engine-card">
            <div>
              <span className="live-dot" /> LOCAL ENGINE ONLINE
            </div>
            <p>
              Evidence first.
              <br />
              Assumptions exposed.
            </p>
            <span>TF-IDF retrieval · Boolean SCM</span>
          </div>
          <div className="profile">
            <span className="avatar">CA</span>
            <div>
              Applied AI workspace<small>Local · No external storage</small>
            </div>
            <ShieldCheck size={17} />
          </div>
        </div>
      </aside>
      <main>
        <header className="topbar">
          <div>
            <span className="muted">Workspace</span>
            <ChevronRight size={14} />
            <span>{tabs.find((t) => t[0] === tab)?.[1]}</span>
          </div>
          <div className="topbar-right">
            <span className="local-tag">
              <span className="live-dot" />{" "}
              {result?.mode === "gemini"
                ? "GEMINI CONNECTED"
                : "DETERMINISTIC OFFLINE"}
            </span>
            <a
              href="/docs"
              target="_blank"
              rel="noreferrer"
              className="docs-link"
            >
              <Code2 size={16} /> API docs
            </a>
          </div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">
                <span /> EVIDENCE-DRIVEN INCIDENT INVESTIGATION
              </div>
              <h1>
                {tab === "investigation"
                  ? "Every failure leaves a trail."
                  : tab === "counterfactual"
                    ? "Change the cause. Rewrite the outcome."
                    : tab === "evidence"
                      ? "Nothing without evidence."
                      : "Put the investigator to the test."}
              </h1>
              <p>
                {tab === "investigation"
                  ? "Investigate the incident. Challenge the obvious. Follow the evidence."
                  : tab === "counterfactual"
                    ? "Intervene on a causal event and trace what happens next."
                    : tab === "evidence"
                      ? "Search the original records. Inspect exactly what supports each claim."
                      : "Reproducible measurements against known incident ground truth."}
              </p>
            </div>
            <button
              className="secondary"
              onClick={() => {
                importVersion.current++;
                setShowImport(!showImport);
              }}
            >
              <FileText size={16} /> Investigate your records
            </button>
          </div>
          {showImport && (
            <section className="panel import-panel">
              <PanelHead icon={FileText} title="Investigate your incident" />
              <p>
                Paste a JSON array or an object with an events array. Each
                record needs id, time (HH:MM:SS or ISO-8601), and text.
                Optional: title, kind, context, and an explicit model object.
                Records stay in memory; Gemini mode sends only retrieved
                evidence to Google.
              </p>
              <input
                type="file"
                accept=".json,application/json"
                aria-label="Load incident JSON"
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  if (f) {
                    if (f.size > 1000000) {
                      setError("JSON file must be below 1 MB");
                      return;
                    }
                    setRecordText(await f.text());
                  }
                }}
              />
              <textarea
                aria-label="Incident records JSON"
                value={recordText}
                onChange={(e) => setRecordText(e.target.value)}
                rows={9}
                placeholder={
                  '[{"id":"R1","time":"10:00:00","text":"Describe a change or observation"},{"id":"R2","time":"10:01:00","text":"Describe the next observation"}]'
                }
              />
              <div>
                <button
                  className="primary"
                  disabled={running || !recordText.trim()}
                  onClick={importRecords}
                >
                  <Play size={15} /> Investigate records
                </button>
                <button
                  className="secondary"
                  onClick={() => {
                    importVersion.current++;
                    setShowImport(false);
                  }}
                >
                  Close
                </button>
              </div>
            </section>
          )}
          {error && (
            <div className="error-banner" role="alert">
              {error}
              <button onClick={() => setError("")} aria-label="Dismiss error">
                <X size={16} />
              </button>
            </div>
          )}
          {!incident ? (
            <div className="loading">
              <LoaderCircle className="spin" /> Connecting to investigation
              engine…
            </div>
          ) : (
            <>
              <section className="incident-bar">
                <label className="mobile-case-switcher">
                  <span>CASE FILE</span>
                  <select
                    aria-label="Select incident"
                    value={incident.id}
                    disabled={running}
                    onChange={(e) => switchIncident(e.target.value)}
                  >
                    {incidents.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="incident-icon">
                  <AudioLines size={25} />
                </div>
                <div className="incident-identity">
                  <div>
                    <span className="severity">{incident.severity}</span>
                    <span className="mono muted">
                      INC-
                      {String(incidents.indexOf(incident) + 1).padStart(3, "0")}
                    </span>
                    <span className="synthetic">
                      {incident.id === "custom"
                        ? "USER RECORDS"
                        : "SYNTHETIC DEMO"}
                    </span>
                  </div>
                  <h2>{incident.name}</h2>
                </div>
                <div className="incident-meta">
                  <span>SERVICE</span>
                  <strong className="mono">{incident.service}</strong>
                </div>
                <div className="incident-meta date-meta">
                  <span>DETECTED</span>
                  <strong>{incident.date}</strong>
                </div>
                <div className="incident-controls">
                  <label className="mode-select">
                    <select
                      aria-label="Investigation mode"
                      value={mode}
                      disabled={running}
                      onChange={(e) => setMode(e.target.value)}
                    >
                      <option value="offline">Offline engine</option>
                      <option value="gemini">Gemini + skeptic</option>
                    </select>
                    <ChevronDown size={14} />
                  </label>
                  <button
                    className="primary"
                    disabled={running}
                    onClick={() => investigate()}
                  >
                    {running ? (
                      <LoaderCircle size={16} className="spin" />
                    ) : (
                      <Play size={15} fill="currentColor" />
                    )}
                    {running ? "Investigating…" : "Investigate"}
                  </button>
                </div>
              </section>
              {mode === "gemini" && !health?.gemini_configured && (
                <div className="notice">
                  <Info size={16} /> Gemini has no server key configured. Runs
                  will explicitly fall back to offline mode.
                </div>
              )}
              {result?.warnings.map((w, i) => (
                <div className="notice" key={i}>
                  <Info size={16} />
                  {w}
                </div>
              ))}
              {tab === "investigation" && (
                <>
                  <div className="stats-grid">
                    <Stat
                      icon={Waypoints}
                      label="CAUSAL EVENTS"
                      value={incident.nodes.length}
                      sub="Connected by explicit dependencies"
                    />
                    <Stat
                      icon={ShieldQuestion}
                      label="HYPOTHESES TESTED"
                      value={result?.hypotheses.length ?? "—"}
                      sub={
                        result
                          ? `${result.hypotheses.filter((h) => h.verdict === "rejected").length} rejected by skeptical review`
                          : "Awaiting investigation"
                      }
                      accent="purple"
                    />
                    <Stat
                      icon={ShieldCheck}
                      label="VERIFIED EXCERPTS"
                      value={
                        result
                          ? `${result.integrity.supported}/${result.integrity.total}`
                          : "—"
                      }
                      sub="Exact source provenance checks"
                      accent="mint"
                    />
                    <Stat
                      icon={Zap}
                      label="OBSERVED IMPACT"
                      value={incident.baseline + incident.unit}
                      sub={incident.metric}
                      accent="orange"
                    />
                  </div>
                  <div className="investigation-grid">
                    <section className="panel graph-panel">
                      <PanelHead
                        icon={GitBranch}
                        title="Causal reconstruction"
                        extra={<span className="pill">ASSUMPTION MODEL</span>}
                      />
                      <div className="panel-description">
                        From first change to downstream failure. Select a node
                        to inspect its evidence.
                      </div>
                      <CausalGraph
                        incident={incident}
                        states={null}
                        selected={selected}
                        onSelect={setSelected}
                      />
                      <div className="graph-footer">
                        <span>
                          <i className="legend-dot mint-bg" />
                          Trigger / condition
                        </span>
                        <span>
                          <i className="legend-dot purple-bg" />
                          Propagation
                        </span>
                        <span>
                          <i className="legend-dot orange-bg" />
                          Impact
                        </span>
                        <span className="graph-assumption">
                          Curated causal edges
                        </span>
                      </div>
                    </section>
                    <section className="panel finding-panel">
                      <div className="finding-top">
                        <ShieldCheck size={20} />
                        <span>INVESTIGATOR’S FINDING</span>
                        <span className="mini-badge">
                          {result ? "REVIEWED" : "PENDING"}
                        </span>
                      </div>
                      <div className="finding-orbit">
                        <Fingerprint size={38} />
                      </div>
                      <h2>
                        {running
                          ? "Following the evidence…"
                          : conclusion?.title || (lead ? `Tentative lead: ${lead.title}` : "Conclusion withheld")}
                      </h2>
                      <p>
                        {conclusion?.mechanism || lead?.mechanism ||
                          result?.abstention_reason ||
                          "The engine requires supporting evidence and a skeptical review before accepting a conclusion."}
                      </p>
                      <div className="confidence">
                        <span>Evidence assessment</span>
                        <strong>
                          {result?.decision_level === "supported" ? "Supported diagnosis" : result?.decision_level === "probable" ? "Probable diagnosis" : result?.decision_level === "tentative" ? "Tentative hypothesis" : "Insufficient evidence"}
                        </strong>
                      </div>
                      <hr
                        style={{
                          border: 0,
                          borderTop: "1px solid #355548",
                          margin: "10px 0",
                        }}
                      />
                      <div className="finding-note">
                        <Info size={14} />
                        <span>
                          Source excerpts checked separately; causality
                          remains inferred.{" "}
                          {result?.mode === "gemini"
                            ? "Gemini reasoning with deterministic gates."
                            : "Content-based local heuristics; no LLM used."}
                        </span>
                      </div>
                      <button
                        className="text-action"
                        onClick={() => setTab("counterfactual")}
                      >
                        Test an alternate reality <Clock3 size={15} />
                      </button>
                    </section>
                  </div>
                  <div className="lower-grid">
                    <section className="panel">
                      <PanelHead
                        icon={ShieldQuestion}
                        title="Competing hypotheses"
                        extra={
                          <span className="muted small">
                            Evidence over intuition
                          </span>
                        }
                      />
                      <div className="hypothesis-list">
                        {result?.hypotheses.map((h, i) => (
                          <Hypothesis
                            key={h.id}
                            h={h}
                            index={i}
                            onEvidence={setSelected}
                          />
                        ))}
                        {!result && (
                          <div className="empty-state">
                            <LoaderCircle className={running ? "spin" : ""} />
                            <p>
                              {running
                                ? "Retrieving evidence and challenging hypotheses…"
                                : "Run an investigation to compare explanations."}
                            </p>
                          </div>
                        )}
                      </div>
                    </section>
                    <section className="panel timeline-panel">
                      <PanelHead
                        icon={Clock3}
                        title="Incident timeline"
                        extra={
                          <span className="mono small muted">
                            {incident.events.length} RECORDS
                          </span>
                        }
                      />
                      <div className="timeline-list">
                        {(
                          result?.timeline ||
                          [...incident.events].sort((a, b) =>
                            a.time.includes("T")
                              ? Date.parse(a.time) - Date.parse(b.time)
                              : a.time.localeCompare(b.time),
                          )
                        ).map((e) => (
                          <button
                            className={`timeline-item ${selected === e.id ? "selected" : ""}`}
                            key={e.id}
                            onClick={() => setSelected(e.id)}
                          >
                            <span className={`timeline-marker ${e.kind}`}>
                              {React.createElement(
                                Object.hasOwn(icons, e.kind)
                                  ? icons[e.kind]
                                  : Terminal,
                                {
                                  size: 13,
                                },
                              )}
                            </span>
                            <span className="mono timestamp">{e.time}</span>
                            <span className="timeline-copy">
                              {e.title}
                              <small>
                                {e.kind.toUpperCase()} · {e.id}
                              </small>
                            </span>
                            <ChevronRight size={14} />
                          </button>
                        ))}
                      </div>
                    </section>
                  </div>
                </>
              )}
              {tab === "counterfactual" && !incident.nodes.length && (
                <div className="panel empty-state">
                  <Info />
                  <p>
                    No causal simulation model was supplied for these records.
                    Investigation does not infer proven causal edges.
                  </p>
                </div>
              )}
              {tab === "counterfactual" && incident.nodes.length > 0 && (
                <div className="simulation-layout">
                  <section className="panel intervention-panel">
                    <PanelHead
                      icon={Clock3}
                      title="Counterfactual time machine"
                    />
                    <div className="panel-description">
                      Set an event to absent or present. Descendants recompute
                      from their AND / OR dependency rules.
                    </div>
                    <div className="intervention-list">
                      <form
                        className="simulation-parameters"
                        onSubmit={recomputeSimulation}
                      >
                        <label>
                          Arrival rate (per second)
                          <input
                            type="number"
                            min="0.001"
                            max="1000000"
                            step="any"
                            required
                            value={
                              simulationInputs.arrival_rate ??
                              incident.simulation?.arrival_rate ??
                              ""
                            }
                            onChange={(e) =>
                              setSimulationInputs((p) => ({
                                ...p,
                                arrival_rate: Number(e.target.value),
                              }))
                            }
                          />
                        </label>
                        <label>
                          Nominal capacity (per second)
                          <input
                            type="number"
                            min="0.001"
                            max="1000000"
                            step="any"
                            required
                            value={
                              simulationInputs.capacity ??
                              incident.simulation?.capacity ??
                              ""
                            }
                            onChange={(e) =>
                              setSimulationInputs((p) => ({
                                ...p,
                                capacity: Number(e.target.value),
                              }))
                            }
                          />
                        </label>
                        <button className="secondary" disabled={simBusy}>
                          Apply parameters
                        </button>
                        <small>
                          Each active node applies its own load or capacity
                          effect, including disconnected degradation.
                        </small>
                      </form>
                      {incident.nodes.map((n) => (
                        <div className="intervention-row" key={n.id}>
                          <div>
                            <span className="mono small mint">{n.event}</span>
                            <strong>{n.label}</strong>
                            <small>
                              {n.parents.length
                                ? `${n.rule.toUpperCase()} (${n.parents.join(", ")})`
                                : "Root condition"}
                            </small>
                          </div>
                          <select
                            aria-label={`Intervene on ${n.label}`}
                            value={
                              n.id in interventions
                                ? interventions[n.id]
                                  ? "on"
                                  : "off"
                                : "auto"
                            }
                            onChange={(e) =>
                              changeIntervention(n.id, e.target.value)
                            }
                          >
                            <option value="auto">Observed</option>
                            <option value="off">Absent</option>
                            <option value="on">Present</option>
                          </select>
                        </div>
                      ))}
                    </div>
                    <button
                      className="secondary full"
                      onClick={() => {
                        simVersion.current++;
                        setInterventions({});
                        setSimulationInputs({});
                        setSim(null);
                        setSimBusy(false);
                      }}
                    >
                      <RotateCcw size={15} /> Reset to observed reality
                    </button>
                    <div className="model-note">
                      <Info size={17} />
                      <p>
                        Interventions replace a node’s equation, including
                        internal nodes. Downstream effects are then recomputed.
                        No LLM predicts these outcomes.
                      </p>
                    </div>
                  </section>
                  <div className="simulation-results">
                    <section className="panel">
                      <PanelHead
                        icon={GitBranch}
                        title="Alternate causal path"
                        extra={
                          <span className="pill purple">
                            {Object.keys(interventions).length} INTERVENTIONS
                          </span>
                        }
                      />
                      <CausalGraph
                        incident={incident}
                        states={sim?.states}
                        selected={selected}
                        onSelect={setSelected}
                      />
                      <div className="graph-footer">
                        <span>
                          <i className="legend-dot mint-bg" />
                          Active event
                        </span>
                        <span>
                          <i className="legend-dot inactive-bg" />
                          Inactive event
                        </span>
                      </div>
                    </section>
                    <section
                      className={`panel outcome-panel ${sim?.prevented ? "prevented" : ""}`}
                      aria-live="polite"
                    >
                      <div>
                        <div className="eyebrow">
                          SIMULATED OUTCOME{" "}
                          {simBusy && (
                            <LoaderCircle size={13} className="spin" />
                          )}
                        </div>
                        <h2>{sim?.outcome || "Observed incident"}</h2>
                        <p>
                          {sim?.prevented
                            ? "Computed impact is below the incident threshold under these assumptions."
                            : "Computed impact exceeds the incident threshold; background overload can persist after structural paths are removed."}
                        </p>
                      </div>
                      <div className="outcome-metric">
                        <span>{incident.metric}</span>
                        <div>
                          <del>
                            {sim?.prevented
                              ? (sim.baseline ??
                                  incident.simulated_baseline?.value) +
                                incident.unit
                              : ""}
                          </del>
                          <strong>
                            {(sim?.value ??
                              incident.simulated_baseline?.value ??
                              "—") + incident.unit}
                          </strong>
                        </div>
                        <small>
                          Computed from load and capacity assumptions
                        </small>
                      </div>
                    </section>
                    <p className="limitation">
                      <Info size={15} />
                      {sim?.limitation ||
                        "Assumption-based Boolean dependencies and finite-capacity equations. Computed impact is a simulation, not proof or a real-world forecast."}
                    </p>
                  </div>
                </div>
              )}
              {tab === "evidence" && (
                <>
                  <div className="evidence-heading">
                    <div>
                      <h2>The evidence locker</h2>
                      <p>{incident.summary}</p>
                    </div>
                    <span className="pill">
                      {incident.events.length} SOURCE RECORDS
                    </span>
                  </div>
                  <form className="search-form" onSubmit={search}>
                    <Search size={20} />
                    <input
                      aria-label="Search incident evidence"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                      placeholder="Search logs, changes, metrics…"
                    />
                    <button
                      className="primary"
                      disabled={searchBusy || !query.trim()}
                    >
                      {searchBusy ? "Searching…" : "Search evidence"}
                    </button>
                    {hits && (
                      <button
                        type="button"
                        className="icon-button"
                        aria-label="Clear search"
                        onClick={() => {
                          searchVersion.current++;
                          setSearchBusy(false);
                          setHits(null);
                          setQuery("");
                        }}
                      >
                        <X size={18} />
                      </button>
                    )}
                  </form>
                  <div className="search-meta">
                    {hits
                      ? `${hits.length} matches · local TF-IDF cosine similarity`
                      : "Original records · select a record to inspect citation details"}
                  </div>
                  <div className="evidence-grid">
                    {(hits
                      ? hits.map((h) => ({
                          ...incident.events.find((e) => e.id === h.event_id),
                          score: h.score,
                        }))
                      : incident.events
                    ).map((e) => (
                      <button
                        className="panel evidence-card"
                        key={e.id}
                        onClick={() => setSelected(e.id)}
                      >
                        <div className="evidence-card-top">
                          <span className="evidence-id">{e.id}</span>
                          <span className={`type-tag ${e.kind}`}>{e.kind}</span>
                          <span className="mono muted">{e.time}</span>
                        </div>
                        <h3>{e.title}</h3>
                        <p>{e.text}</p>
                        <div className="evidence-card-bottom">
                          <span>
                            <FileText size={14} /> Original incident record
                          </span>
                          <span>
                            {e.score != null
                              ? `score ${e.score}`
                              : "Inspect source"}{" "}
                            <ChevronRight size={13} />
                          </span>
                        </div>
                      </button>
                    ))}
                  </div>
                  {hits?.length === 0 && (
                    <div className="empty-state">
                      <Search />
                      <p>
                        No matching records. Try “database”, “key” or “pool”.
                      </p>
                    </div>
                  )}
                  <div className="notice">
                    <ShieldCheck size={18} /> Citation integrity checks source
                    IDs and exact excerpts. It does not prove semantic
                    causality; hypotheses and causal edges remain explicit model
                    assumptions.
                  </div>
                </>
              )}
              {tab === "evaluation" && (
                <>
                  <section className="panel eval-intro">
                    <div className="eval-icon">
                      <FlaskConical size={30} />
                    </div>
                    <div>
                      <div className="eyebrow">REPRODUCIBLE · NO LLM CALLS</div>
                      <h2>Claims are cheap. Measurements matter.</h2>
                      <p>
                        Run the same investigation engine against demos and
                        isolated held-out records. Ground-truth labels are used
                        only by the evaluator.
                      </p>
                    </div>
                    <button
                      className="primary"
                      onClick={evaluate}
                      disabled={evalBusy}
                    >
                      {evalBusy ? (
                        <LoaderCircle className="spin" size={16} />
                      ) : (
                        <Play size={15} />
                      )}{" "}
                      {evaluation ? "Run again" : "Run evaluation"}
                    </button>
                  </section>
                  {evaluation ? (
                    <>
                      <div className="stats-grid eval-stats">
                        <Stat
                          icon={Fingerprint}
                          label="ROOT-CAUSE ACCURACY"
                          value={pct(evaluation.root_cause_accuracy)}
                          sub={`Held-out root ${pct(evaluation.held_out_root_accuracy)} · coverage ${pct(evaluation.answer_coverage)}`}
                          accent="mint"
                        />
                        <Stat
                          icon={ShieldCheck}
                          label="CITATION VALIDITY"
                          value={pct(evaluation.citation_validity)}
                          sub="All cited IDs exist in incident records"
                          accent="mint"
                        />
                        <Stat
                          icon={ShieldQuestion}
                          label="UNSUPPORTED CLAIM RATE"
                          value={pct(evaluation.unsupported_claim_rate)}
                          sub="Claims failing semantic/source checks"
                          accent="purple"
                        />
                        <Stat
                          icon={BookOpen}
                          label="CLAIMS AUDITED"
                          value={evaluation.total_claims}
                          sub="Demo and isolated held-out cases"
                        />
                      </div>
                      <section className="panel table-wrap">
                        <PanelHead
                          icon={Beaker}
                          title="Evaluation results"
                          extra={
                            <span className="pill">COMPUTED THIS SESSION</span>
                          }
                        />
                        <table>
                          <thead>
                            <tr>
                              <th>Incident</th>
                              <th>Expected / predicted cause</th>
                              <th>Citations</th>
                              <th>Unsupported</th>
                              <th>Result</th>
                            </tr>
                          </thead>
                          <tbody>
                            {evaluation.rows.map((r) => (
                              <tr key={r.id}>
                                <td>
                                  <strong>{r.name}</strong>
                                  <small>
                                    {r.id} · {r.split}
                                  </small>
                                </td>
                                <td className="mono">
                                  {r.expected}
                                  <br />
                                  <span className="muted">
                                    {r.predicted || "withheld"}
                                  </span>
                                </td>
                                <td>
                                  {r.valid} / {r.claims}
                                </td>
                                <td>{r.unsupported}</td>
                                <td>
                                  <span
                                    className={`verdict ${r.correct ? "supported" : "rejected"}`}
                                  >
                                    {r.correct ? (
                                      <Check size={13} />
                                    ) : (
                                      <X size={13} />
                                    )}{" "}
                                    {r.correct ? "PASS" : "FAIL"}
                                  </span>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </section>
                      <div className="notice">
                        <Info size={18} />
                        <span>
                          {evaluation.scope}
                          <br />
                          Proof false acceptance:{" "}
                          {pct(evaluation.semantic_false_acceptance)} ·
                          Equivalence recall:{" "}
                          {pct(evaluation.semantic_equivalence_recall)} ·
                          Contradiction detection:{" "}
                          {pct(evaluation.contradiction_detection)} (
                          {evaluation.contradiction_cases} case) · Correct
                          abstention: {pct(evaluation.abstention_accuracy)} ·
                          Answer coverage: {pct(evaluation.answer_coverage)}
                        </span>
                      </div>
                    </>
                  ) : (
                    <div className="panel evaluation-empty">
                      <FlaskConical size={48} />
                      <h2>Ready for scrutiny.</h2>
                      <p>
                        Demo and held-out incidents. One shared pipeline.
                        <br />
                        Results appear only after the evaluator runs.
                      </p>
                    </div>
                  )}
                </>
              )}
              <section className="trace-bar">
                <button
                  className="trace-toggle"
                  onClick={() => setShowTrace(!showTrace)}
                  aria-expanded={showTrace}
                >
                  <span className="trace-icon">
                    {running ? (
                      <LoaderCircle className="spin" size={17} />
                    ) : (
                      <CheckCheck size={17} />
                    )}
                  </span>
                  <span>
                    {running
                      ? "Investigation in progress"
                      : result
                        ? "Investigation complete"
                        : "Engine ready"}
                    <small>
                      {result
                        ? `${result.trace.length} bounded steps · ${result.llm_calls}/2 LLM calls · ${result.duration_ms} ms`
                        : progress.at(-1)?.detail || "Waiting for a run"}
                    </small>
                  </span>
                  <ChevronDown
                    size={16}
                    className={showTrace ? "rotate" : ""}
                  />
                </button>
                <button
                  className="export-button"
                  disabled={!result}
                  onClick={exportReport}
                >
                  <Download size={15} /> Export report
                </button>
              </section>
              {showTrace && (
                <div className="trace-details">
                  {progress.map((p, i) => (
                    <div key={i}>
                      <Check size={14} />
                      <code>{p.tool}</code>
                      <span>{p.detail}</span>
                      <span className="mono muted">{p.elapsed_ms} ms</span>
                    </div>
                  ))}
                  {result && <p>{result.uncertainty}</p>}
                </div>
              )}
              <footer>
                <span>
                  <Fingerprint size={14} /> CausaAI{" "}
                  <span className="muted">/</span> Evidence-driven incident
                  investigation.
                </span>
                <span>Evidence. Skepticism. Counterfactuals.</span>
              </footer>
            </>
          )}
        </div>
      </main>
      {evidence && (
        <div className="drawer-overlay" onClick={() => setSelected(null)}>
          <aside
            className="evidence-drawer"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label="Evidence inspector"
            onKeyDown={(e) => {
              if (e.key === "Escape") setSelected(null);
              if (e.key === "Tab") {
                const elements = [
                  ...e.currentTarget.querySelectorAll(
                    'button, a, input, select, [tabindex="0"]',
                  ),
                ];
                const first = elements[0],
                  last = elements.at(-1);
                if (e.shiftKey && document.activeElement === first) {
                  e.preventDefault();
                  last?.focus();
                }
                if (!e.shiftKey && document.activeElement === last) {
                  e.preventDefault();
                  first?.focus();
                }
              }
            }}
          >
            <div className="drawer-header">
              <span>
                <Layers3 size={19} /> Evidence inspector
              </span>
              <button
                className="icon-button"
                autoFocus
                onClick={() => setSelected(null)}
                aria-label="Close evidence inspector"
              >
                <X size={20} />
              </button>
            </div>
            <span className="evidence-id">{evidence.id}</span>
            <h2>{evidence.title}</h2>
            <div className="drawer-meta">
              <span className={`type-tag ${evidence.kind}`}>
                {evidence.kind}
              </span>
              <span className="mono">
                {incident.date} · {evidence.time}
              </span>
            </div>
            <div className="eyebrow">ORIGINAL RECORD</div>
            <pre>{evidence.text}</pre>
            <div className="source-verified">
              <ShieldCheck size={18} /> Source record available for exact
              citation validation
            </div>
            <h3>Referenced by</h3>
            {result?.hypotheses
              .filter(
                (h) =>
                  h.claims.some((c) => c.citations.includes(evidence.id)) ||
                  h.contradictions.includes(evidence.id),
              )
              .map((h) => (
                <div className="reference" key={h.id}>
                  <strong>{h.title}</strong>
                  <span>
                    {h.contradictions.includes(evidence.id)
                      ? "Contradictory evidence"
                      : "Cited evidence"}
                  </span>
                </div>
              ))}
            <div className="model-note">
              <Info size={17} />
              <p>
                {incident.id === "custom"
                  ? "These are your supplied records; their authenticity is not verified."
                  : "These are synthetic demonstration records."}{" "}
                Simulation edges are assumptions, not causal proof.
              </p>
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}

function Stat({ icon: Icon, label, value, sub, accent = "" }) {
  return (
    <div className={`stat ${accent}`}>
      <div className="stat-top">
        <span>{label}</span>
        <Icon size={17} />
      </div>
      <strong>{value}</strong>
      <p>{sub}</p>
    </div>
  );
}
function PanelHead({ icon: Icon, title, extra }) {
  return (
    <div className="panel-head">
      <div>
        <Icon size={17} />
        <h2>{title}</h2>
      </div>
      {extra}
    </div>
  );
}
function Hypothesis({ h, index, onEvidence }) {
  const [open, setOpen] = useState(index === 0);
  return (
    <div className={`hypothesis ${h.verdict}`}>
      <button
        className="hypothesis-header"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
      >
        <span className="hypothesis-number">H{index + 1}</span>
        <strong>{h.title}</strong>
        <span className={`verdict ${h.verdict}`}>
          {h.verdict === "supported" ? (
            <Check size={12} />
          ) : h.verdict === "rejected" ? (
            <X size={12} />
          ) : (
            <ShieldQuestion size={12} />
          )}{" "}
          {h.decision_level || h.verdict}
        </span>
        <ChevronDown size={15} className={open ? "rotate" : ""} />
      </button>
      {open && (
        <div className="hypothesis-body">
          <small className="review-source">
            Proposed explanation · inference, not a verified observation
          </small>
          <p>{h.mechanism}</p>
          <div className="citation-row">
            {h.claims.map((c, i) => (
              <button
                key={i}
                className={`citation ${c.supported ? "" : "invalid"}`}
                onClick={() =>
                  typeof c.citations[0] === "string" &&
                  onEvidence(c.citations[0])
                }
                title={c.supported ? c.text : c.reason}
              >
                <FileText size={12} />
                {c.citations.join(", ") || "No citation"}
                {c.supported && <Check size={11} />}
              </button>
            ))}
            {h.claims.length === 0 && (
              <span className="muted small">No direct supporting excerpts</span>
            )}
          </div>
          <div className="skeptic-note">
            <ShieldQuestion size={14} />
            <span>Skeptical assessment: {h.challenge}</span>
          </div>
          {h.relationships?.map((r, i) => (
            <div className="contradictions" key={i}>
              <span>Inferred relationship:</span>
              <button onClick={() => onEvidence(r.cause)}>{r.cause}</button>
              <span>{r.kind === "causal" ? "causes (inferred)" : r.kind || "references"}</span>
              <button onClick={() => onEvidence(r.effect)}>{r.effect}</button>
              <span>
                {r.temporally_consistent == null ? "? evidence reference" : r.temporally_consistent
                  ? "· time-consistent"
                  : "· time conflict"}
              </span>
              <span>{r.reason}</span>
              {r.test?.control && <button title={r.test.control.quote} onClick={() => onEvidence(r.test.control.record)}>Control: {r.test.control.record}</button>}
            </div>
          ))}
          {h.alternatives?.map((a, i) => (
            <p className="review-source" key={i}>Alternative ({a.status}): {a.explanation} {a.reason}</p>
          ))}
          {h.assumptions?.length > 0 && (
            <p className="review-source">
              Assumptions: {h.assumptions.join(" ")}
            </p>
          )}
          {h.contradictions.length > 0 && (
            <div className="contradictions">
              Counter-evidence:{" "}
              {h.contradictions.map((id) => (
                <button key={id} onClick={() => onEvidence(id)}>
                  {id}
                </button>
              ))}
            </div>
          )}
          <small className="review-source">Review: {h.skeptic_source}</small>
        </div>
      )}
    </div>
  );
}

function CausalGraph({ incident, states, selected, onSelect }) {
  const [compact, setCompact] = useState(
    () => window.matchMedia("(max-width:700px)").matches,
  );
  useEffect(() => {
    const m = window.matchMedia("(max-width:700px)");
    const update = () => setCompact(m.matches);
    m.addEventListener("change", update);
    return () => m.removeEventListener("change", update);
  }, []);
  const nodes = incident.nodes;
  if (!nodes.length)
    return (
      <div className="empty-state">
        <GitBranch />
        <p>
          No explicit causal graph supplied.
          <br />
          Inspect retrieved hypotheses and their evidence below.
        </p>
      </div>
    );
  const levels = {};
  for (let k = 0; k < nodes.length; k++)
    for (const n of nodes)
      if (n.parents.every((p) => p in levels))
        levels[n.id] = n.parents.length
          ? Math.max(...n.parents.map((p) => levels[p])) + 1
          : 0;
  const max = Math.max(...Object.values(levels)),
    groups = {};
  nodes.forEach((n) => {
    (groups[levels[n.id]] ??= []).push(n);
  });
  const positions = {};
  nodes.forEach((n) => {
    const list = groups[levels[n.id]],
      i = list.indexOf(n);
    positions[n.id] = {
      x: compact
        ? list.length === 1
          ? 120
          : 20 + i * 190
        : 30 + levels[n.id] * (680 / (max || 1)),
      y: compact
        ? 25 + levels[n.id] * 110
        : list.length === 1
          ? 122
          : 55 + i * 135,
    };
  });
  const graphWidth = Math.max(compact ? 400 : 880, ...Object.values(positions).map(p => p.x + 170));
  const graphHeight = Math.max(compact ? max * 110 + 120 : 280, ...Object.values(positions).map(p => p.y + 100));
  return (
    <div className="graph-canvas">
      <svg
        viewBox={`0 0 ${graphWidth} ${graphHeight}`}
        style={{ minWidth: graphWidth > 880 ? graphWidth : compact ? 0 : undefined, minHeight: graphHeight > 400 ? graphHeight : undefined }}
        role="img"
        aria-label="Causal dependency graph; nodes open source evidence"
      >
        <defs>
          <pattern
            id="grid"
            width="22"
            height="22"
            patternUnits="userSpaceOnUse"
          >
            <circle cx="1" cy="1" r=".8" fill="#2c3542" />
          </pattern>
          <marker
            id="arrow"
            viewBox="0 0 10 10"
            refX="8"
            refY="5"
            markerWidth="5"
            markerHeight="5"
            orient="auto-start-reverse"
          >
            <path d="M 0 0 L 10 5 L 0 10 z" fill="#62716e" />
          </marker>
        </defs>
        <rect width="100%" height="100%" fill="url(#grid)" />
        {nodes.flatMap((n) =>
          n.parents.map((p) => {
            const a = positions[p],
              b = positions[n.id];
            return (
              <path
                key={p + n.id}
                d={
                  compact
                    ? `M${a.x + 70},${a.y + 64} C${a.x + 70},${a.y + 90} ${b.x + 70},${b.y - 25} ${b.x + 70},${b.y}`
                    : b.x - a.x > 250 && a.y === b.y
                      ? `M${a.x + 70},${a.y} C${a.x + 70},${a.y - 85} ${b.x + 70},${b.y - 85} ${b.x + 70},${b.y}`
                      : `M${a.x + 140},${a.y + 31} C${a.x + 170},${a.y + 31} ${b.x - 30},${b.y + 31} ${b.x},${b.y + 31}`
                }
                fill="none"
                stroke={
                  states && (!states[p] || !states[n.id])
                    ? "#343c45"
                    : "#5f8b7e"
                }
                strokeWidth="1.7"
                strokeDasharray={
                  states && (!states[p] || !states[n.id]) ? "4 5" : undefined
                }
                markerEnd="url(#arrow)"
              />
            );
          }),
        )}
        {nodes.map((n) => {
          const { x, y } = positions[n.id],
            inactive = states && !states[n.id],
            tone =
              n.id === "failure"
                ? "impact"
                : n.parents.length
                  ? "propagation"
                  : "trigger";
          return (
            <g
              key={n.id}
              className={`graph-node ${tone} ${inactive ? "inactive" : ""} ${selected === n.event ? "selected" : ""}`}
              transform={`translate(${x} ${y})`}
              role="button"
              tabIndex="0"
              aria-label={`${n.label}, evidence ${n.event}${inactive ? ", inactive" : ""}`}
              onClick={() => onSelect(n.event)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelect(n.event);
                }
              }}
            >
              <rect width="140" height="64" rx="8" />
              <circle cx="13" cy="17" r="3" />
              <text x="24" y="21" className="node-id">
                {n.event} ·{" "}
                {inactive
                  ? "INACTIVE"
                  : n.parents.length
                    ? n.rule.toUpperCase()
                    : "TRIGGER"}
              </text>
              <text x="12" y="44" className="node-label">
                {n.label}
              </text>
            </g>
          );
        })}
        <text
          x="30"
          y="252"
          className="graph-caption"
          style={compact ? { display: "none" } : undefined}
        >
          OBSERVED CONDITIONS
        </text>
        <text
          x="725"
          y="252"
          className="graph-caption"
          style={compact ? { display: "none" } : undefined}
        >
          SYSTEM IMPACT
        </text>
      </svg>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
