import { useCallback, useEffect, useState } from "react";
import "./App.css";

// Base URL of the FastAPI backend (change only if the backend runs elsewhere)
const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// Calls the backend and never throws. status 0 means the server could not be reached.
async function api(path, options = {}) {
  try {
    const res = await fetch(API + path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    let data = null;
    try {
      data = await res.json();
    } catch {
      // response had no JSON body
    }
    return { ok: res.ok, status: res.status, data };
  } catch {
    return { ok: false, status: 0, data: null };
  }
}

// Project symbol drawn as an inline SVG (swap for your own logo file if you prefer).
function Bolt({ size = 30 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      <defs>
        <linearGradient id="boltGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#a63bff" />
          <stop offset="1" stopColor="#2b90ff" />
        </linearGradient>
      </defs>
      <path d="M13.6 1.8 4.4 13.6h6l-1.2 8.6 9.4-12.2h-6z" fill="url(#boltGrad)" />
    </svg>
  );
}

// Shortens a long hash for display, e.g. 7350f8b1...c992db
const short = (h) => (h ? `${h.slice(0, 8)}...${h.slice(-6)}` : "-");

// A small coloured label that shows the result of one integrity check.
function Badge({ label, state }) {
  const text = {
    ok: "Verified",
    bad: "Tampered",
    none: "Not checked",
    na: "Not available",
    unanchored: "Not anchored",
  }[state];
  return (
    <span className={`badge ${state}`}>
      {label}: {text}
    </span>
  );
}

export default function App() {
  // Form fields
  const [name, setName] = useState("");
  const [symptoms, setSymptoms] = useState("");
  // Data from the backend
  const [patients, setPatients] = useState([]);
  const [checks, setChecks] = useState({}); // { [id]: { ledger, chain } }
  const [ai, setAi] = useState(null); // last AI suggestion
  // Status indicators
  const [online, setOnline] = useState(null);
  const [chainInfo, setChainInfo] = useState({ state: "na" }); // na | offline | on
  const [ledgerInfo, setLedgerInfo] = useState(null);
  // UI state
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const [demo, setDemo] = useState(false);

  // Reads patients and the status of the backend, ledger and blockchain.
  const refresh = useCallback(async () => {
    const health = await api("/health");
    setOnline(health.ok);
    const list = await api("/patients");
    if (list.ok && Array.isArray(list.data)) setPatients(list.data);

    const cs = await api("/chain/status");
    if (cs.status === 404 || cs.status === 0) setChainInfo({ state: "na" });
    else if (cs.ok && cs.data?.connected) setChainInfo({ state: "on", data: cs.data });
    else setChainInfo({ state: "offline", error: cs.data?.detail || "Check the Hardhat node and deployed contract address." });

    const lv = await api("/ledger/validate");
    setLedgerInfo(lv.ok ? lv.data : null);
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // Checks one record against the ledger and (if available) the blockchain.
  const verifyRecord = useCallback(async (id) => {
    const [l, c] = await Promise.all([api(`/verify/${id}`), api(`/chain/verify/${id}`)]);
    const ledger = l.ok ? (l.data?.integrity === "OK" ? "ok" : "bad") : "na";
    let chain = "na";
    if (c.ok) {
      chain =
        c.data?.integrity === "OK" ? "ok" : c.data?.integrity === "TAMPERED" ? "bad" : "unanchored";
    }
    setChecks((prev) => ({ ...prev, [id]: { ledger, chain } }));
  }, []);

  // Saves a new record, asks the AI module for a suggestion, then verifies the record.
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    setAi(null);
    const res = await api("/patients", {
      method: "POST",
      body: JSON.stringify({ name, symptoms }),
    });
    if (!res.ok) {
      setMsg({
        type: "error",
        text: res.status === 0 ? "Cannot reach the backend. Is the server running?" : "Could not save the record.",
      });
      setBusy(false);
      return;
    }
    setMsg({
      type: "ok",
      text: res.data.on_chain_tx
        ? `Record #${res.data.id} saved and anchored on the blockchain.`
        : `Record #${res.data.id} saved to the backend, but not anchored on the blockchain. ${res.data.on_chain_error || "Check the Hardhat node and deployed contract address."}`,
    });
    const pred = await api("/predict", { method: "POST", body: JSON.stringify({ symptoms }) });
    setAi(pred.ok ? pred.data : { unavailable: true });
    setName("");
    setSymptoms("");
    await refresh();
    await verifyRecord(res.data.id);
    setBusy(false);
  };

  // Verifies every record in the table.
  const verifyAll = async () => {
    setBusy(true);
    for (const p of patients) await verifyRecord(p.id);
    await refresh();
    setBusy(false);
  };

  // DEMO ONLY: modifies a record behind the system's back to show that tampering is detected.
  const tamper = async (id) => {
    setBusy(true);
    await api(`/demo/tamper/${id}?cover_tracks=true`, { method: "POST" });
    await refresh();
    await verifyRecord(id);
    setBusy(false);
  };

  return (
    <div className="app">
      <header className="top">
        <div className="brand">
          <Bolt />
          <div>
            <h1>Healthcare CDSS</h1>
            <p>AI decision support with blockchain-anchored integrity</p>
          </div>
        </div>
        <label className="demo-toggle">
          <input type="checkbox" checked={demo} onChange={(e) => setDemo(e.target.checked)} />
          Demo tools
        </label>
      </header>

      <div className="chips">
        <span className={`chip ${online === null ? "" : online ? "ok" : "bad"}`}>
          Backend: {online === null ? "checking" : online ? "online" : "offline"}
        </span>
        <span className={`chip ${ledgerInfo ? (ledgerInfo.valid ? "ok" : "bad") : ""}`}>
          Ledger:{" "}
          {ledgerInfo ? (ledgerInfo.valid ? `valid (${ledgerInfo.total_blocks} blocks)` : "BROKEN") : "not available"}
        </span>
        <span className={`chip ${chainInfo.state === "on" ? "ok" : ""}`} title={chainInfo.error || undefined}>
          Blockchain:{" "}
          {chainInfo.state === "on"
            ? `connected (block ${chainInfo.data.block_number})`
            : chainInfo.state === "offline"
            ? "node offline"
            : "not available"}
        </span>
      </div>

      <main className="grid">
        <section className="card">
          <h2>New patient record</h2>
          <form onSubmit={submit}>
            <label>Patient name</label>
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Test Patient" required />
            <label>Symptoms</label>
            <textarea
              value={symptoms}
              onChange={(e) => setSymptoms(e.target.value)}
              placeholder="Describe the symptoms in a sentence or two"
              rows={4}
              required
            />
            <button className="primary" type="submit" disabled={busy}>
              {busy ? "Working..." : "Save and analyse"}
            </button>
          </form>
          {msg && <p className={`msg ${msg.type}`}>{msg.text}</p>}
        </section>

        <section className="card">
          <h2>AI suggestion</h2>
          {!ai && <p className="muted">Submit a record to see a preliminary suggestion.</p>}
          {ai?.unavailable && <p className="muted">The AI module is not connected to the backend yet.</p>}
          {ai?.top_predictions && (
            <>
              {ai.top_predictions.map((p) => (
                <div className="pred" key={p.condition}>
                  <div className="pred-row">
                    <span>{p.condition}</span>
                    <span>{Math.round(p.confidence * 100)}%</span>
                  </div>
                  <div className="bar">
                    <div style={{ width: `${Math.round(p.confidence * 100)}%` }} />
                  </div>
                </div>
              ))}
              {ai.key_symptom_terms?.length > 0 && (
                <p className="terms">Influential terms: {ai.key_symptom_terms.join(", ")}</p>
              )}
              <p className="disclaimer">{ai.disclaimer}</p>
            </>
          )}
        </section>
      </main>

      <section className="card">
        <div className="card-head">
          <h2>Records and integrity</h2>
          <button onClick={verifyAll} disabled={busy || patients.length === 0}>
            Verify all
          </button>
        </div>
        {patients.length === 0 ? (
          <p className="muted">No records yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Symptoms</th>
                  <th>Record hash</th>
                  <th>Integrity</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {patients.map((p) => {
                  const c = checks[p.id] || { ledger: "none", chain: "none" };
                  return (
                    <tr key={p.id}>
                      <td>{p.id}</td>
                      <td>{p.name}</td>
                      <td className="sym">{p.symptoms}</td>
                      <td className="mono" title={p.record_hash}>
                        {short(p.record_hash)}
                      </td>
                      <td>
                        <Badge label="Ledger" state={c.ledger} />
                        {chainInfo.state !== "na" && <Badge label="Chain" state={c.chain} />}
                      </td>
                      <td className="actions">
                        <button onClick={() => verifyRecord(p.id)} disabled={busy}>
                          Verify
                        </button>
                        {demo && (
                          <button className="danger" onClick={() => tamper(p.id)} disabled={busy}>
                            Simulate tampering
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <footer>
        Decision-support prototype. AI output is a preliminary suggestion, not a diagnosis, and must be reviewed by a
        qualified clinician. Public or synthetic data only.
      </footer>
    </div>
  );
}
