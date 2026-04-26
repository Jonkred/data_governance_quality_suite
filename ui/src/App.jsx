import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiGet, apiPost } from "./api/client";

const STORAGE_KEY = "dgqs_basic_auth";

export function App() {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("change-me");
  const [token, setToken] = useState(localStorage.getItem(STORAGE_KEY) ?? "");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState({
    qualityRuns: [],
    piiFindings: [],
    compliance: { overall_score: 0, controls_total: 0, controls_passing: 0, controls: [] },
    dsarRequests: [],
    catalogAssets: [],
    benchmark: null,
  });

  const maskedPii = useMemo(() => data.piiFindings.slice(0, 8), [data.piiFindings]);
  const qualityTrend = useMemo(
    () =>
      data.qualityRuns
        .slice(0, 8)
        .map((item) => ({
          run: item.tool,
          score: Math.round((item.score ?? 0) * 100),
        }))
        .reverse(),
    [data.qualityRuns],
  );

  async function loadDashboard(auth = token) {
    if (!auth) return;
    setLoading(true);
    setError("");
    try {
      const [qualityRuns, piiFindings, overview, dsarRequests, catalogAssets] = await Promise.all([
        apiGet("/quality/runs", auth),
        apiGet("/pii/findings", auth),
        apiGet("/compliance/overview", auth),
        apiGet("/gdpr/dsar", auth),
        apiGet("/catalog/assets", auth),
      ]);
      setData({
        qualityRuns,
        piiFindings,
        compliance: overview.posture,
        benchmark: overview.benchmark,
        dsarRequests,
        catalogAssets,
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  function handleLogin(event) {
    event.preventDefault();
    const auth = btoa(`${username}:${password}`);
    localStorage.setItem(STORAGE_KEY, auth);
    setToken(auth);
    loadDashboard(auth);
  }

  async function createDsar(type) {
    try {
      await apiPost("/gdpr/dsar", token, {
        subject_id: "CG-12520",
        request_type: type,
        dataset_scope: "orders,customers",
      });
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!token) {
    return (
      <main className="auth-layout">
        <section className="auth-card">
          <h1>Data Governance & Quality Suite</h1>
          <p>Authenticate to access governance evidence, quality posture and GDPR workflows.</p>
          <form onSubmit={handleLogin}>
            <label>
              Username
              <input value={username} onChange={(e) => setUsername(e.target.value)} />
            </label>
            <label>
              Password
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
            </label>
            <button type="submit">Sign In</button>
          </form>
        </section>
      </main>
    );
  }

  return (
    <main className="dashboard">
      <header className="hero">
        <div>
          <span className="eyebrow">Enterprise Compliance Platform</span>
          <h1>Data Governance & Quality Suite</h1>
          <p>
            End-to-end data governance with quality gates, PII discovery, GDPR workflows, benchmark evidence, and
            self-service catalog exposure.
          </p>
        </div>
        <div className="actions">
          <button onClick={() => createDsar("export")}>Create DSAR Export</button>
          <button onClick={() => createDsar("delete")} className="secondary">
            Create DSAR Delete
          </button>
          <button
            className="secondary"
            onClick={() => {
              localStorage.removeItem(STORAGE_KEY);
              setToken("");
            }}
          >
            Sign Out
          </button>
        </div>
      </header>

      {error && <div className="error">{error}</div>}
      {loading && <div className="loading">Loading governance telemetry...</div>}

      <section className="kpi-grid">
        <article>
          <h3>Compliance Score</h3>
          <strong>{Math.round((data.compliance.overall_score ?? 0) * 100)}%</strong>
          <p>
            {data.compliance.controls_passing}/{data.compliance.controls_total} controls compliant
          </p>
        </article>
        <article>
          <h3>PII Findings</h3>
          <strong>{data.piiFindings.length}</strong>
          <p>Detected entities across governed datasets</p>
        </article>
        <article>
          <h3>Open DSAR</h3>
          <strong>{data.dsarRequests.filter((item) => item.status !== "deleted").length}</strong>
          <p>Queue monitored with 30-day SLA</p>
        </article>
        <article>
          <h3>Incident Response Gain</h3>
          <strong>{data.benchmark ? `${data.benchmark.improvement_percent}%` : "--"}</strong>
          <p>Benchmark baseline vs governed workflow</p>
        </article>
      </section>

      <section className="panel-grid">
        <article className="panel">
          <h2>Quality Trend</h2>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={qualityTrend}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="run" />
              <YAxis domain={[0, 100]} />
              <Tooltip />
              <Line type="monotone" dataKey="score" stroke="#26c485" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </article>

        <article className="panel">
          <h2>PII by Entity Type</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart
              data={Object.entries(
                maskedPii.reduce((acc, item) => {
                  acc[item.entity_type] = (acc[item.entity_type] ?? 0) + 1;
                  return acc;
                }, {}),
              ).map(([entity_type, total]) => ({ entity_type, total }))}
            >
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="entity_type" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="total" fill="#2a7de1" />
            </BarChart>
          </ResponsiveContainer>
        </article>

        <article className="panel">
          <h2>DSAR Queue</h2>
          <ul className="table-list">
            {data.dsarRequests.slice(0, 6).map((item) => (
              <li key={item.id}>
                <span>{item.subject_id}</span>
                <span>{item.request_type}</span>
                <span className={`status ${item.status}`}>{item.status}</span>
              </li>
            ))}
            {data.dsarRequests.length === 0 && <li>No DSAR requests yet.</li>}
          </ul>
        </article>

        <article className="panel">
          <h2>Trusted Catalog Assets</h2>
          <ul className="table-list">
            {data.catalogAssets.slice(0, 6).map((item) => (
              <li key={item.id}>
                <span>{item.asset_name}</span>
                <span>{item.owner}</span>
                <span className={`status ${item.trust_status}`}>{item.trust_status}</span>
              </li>
            ))}
          </ul>
        </article>
      </section>
    </main>
  );
}
