import React, { useEffect, useMemo, useState } from "react";
import "../styles/Analytics.css";

const FILES = [
  { id: "appointments", label: "Appointments", file: "appointments.csv" },
  { id: "medicines", label: "Medicines", file: "medicine_dataset.csv" },
  { id: "thermal", label: "Urban Climate", file: "india_urban_thermal.csv" },
  { id: "nipah", label: "Nipah Monitoring", file: "nipah_bangladesh_2026.csv" },
  { id: "symptoms", label: "Symptoms", file: "medical-symtoms.csv" },
];

function parseCSV(text) {
  const rows = [];
  let row = [], field = "", quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const char = text[i];
    if (char === '"') {
      if (quoted && text[i + 1] === '"') { field += '"'; i += 1; }
      else quoted = !quoted;
    } else if (char === "," && !quoted) {
      row.push(field); field = "";
    } else if ((char === "\n" || char === "\r") && !quoted) {
      if (char === "\r" && text[i + 1] === "\n") i += 1;
      row.push(field);
      if (row.some((cell) => cell.trim() !== "")) rows.push(row);
      row = []; field = "";
    } else field += char;
  }
  if (field.length || row.length) {
    row.push(field);
    if (row.some((cell) => cell.trim() !== "")) rows.push(row);
  }
  if (!rows.length) return [];
  const headers = rows.shift().map((h) => h.trim().replace(/^\uFEFF/, ""));
  return rows.map((values) => Object.fromEntries(headers.map((header, i) => [header, (values[i] ?? "").trim()])));
}

