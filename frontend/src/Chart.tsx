import { useState } from "react";
import { ResponsiveContainer, BarChart, Bar, LineChart, Line, AreaChart, Area, PieChart, Pie, Cell,
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from "recharts";
import type { Row, TableData } from "./types";
import { fmt, pretty } from "./utils";

const COLORS = ["#3b63e6", "#0f9d8a", "#e08a1e", "#c2499b", "#7a5bd0", "#d9534f", "#2b9fc4", "#8a8f98"];
const TIME = /date|month|day|week|year|quarter|time/i;
const byX = (x: string) => (a: Row, b: Row) => String(a[x]).localeCompare(String(b[x]), undefined, { numeric: true });

export default function Chart({ rows, cols, numeric }: TableData) {
  const nums = numeric.filter((c) => !TIME.test(c));
  const measures = nums.length ? nums : numeric;
  const timeCol = cols.find((c) => TIME.test(c));
  const cats = cols.filter((c) => !numeric.includes(c));
  const firstX = timeCol || cats[0] || measures[0];

  const [type, setType] = useState(timeCol ? "Line" : cats.length ? (rows.length <= 8 ? "Pie" : "Bar") : "Histogram");
  const [x, setX] = useState(firstX);
  const [y, setY] = useState(measures.find((m) => m !== firstX) || measures[0]);
  const [split, setSplit] = useState("");

  if (!rows.length) return <p className="empty">No rows came back. Try a wider date range or fewer filters.</p>;
  if (!measures.length) return <p className="empty">There's no numeric column to chart. See the Data tab.</p>;
  if (rows.length === 1) return (
    <div className="stats">{measures.slice(0, 4).map((m) =>
      <div key={m}><span className="muted">{pretty(m)}</span><strong>{fmt(rows[0][m])}</strong></div>)}</div>
  );

  const ordered = TIME.test(x) || numeric.includes(x);
  const canSplit = !["Pie", "Histogram"].includes(type);
  const group = canSplit && split !== x ? split : "";
  let data: Row[] = [...rows], series = [y], xKey = x, note = "";

  if (group) {
    series = [...new Set(rows.map((r) => String(r[group])))];
    const map = new Map<Row[string], Row>();
    rows.forEach((r) => {
      const row: Row = map.get(r[x]) ?? { [x]: r[x] };
      const key = String(r[group]);
      row[key] = Number(row[key] ?? 0) + Number(r[y]);
      map.set(r[x], row);
    });
    data = [...map.values()];
  }
  if (ordered) data.sort(byX(x));
  else if (type === "Bar" && !group) {
    data.sort((a, b) => Number(b[y]) - Number(a[y]));
    if (data.length > 30) { note = `Showing the top 30 of ${data.length}. The Data tab has all rows.`; data = data.slice(0, 30); }
  }
  if (type === "Pie") {
    const sums: Record<string, number> = {};
    rows.forEach((r) => (sums[String(r[x])] = (sums[String(r[x])] || 0) + Number(r[y])));
    data = Object.entries(sums).map(([k, v]) => ({ [x]: k, [y]: v })).sort((a, b) => Number(b[y]) - Number(a[y]));
    if (data.length > 8) {
      note = "Smaller categories are grouped into “Other”.";
      data = [...data.slice(0, 7), { [x]: "Other", [y]: data.slice(7).reduce((s, r) => s + Number(r[y]), 0) }];
    }
  }
  if (type === "Histogram") {
    const vals = rows.map((r) => Number(r[y])), min = Math.min(...vals), step = (Math.max(...vals) - min) / 12 || 1;
    const bins = Array.from({ length: 12 }, (_, i) => ({ range: fmt(min + i * step), Count: 0 }));
    vals.forEach((v) => bins[Math.min(11, Math.floor((v - min) / step))].Count++);
    data = bins;
    xKey = "range"; series = ["Count"];
  }

  const select = (label: string, value: string, set: (v: string) => void, options: string[], disabled?: boolean) => (

    <label>{label}
      <select value={value} disabled={disabled} onChange={(e) => set(e.target.value)}>
        {options.map((o) => <option key={o} value={o}>{o ? pretty(o) : "None"}</option>)}
      </select>
    </label>
  );
  const axes = [
    <CartesianGrid key="g" strokeOpacity={0.15} vertical={false} />,
    <XAxis key="x" dataKey={xKey} tick={{ fontSize: 12 }} minTickGap={8} />,
    <YAxis key="y" tick={{ fontSize: 12 }} width={70} tickFormatter={(v: number) => Intl.NumberFormat("en", { notation: "compact" }).format(v)} />,
    <Tooltip key="t" formatter={fmt} />,
    series.length > 1 && <Legend key="l" />,
  ];
  const color = (i: number) => COLORS[i % COLORS.length];

  let chart;
  if (type === "Pie") chart = (
    <PieChart>
      <Pie data={data} dataKey={y} nameKey={x} innerRadius="50%" outerRadius="80%">
        {data.map((_, i) => <Cell key={i} fill={color(i)} />)}
      </Pie>
      <Tooltip formatter={fmt} /><Legend />
    </PieChart>);
  else if (type === "Line") chart = <LineChart data={data}>{axes}{series.map((s, i) => <Line key={s} dataKey={s} stroke={color(i)} strokeWidth={2.5} />)}</LineChart>;
  else if (type === "Area") chart = <AreaChart data={data}>{axes}{series.map((s, i) => <Area key={s} dataKey={s} stroke={color(i)} fill={color(i)} fillOpacity={0.2} />)}</AreaChart>;
  else if (type === "Scatter") chart = <ScatterChart>{axes}{series.map((s, i) => <Scatter key={s} name={s} data={data} dataKey={s} fill={color(i)} />)}</ScatterChart>;
  else chart = <BarChart data={data}>{axes}{series.map((s, i) => <Bar key={s} dataKey={s} fill={color(i)} radius={[3, 3, 0, 0]} />)}</BarChart>;

  return (
    <>
      <div className="controls">
        {select("Chart type", type, setType, ["Bar", "Line", "Area", "Pie", "Scatter", "Histogram"])}
        {select("Category", x, setX, cols, type === "Histogram")}
        {select("Value", y, setY, measures)}
        {select("Split by", split, setSplit, ["", ...cats.filter((c) => c !== x)], !canSplit)}
      </div>
      {type === "Pie" && data.some((r) => Number(r[y]) < 0)
        ? <p className="empty">A pie can't show negative values. Switch to Bar.</p>
        : <ResponsiveContainer width="100%" height={400}>{chart}</ResponsiveContainer>}
      {note && <p className="muted">{note}</p>}
    </>
  );
}