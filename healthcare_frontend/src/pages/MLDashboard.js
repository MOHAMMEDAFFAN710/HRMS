import React, { useEffect, useMemo, useState } from "react";
import API from "../services/api";
import "../styles/MLDashboard.css";

// Display-only page for the no-show model research in healthcare_backend/ml/.
// All numbers come from the result files via GET /api/ml-results/.

const WITH_AGE = "Original model (with age)";
const NO_AGE = "No-age model";
const METRICS = ["ROC-AUC", "PR-AUC", "Precision", "Recall", "F1-score"];
const METRIC_HELP = {
    "ROC-AUC": "How well the model ranks no-shows above attendees",
    Recall: "Share of real no-shows the model catches",
    Precision: "Share of flagged patients who really no-show",
    "F1-score": "Balance of precision and recall",
};
const FEATURE_NAMES = {
    waiting_days: "Waiting days",
    Age: "Age",
    appointment_weekday: "Weekday",
    appointment_month: "Month",
    Gender_F: "Gender: female",
    Gender_M: "Gender: male",
};

const pct = (value, digits = 1) => `${(Number(value) * 100).toFixed(digits)}%`;
const dec = (value) => Number(value).toFixed(3);
const count = (value) => Math.round(Number(value)).toLocaleString();
const featureName = (raw) => {
    const key = String(raw).replace(/^(numeric|categorical)__/, "");
    return FEATURE_NAMES[key] || key.replace(/_/g, " ");
};

const Legend = () => (
    <div className="insights-legend" aria-hidden="true">
        <span><i className="swatch swatch-age" />With age</span>
        <span><i className="swatch swatch-noage" />Without age</span>
    </div>
);

const PairBars = ({ withAge, noAge, max = 1, format = pct }) => (
    <div className="pair-bars">
        <div className="pair-bar"><span className="pair-track"><span className="pair-fill fill-age" style={{ width: `${(withAge / max) * 100}%` }} /></span><b>{format(withAge)}</b></div>
        <div className="pair-bar"><span className="pair-track"><span className="pair-fill fill-noage" style={{ width: `${(noAge / max) * 100}%` }} /></span><b>{format(noAge)}</b></div>
    </div>
);

const CalibrationChart = ({ rows }) => {
    const width = 520;
    const height = 320;
    const pad = { top: 16, right: 18, bottom: 44, left: 52 };
    const max = Math.max(0.05, ...rows.flatMap((row) => [row["Mean predicted probability"], row["Observed no-show rate"]]));
    const top = Math.ceil(max * 10) / 10;
    const x = (value) => pad.left + (value / top) * (width - pad.left - pad.right);
    const y = (value) => height - pad.bottom - (value / top) * (height - pad.top - pad.bottom);
    const ticks = Array.from({ length: Math.round(top / 0.1) + 1 }, (_, index) => index * 0.1);
    const series = [["Original", "line-age"], ["No-age", "line-noage"]].map(([model, className]) => ({
        className,
        points: rows.filter((row) => row.Model === model).map((row) => [x(row["Mean predicted probability"]), y(row["Observed no-show rate"])]),
    }));

    return (
        <svg className="calibration-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Calibration chart: predicted no-show probability against observed no-show rate for both models">
            {ticks.map((tick) => (
                <g key={tick}>
                    <line x1={pad.left} x2={width - pad.right} y1={y(tick)} y2={y(tick)} className="grid-line" />
                    <text x={pad.left - 10} y={y(tick) + 4} textAnchor="end" className="axis-text">{pct(tick, 0)}</text>
                    <text x={x(tick)} y={height - pad.bottom + 18} textAnchor="middle" className="axis-text">{pct(tick, 0)}</text>
                </g>
            ))}
            <line x1={x(0)} y1={y(0)} x2={x(top)} y2={y(top)} className="perfect-line" />
            {series.map(({ className, points }) => (
                <g key={className} className={className}>
                    <polyline points={points.map((point) => point.join(",")).join(" ")} />
                    {points.map(([cx, cy]) => <circle key={`${cx}-${cy}`} cx={cx} cy={cy} r="3.5" />)}
                </g>
            ))}
            <text x={(pad.left + width - pad.right) / 2} y={height - 6} textAnchor="middle" className="axis-title">Predicted no-show probability</text>
            <text transform={`translate(14 ${(pad.top + height - pad.bottom) / 2}) rotate(-90)`} textAnchor="middle" className="axis-title">Observed no-show rate</text>
        </svg>
    );
};