const countBy = (rows, field, formatter = (value) => value || "Unknown") => {
  const counts = new Map();
  rows.forEach((row) => {
    const key = formatter(row[field]);
    counts.set(key, (counts.get(key) || 0) + 1);
  });
  return [...counts.entries()].map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value);
};
const averageBy = (rows, groupField, valueField) => {
  const groups = new Map();
  rows.forEach((row) => {
    const group = row[groupField] || "Unknown";
    const value = Number(row[valueField]);
    if (!Number.isFinite(value)) return;
    const current = groups.get(group) || { sum: 0, count: 0 };
    current.sum += value; current.count += 1; groups.set(group, current);
  });
  return [...groups.entries()].map(([label, item]) => ({ label, value: item.sum / item.count }))
    .sort((a, b) => b.value - a.value);
};
const compact = (number) => new Intl.NumberFormat("en", { notation: number >= 10000 ? "compact" : "standard", maximumFractionDigits: 1 }).format(number);
const titleCase = (value) => String(value || "Unknown").replaceAll("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());

function MetricCard({ label, value, detail, icon }) {
  return <div className="analytics-metric">
    <div className="analytics-metric-top"><span>{label}</span><span className="analytics-metric-icon">{icon}</span></div>
    <strong>{value}</strong>
    <small>{detail}</small>
  </div>;
}

function BarChart({ title, data, valueLabel = "Records", formatter = compact, horizontal = false }) {
  const items = data.slice(0, 8);
  const max = Math.max(1, ...items.map((item) => item.value));
  return <section className="analytics-panel">
    <div className="analytics-panel-heading"><div><h3>{title}</h3><p>Top {items.length} categories · {valueLabel.toLowerCase()}</p></div></div>
    {items.length ? <div className={horizontal ? "analytics-bars horizontal" : "analytics-bars"}>
      {items.map((item) => <div className="analytics-bar-item" key={item.label}>
        <div className="analytics-bar-label" title={item.label}>{item.label}</div>
        <div className="analytics-bar-track"><div className="analytics-bar-fill" style={{ width: `${Math.max(2, (item.value / max) * 100)}%` }} /></div>
        <div className="analytics-bar-value">{formatter(item.value)}</div>
      </div>)}
    </div> : <p className="analytics-empty">No data available for this chart.</p>}
  </section>;
}

function TrendChart({ title, data, valueLabel = "Records" }) {
  const items = data.slice(-12);
  const max = Math.max(1, ...items.map((item) => item.value));
  const width = 600, height = 210, padX = 30, padY = 24;
  const points = items.map((item, i) => ({
    ...item,
    x: items.length < 2 ? width / 2 : padX + i * ((width - padX * 2) / (items.length - 1)),
    y: height - padY - (item.value / max) * (height - padY * 2),
  }));
  const line = points.map((p) => `${p.x},${p.y}`).join(" ");
  return <section className="analytics-panel analytics-trend-panel">
    <div className="analytics-panel-heading"><div><h3>{title}</h3><p>{valueLabel} over time</p></div></div>
    {items.length ? <>
      <div className="analytics-svg-wrap">
        <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={title}>
          {[0, 1, 2, 3].map((n) => <line key={n} x1={padX} x2={width - padX} y1={padY + n * ((height - padY * 2) / 3)} y2={padY + n * ((height - padY * 2) / 3)} className="analytics-grid-line" />)}
          {points.length > 1 && <polyline points={line} className="analytics-line" />}
          {points.map((p) => <g key={p.label}><circle cx={p.x} cy={p.y} r="4" className="analytics-point" /><title>{p.label}: {compact(p.value)}</title></g>)}
        </svg>
      </div>
      <div className="analytics-trend-labels">{items.map((item) => <span key={item.label}>{item.label}</span>)}</div>
    </> : <p className="analytics-empty">No date values found.</p>}
  </section>;
}

function AppointmentsView({ rows }) {
  const status = useMemo(() => countBy(rows, "status", (v) => titleCase(v)), [rows]);
  const reasons = useMemo(() => countBy(rows, "reason_for_visit", (v) => titleCase(v)), [rows]);
  const months = useMemo(() => {
    const grouped = new Map();
    rows.forEach((r) => {
      const date = r.appointment_date || "";
      const key = date.length >= 7 ? date.slice(0, 7) : "Unknown";
      grouped.set(key, (grouped.get(key) || 0) + 1);
    });
    return [...grouped.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([label, value]) => ({ label, value }));
  }, [rows]);
  const scheduled = rows.filter((r) => r.status.toLowerCase() === "scheduled").length;
  const noShow = rows.filter((r) => r.status.toLowerCase() === "no-show" || r.status.toLowerCase() === "no show").length;
  return <>
    <div className="analytics-metrics">
      <MetricCard label="Appointments" value={compact(rows.length)} detail="Rows in source file" icon="▦" />
      <MetricCard label="Scheduled" value={compact(scheduled)} detail="Status: Scheduled" icon="◷" />
      <MetricCard label="No-show records" value={compact(noShow)} detail="Status: No-show" icon="↗" />
      <MetricCard label="Visit reasons" value={compact(new Set(rows.map((r) => r.reason_for_visit).filter(Boolean)).size)} detail="Distinct reasons recorded" icon="✚" />
    </div>
    <div className="analytics-chart-grid">
      <TrendChart title="Appointment volume" data={months} valueLabel="Appointments" />
      <BarChart title="Appointment status" data={status} />
      <BarChart title="Reasons for visit" data={reasons} horizontal />
    </div>
  </>;
}

function MedicinesView({ rows }) {
  return <>
    <div className="analytics-metrics">
      <MetricCard label="Medicine records" value={compact(rows.length)} detail="Rows in source file" icon="▦" />
      <MetricCard label="Categories" value={compact(new Set(rows.map((r) => r.Category).filter(Boolean)).size)} detail="Distinct categories" icon="◈" />
      <MetricCard label="Dosage forms" value={compact(new Set(rows.map((r) => r["Dosage Form"]).filter(Boolean)).size)} detail="Distinct forms" icon="✚" />
      <MetricCard label="Manufacturers" value={compact(new Set(rows.map((r) => r.Manufacturer).filter(Boolean)).size)} detail="Distinct manufacturers" icon="⌂" />
    </div>
    <div className="analytics-chart-grid">
      <BarChart title="Medicine categories" data={countBy(rows, "Category", titleCase)} />
      <BarChart title="Dosage forms" data={countBy(rows, "Dosage Form", titleCase)} />
      <BarChart title="Classification" data={countBy(rows, "Classification", titleCase)} />
      <BarChart title="Top manufacturers" data={countBy(rows, "Manufacturer")} horizontal />
    </div>
  </>;
}

function ThermalView({ rows }) {
  const valid = rows.filter((r) => Number.isFinite(Number(r.urb_lst_mean_c)));
  const cities = useMemo(
  () => averageBy(valid, "city", "urb_lst_mean_c"),
  [valid]
);

const seasons = useMemo(
  () => averageBy(valid, "season", "urb_lst_mean_c").map((r) => ({
    ...r,
    label: titleCase(r.label),
  })),
  [valid]
);
  const timeline = useMemo(() => {
    const grouped = new Map();
    valid.forEach((r) => {
      const date = r.start || r.end || "";
      const key = date.length >= 4 ? date.slice(0, 4) : "Unknown";
      const value = Number(r.urb_lst_mean_c);
      const g = grouped.get(key) || { sum: 0, count: 0 };
      g.sum += value; g.count += 1; grouped.set(key, g);
    });
    return [...grouped.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([label, g]) => ({ label, value: g.sum / g.count }));
  }, [valid]);
  const avg = valid.length ? valid.reduce((sum, r) => sum + Number(r.urb_lst_mean_c), 0) / valid.length : 0;
  const hotShare = valid.length ? valid.reduce((sum, r) => sum + (Number(r.urb_hot_share) || 0), 0) / valid.length * 100 : 0;
  return <>
    <div className="analytics-metrics">
      <MetricCard label="Climate records" value={compact(rows.length)} detail="Rows in source file" icon="▦" />
      <MetricCard label="Cities" value={compact(new Set(rows.map((r) => r.city).filter(Boolean)).size)} detail="Locations represented" icon="⌖" />
      <MetricCard label="Mean urban LST" value={`${avg.toFixed(1)}°C`} detail="Average of urb_lst_mean_c" icon="☼" />
      <MetricCard label="Mean urban hot share" value={`${hotShare.toFixed(1)}%`} detail="Average urb_hot_share × 100" icon="♨" />
    </div>
    <div className="analytics-chart-grid">
      <TrendChart title="Urban surface temperature by year" data={timeline} valueLabel="Mean temperature (°C)" />
      <BarChart title="Average temperature by city" data={cities.map((r) => ({ ...r, label: r.label }))} formatter={(v) => `${v.toFixed(1)}°`} />
      <BarChart title="Temperature by season" data={seasons} formatter={(v) => `${v.toFixed(1)}°`} />
    </div>
  </>;
}

function NipahView({ rows }) {
  const cases = rows.filter((r) => (r.Record_Type || "").toLowerCase() === "case");
  const contacts = rows.filter((r) => (r.Record_Type || "").toLowerCase() === "contact");
  return <>
    <div className="analytics-notice"><strong>Research dataset</strong><span>These charts describe only the uploaded file. They are not live surveillance data or public-health guidance.</span></div>
    <div className="analytics-metrics">
      <MetricCard label="Total records" value={compact(rows.length)} detail="Cases and contact records" icon="▦" />
      <MetricCard label="Case records" value={compact(cases.length)} detail="Record_Type = Case" icon="＋" />
      <MetricCard label="Contact records" value={compact(contacts.length)} detail="Record_Type = Contact" icon="◎" />
      <MetricCard label="Districts" value={compact(new Set(rows.map((r) => r.District).filter(Boolean)).size)} detail="Distinct districts listed" icon="⌖" />
    </div>
    <div className="analytics-chart-grid">
      <BarChart title="Final status" data={countBy(cases, "Final_Status", titleCase)} />
      <BarChart title="Records by district" data={countBy(rows, "District")} horizontal />
      <BarChart title="Transmission source" data={countBy(cases, "Transmission_Source")} horizontal />
      <BarChart title="Test result" data={countBy(rows, "Test_Result")} horizontal />
    </div>
  </>;
}

function SymptomsView({ rows }) {
  const symptoms = useMemo(() => countBy(rows, "symptom", titleCase), [rows]);
  const conditions = useMemo(() => countBy(rows, "condition"), [rows]);
  return <>
    <div className="analytics-notice"><strong>Reference data only</strong><span>Symptom-condition associations are taken from the uploaded file and must not be used to diagnose or treat a person.</span></div>
    <div className="analytics-metrics">
      <MetricCard label="Symptom associations" value={compact(rows.length)} detail="Condition–symptom rows" icon="▦" />
      <MetricCard label="Conditions" value={compact(new Set(rows.map((r) => r.condition).filter(Boolean)).size)} detail="Distinct condition labels" icon="◇" />
      <MetricCard label="Unique symptoms" value={compact(new Set(rows.map((r) => r.symptom).filter(Boolean)).size)} detail="Distinct symptom labels" icon="✚" />
      <MetricCard label="Avg. symptoms / condition" value={(rows.length / Math.max(1, new Set(rows.map((r) => r.condition).filter(Boolean)).size)).toFixed(1)} detail="Simple dataset average" icon="⌁" />
    </div>
    <div className="analytics-chart-grid">
      <BarChart title="Most frequently listed symptoms" data={symptoms} horizontal />
      <BarChart title="Conditions with most listed symptoms" data={conditions} horizontal />
    </div>
  </>;
}

export default function Analytics() {
  const [dataset, setDataset] = useState("appointments");
  const [datasets, setDatasets] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all(FILES.map(async (file) => {
      const response = await fetch(`/analytics-data/${file.file}`);
      if (!response.ok) throw new Error(`Could not load ${file.file} (${response.status})`);
      const text = await response.text();
      return [file.id, parseCSV(text)];
    }))
      .then((entries) => { if (active) { setDatasets(Object.fromEntries(entries)); setError(""); setLoading(false); } })
      .catch((err) => { if (active) { setError(`${err.message}. Check that the CSV files are in public/analytics-data/ and restart the frontend.`); setLoading(false); } });
    return () => { active = false; };
  }, []);

  const allRows = useMemo(() => datasets[dataset] || [], [datasets, dataset]);
  const rows = useMemo(() => {
  const term = search.trim().toLowerCase();

  if (!term) return allRows;

  return allRows.filter((row) =>
    Object.values(row).some((value) =>
      String(value).toLowerCase().includes(term)
    )
  );
}, [allRows, search]);
  const activeLabel = FILES.find((f) => f.id === dataset)?.label || "Analytics";
  const renderView = () => {
    if (dataset === "appointments") return <AppointmentsView rows={rows} />;
    if (dataset === "medicines") return <MedicinesView rows={rows} />;
    if (dataset === "thermal") return <ThermalView rows={rows} />;
    if (dataset === "nipah") return <NipahView rows={rows} />;
    return <SymptomsView rows={rows} />;
  };

  return <main className="analytics-page">
    <div className="analytics-hero">
      <div>
        <div className="analytics-eyebrow"><span className="analytics-live-dot" /> CARELINE DATA STUDIO</div>
        <h1>Healthcare <em>Analytics</em></h1>
        <p>Explore trends and patterns across your healthcare research datasets.</p>
      </div>
      <div className="analytics-hero-mark" aria-hidden="true"><span>✳</span><small>DATA<br />INSIGHTS</small></div>
    </div>

    <div className="analytics-source-note"><span className="analytics-source-icon">i</span><span>Research datasets uploaded by you. Figures are calculated in the browser from the source CSV files; they are not live patient data.</span></div>

    <div className="analytics-toolbar">
      <div className="analytics-dataset-tabs" role="tablist" aria-label="Select analytics dataset">
        {FILES.map((file) => <button key={file.id} type="button" role="tab" aria-selected={dataset === file.id} className={dataset === file.id ? "active" : ""} onClick={() => { setDataset(file.id); setSearch(""); }}>
          {file.label}
          <span>{compact((datasets[file.id] || []).length)}</span>
        </button>)}
      </div>
      <label className="analytics-search"><span>⌕</span><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder={`Filter ${activeLabel.toLowerCase()} records…`} /></label>
    </div>

    {loading ? <div className="analytics-state"><div className="analytics-spinner" /><h2>Loading your datasets</h2><p>Reading CSV files and preparing chart summaries…</p></div> :
      error ? <div className="analytics-state analytics-error"><h2>Dataset couldn't load</h2><p>{error}</p></div> :
      <>
        <div className="analytics-section-title"><div><span>OVERVIEW</span><h2>{activeLabel}</h2></div><div className="analytics-record-pill">{compact(rows.length)} records{search ? " matched" : " loaded"}</div></div>
        {renderView()}
        <div className="analytics-footnote">Source: local CSV files · Filters apply to the current dataset · Aggregates update from the filtered records</div>
      </>}
  </main>;
}
