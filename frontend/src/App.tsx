import { useEffect, useState } from "react";
import Chart from "./Chart";
import type { ApiResponse, Result, Row, TableData } from "./types";
import { fmt, pretty } from "./utils";

const API_BASE_URL = import.meta.env.VITE_API_URL ?? "";
const loadHistory = (): string[] => {
  try { return JSON.parse(localStorage.getItem("history") ?? "[]") as string[]; } catch { return []; }
};

// Numbers that arrive as strings (e.g. Decimals) become numbers. IDs stay as they are.
function prepare(rows: Row[] = []): TableData {
  const cols = Object.keys(rows[0] || {});
  const numeric = cols.filter((c) => !/(^|_)id$/i.test(c) &&
    rows.every((r) => r[c] !== null && r[c] !== "" && Number.isFinite(Number(r[c]))));
  return { cols, numeric, rows: rows.map((r) => {
    const out: Row = { ...r };
    numeric.forEach((c) => (out[c] = Number(r[c])));
    return out;
  }) };
}

async function ask(question: string, path: string): Promise<ApiResponse> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }), signal: AbortSignal.timeout(60000) });
  } catch (e) {
    throw new Error(e instanceof Error && e.name === "TimeoutError"
      ? "This took longer than 60 seconds. Try a narrower question."
      : "Can't reach the server. Check that it is running and try again.", { cause: e });
  }
  const body = (await res.json().catch(() => null)) as (ApiResponse & { detail?: unknown }) | null;
  if (!res.ok) throw new Error(typeof body?.detail === "string" ? body.detail
    : `The server returned an error (${res.status}). Check that the backend is running.`);
  if (!body) throw new Error("The server sent a response that couldn't be read.");
  return body;
}

export default function App() {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState(loadHistory);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    try { localStorage.setItem("history", JSON.stringify(history)); } catch { /* storage off */ }
  }, [history]);
  const [samples, setSamples] = useState<string[]>([]);

  useEffect(() => {
    fetch(`${API_BASE_URL}/samples`)
      .then((res) => (res.ok ? res.json() : []))
      .then((list: string[]) => setSamples(list))
      .catch(() => setSamples([]));
  }, []);
  async function run(text: string) {
    const q = text.trim();
    if (busy) return;
    if (!q) return setError("Type a question first, or pick a sample.");
    setQuestion(q); setError(""); setBusy(true);
    try {
      const path = samples.includes(q) ? "/query/predefined" : "/query";
      const data = await ask(q, path);
      setResult({ ...data, question: q, id: Date.now() });
      setHistory((h) => [q, ...h.filter((x) => x !== q)].slice(0, 10));
    } catch (e) {
      setResult(null); setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally { setBusy(false); }
  }

  return (
    <div className="shell">
      <aside>
        <h2>Recent questions</h2>
        {history.length === 0 && <p className="muted">Questions you run appear here.</p>}
        {history.map((h) => <button key={h} className="hist" title={h} disabled={busy} onClick={() => run(h)}>{h}</button>)}
        {history.length > 0 && <button className="link" onClick={() => setHistory([])}>Clear history</button>}
      </aside>

      <main>
        <h1>NL→SQL Analytics Copilot</h1>
        <p className="muted">Ask in plain English. Get the SQL, the table and the chart.</p>

        <form className="ask" onSubmit={(e) => { e.preventDefault(); run(question); }}>
          <input aria-label="Ask a question" value={question} onChange={(e) => setQuestion(e.target.value)}
            placeholder="Show me total spend per month in 2026" />
          <button className="primary" disabled={busy}>{busy ? "Analyzing…" : "Analyze"}</button>
        </form>

        <div className="chips">
          {samples.map((s) => <button key={s} disabled={busy} onClick={() => run(s)}>{s}</button>)}
        </div>

        {busy && <div className="loading" role="status">Writing SQL and fetching data…</div>}
        {error && <div className="error" role="alert">{error}</div>}
        {result && !busy && <Results key={result.id} data={result} rerun={() => run(result.question)} />}
        {!result && !busy && !error && <p className="empty">Pick a sample or type a question to see results.</p>}
      </main>
    </div>
  );
}

function Results({ data, rerun }: { data: Result; rerun: () => void }) {
  const table = prepare(data.results);
  const [tab, setTab] = useState("Chart");
  const secs = Number(data.processing_time);

  return (
    <section>
      <div className="head">
        <h2>{data.question}</h2>
        <button onClick={rerun}>Run again</button>
      </div>
      <p className="muted">
        {fmt(data.row_count ?? table.rows.length)} rows, {table.cols.length} columns
        {Number.isFinite(secs) && `, ${secs.toFixed(2)} seconds`}
      </p>
      <div className="tabs" role="tablist">
        {["Chart", "Data", "SQL"].map((t) =>
          <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}>{t}</button>)}
      </div>
      {tab === "Chart" && <Chart {...table} />}
      {tab === "Data" && <Table {...table} />}
      {tab === "SQL" && <Sql sql={data.sql || ""} />}
    </section>
  );
}

function Table({ rows, cols, numeric }: TableData) {
  const [filter, setFilter] = useState("");
  const [sort, setSort] = useState<{ col: string; dir: number }>({ col: "", dir: 1 });
  const needle = filter.trim().toLowerCase();
  let shown = rows.filter((r) => !needle || cols.some((c) => String(r[c]).toLowerCase().includes(needle)));
  if (sort.col) shown = [...shown].sort((a, b) =>
    sort.dir * String(a[sort.col]).localeCompare(String(b[sort.col]), undefined, { numeric: true }));

  function download() {
    const cell = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const csv = [cols, ...shown.map((r) => cols.map((c) => r[c]))].map((l) => l.map(cell).join(",")).join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    Object.assign(document.createElement("a"), { href: url, download: "query_results.csv" }).click();
    URL.revokeObjectURL(url);
  }

  if (!rows.length) return <p className="empty">No rows to show.</p>;
  return (
    <>
      <div className="head">
        <input aria-label="Filter rows" placeholder="Filter any column" value={filter} onChange={(e) => setFilter(e.target.value)} />
        <button onClick={download}>Download CSV</button>
      </div>
      <p className="muted">Showing {fmt(shown.length)} of {fmt(rows.length)} rows{shown.length > 500 && " (first 500 on screen)"}</p>
      <div className="scroll">
        <table>
          <thead><tr>{cols.map((c) =>
            <th key={c}><button onClick={() => setSort({ col: c, dir: sort.col === c ? -sort.dir : 1 })}>
              {pretty(c)}{sort.col === c && (sort.dir > 0 ? " ↑" : " ↓")}</button></th>)}</tr></thead>
          <tbody>{shown.slice(0, 500).map((r, i) =>
            <tr key={i}>{cols.map((c) =>
              <td key={c} className={numeric.includes(c) ? "num" : ""}>{numeric.includes(c) ? fmt(r[c]) : String(r[c] ?? "")}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </>
  );
}

function Sql({ sql }: { sql: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <>
      <button onClick={() => navigator.clipboard.writeText(sql).then(() => setCopied(true))}>{copied ? "Copied" : "Copy SQL"}</button>
      <pre>{sql}</pre>
      <p className="muted">A model wrote this query. Check it before relying on the numbers.</p>
    </>
  );
}