const MLDashboard = () => {
    const [results, setResults] = useState(null);
    const [error, setError] = useState("");
    const [groupBy, setGroupBy] = useState("gender");

    useEffect(() => {
        API.getMlResults()
            .then(({ data }) => setResults(data))
            .catch(() => setError("Model results could not be loaded."));
    }, []);

    const overall = useMemo(() => {
        const rows = results?.overall || [];
        return Object.fromEntries(rows.map((row) => [row.Metric, { withAge: row[WITH_AGE], noAge: row[NO_AGE] }]));
    }, [results]);

    const fairnessRows = useMemo(() => {
        const rows = results?.[groupBy] || [];
        const groupKey = groupBy === "gender" ? "Gender" : "Age group";
        const order = groupBy === "gender" ? ["F", "M"] : ["Under 18", "18-30", "31-45", "46-60", "Over 60"];
        const labels = { F: "Female", M: "Male" };
        return order
            .map((group) => {
                const original = rows.find((row) => row[groupKey] === group && row.Model === "Original");
                const noAge = rows.find((row) => row[groupKey] === group && row.Model === "No-age");
                return original && noAge ? { group: labels[group] || group, original, noAge } : null;
            })
            .filter(Boolean);
    }, [results, groupBy]);

    if (error) return <main className="insights-page"><p className="insights-error" role="alert">{error}</p></main>;
    if (!results) return <main className="insights-page"><p className="insights-loading">Loading model results...</p></main>;

    const withAgeModel = results.models?.with_age;
    const noAgeModel = results.models?.no_age;
    const testAppointments = (results.gender || []).filter((row) => row.Model === "Original").reduce((sum, row) => sum + row.Records, 0);
    const features = [...(results.feature_importance || [])].sort((a, b) => b.Importance - a.Importance);
    const topFeature = features[0]?.Importance || 1;
    const bootstrap = results.bootstrap || [];
    const ciMax = Math.max(0.01, ...bootstrap.map((row) => row.CI_Upper));

    return (
        <main className="insights-page">
            <header className="insights-header">
                <div>
                    <p className="insights-kicker">PROJECT RESEARCH / NO-SHOW MODEL</p>
                    <h1>Model insights</h1>
                    <p>How well the appointment no-show models perform, and whether they treat patient groups fairly.</p>
                </div>
                {testAppointments > 0 && <span className="insights-total"><strong>{count(testAppointments)}</strong> test appointments</span>}
            </header>

            <section className="insights-overview" aria-label="Headline results">
                {["ROC-AUC", "Recall", "Precision", "F1-score"].map((metric) => overall[metric] && (
                    <article key={metric}>
                        <span>{metric}</span>
                        <strong>{metric === "ROC-AUC" ? dec(overall[metric].withAge) : pct(overall[metric].withAge)}</strong>
                        <small>{METRIC_HELP[metric]}</small>
                        <em>Without age: {metric === "ROC-AUC" ? dec(overall[metric].noAge) : pct(overall[metric].noAge)}</em>
                    </article>
                ))}
            </section>

            <section className="insights-grid">
                <div className="insights-panel">
                    <div className="insights-panel-heading"><h2>Model comparison</h2><Legend /></div>
                    <p className="insights-note">The same test appointments scored by both models. Longer is better.</p>
                    {METRICS.filter((metric) => overall[metric]).map((metric) => (
                        <div className="metric-row" key={metric}>
                            <span>{metric}</span>
                            <PairBars withAge={overall[metric].withAge} noAge={overall[metric].noAge} format={metric.includes("AUC") ? dec : pct} />
                        </div>
                    ))}
                </div>

                <div className="insights-panel">
                    <div className="insights-panel-heading"><h2>Is the gap real?</h2><span>95% bootstrap interval</span></div>
                    <p className="insights-note">How much the with-age model beats the no-age model. If the whole range sits right of zero, the gain is unlikely to be chance.</p>
                    {bootstrap.map((row) => (
                        <div className="ci-row" key={row.Metric}>
                            <span>{row.Metric}</span>
                            <span className="ci-track">
                                <span className="ci-range" style={{ left: `${Math.max(0, row.CI_Lower) / ciMax * 100}%`, width: `${(row.CI_Upper - Math.max(0, row.CI_Lower)) / ciMax * 100}%` }} />
                                <span className="ci-point" style={{ left: `${row.Difference / ciMax * 100}%` }} />
                            </span>
                            <b>+{(row.Difference * 100).toFixed(1)} pts</b>
                            <i className={row.CI_Lower > 0 ? "ci-badge is-real" : "ci-badge"}>{row.CI_Lower > 0 ? "Real gain" : "Unclear"}</i>
                        </div>
                    ))}
                </div>
            </section>

            <section className="insights-panel insights-fairness">
                <div className="insights-panel-heading">
                    <div><h2>Fairness across patient groups</h2><p className="insights-note">Error rates should be similar for every group. Missed no-shows are false negatives; wrongly flagged patients are false positives.</p></div>
                    <div className="insights-toggle" role="group" aria-label="Group patients by">
                        <button type="button" aria-pressed={groupBy === "gender"} onClick={() => setGroupBy("gender")}>Gender</button>
                        <button type="button" aria-pressed={groupBy === "age"} onClick={() => setGroupBy("age")}>Age group</button>
                    </div>
                </div>
                <Legend />
                <div className="insights-table-wrap">
                    <table>
                        <thead><tr><th>Group</th><th>Appointments</th><th>No-show rate</th><th>Missed no-shows (FNR)</th><th>Wrongly flagged (FPR)</th></tr></thead>
                        <tbody>
                            {fairnessRows.map(({ group, original, noAge }) => (
                                <tr key={group}>
                                    <td><strong>{group}</strong></td>
                                    <td>{count(original.Records)}</td>
                                    <td>{pct(original["No-show rate"])}</td>
                                    <td><PairBars withAge={original["False Negative Rate"]} noAge={noAge["False Negative Rate"]} /></td>
                                    <td><PairBars withAge={original["False Positive Rate"]} noAge={noAge["False Positive Rate"]} /></td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </section>

            <section className="insights-grid">
                <div className="insights-panel">
                    <div className="insights-panel-heading"><h2>What drives the prediction</h2><span>Feature importance</span></div>
                    <p className="insights-note">Share of the with-age model's decisions explained by each input.</p>
                    {features.map((row) => (
                        <div className="feature-row" key={row.Feature}>
                            <span>{featureName(row.Feature)}</span>
                            <span className="pair-track"><span className="pair-fill fill-age" style={{ width: `${(row.Importance / topFeature) * 100}%` }} /></span>
                            <b>{pct(row.Importance)}</b>
                        </div>
                    ))}
                </div>

                <div className="insights-panel">
                    <div className="insights-panel-heading"><h2>Calibration</h2><Legend /></div>
                    <p className="insights-note">When a model says 20%, about 20% of those patients should no-show. Points near the dashed line are well calibrated.</p>
                    {results.calibration && <CalibrationChart rows={results.calibration} />}
                </div>
            </section>

            {(withAgeModel || noAgeModel) && (
                <section className="insights-panel insights-card">
                    <div className="insights-panel-heading"><h2>Model settings</h2><span>From the models' threshold files</span></div>
                    <dl>
                        {withAgeModel && <div><dt>With-age model threshold</dt><dd>Flag a patient when predicted no-show risk is {pct(withAgeModel.threshold)} or higher</dd></div>}
                        {noAgeModel && <div><dt>No-age model threshold</dt><dd>Flag a patient when predicted no-show risk is {pct(noAgeModel.threshold)} or higher</dd></div>}
                        {withAgeModel?.target_validation_recall && <div><dt>How the threshold was chosen</dt><dd>To catch at least {pct(withAgeModel.target_validation_recall, 0)} of no-shows on validation data</dd></div>}
                        {withAgeModel?.calibration && <div><dt>Calibration</dt><dd>{withAgeModel.calibration}</dd></div>}
                        {noAgeModel?.features && <div><dt>No-age model inputs</dt><dd>{noAgeModel.features.map(featureName).join(", ")}</dd></div>}
                    </dl>
                    <p className="insights-notice"><strong>Research only</strong><span>Trained and tested on historical Brazilian appointment data (Medical Appointment No Shows). Needs independent local validation before real use.</span></p>
                </section>
            )}
        </main>
    );
};

export default MLDashboard;
