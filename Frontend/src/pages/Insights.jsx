import { useState } from "react";
import Page from "../components/Page.jsx";
import DataTable from "../components/DataTable.jsx";
import { RankBars } from "../components/Charts.jsx";
import { useApi } from "../api/useApi.js";
import { api } from "../api/client.js";

const money = (v) => "R$ " + Number(v).toLocaleString("en", { maximumFractionDigits: 0 });

function Predictor({ demo }) {
  const [id, setId] = useState("");
  const [p, setP] = useState({ recency: 120, frequency: 1, monetary: 150 });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  async function run(body) {
    setError(""); setResult(null);
    const r = await api("/api/predictions/purchase", { method: "POST", body: JSON.stringify(body) });
    if (r.demo) setError("Predictions need the backend. Start it and set VITE_API_URL in .env.");
    else if (r.error) setError(r.error);
    else setResult(r.data);
  }
  return (
    <div className="panel">
      <h2>Will this customer buy again?</h2>
      <div className="two">
        <form onSubmit={(e) => { e.preventDefault(); run({ customer_id: id.trim() }); }} className="form single">
          <label>Look up a customer<input required placeholder="Paste a customer ID" value={id} onChange={(e) => setId(e.target.value)} /></label>
          <button className="primary">Predict</button>
        </form>
        <form onSubmit={(e) => { e.preventDefault(); run({ recency: +p.recency, frequency: +p.frequency, monetary: +p.monetary }); }} className="form single">
          {[["recency", "Days since last order"], ["frequency", "Orders so far"], ["monetary", "Total spent (R$)"]].map(([k, l]) => (
            <label key={k}>{l}<input type="number" min="0" step="any" required value={p[k]} onChange={(e) => setP({ ...p, [k]: e.target.value })} /></label>))}
          <button className="primary">Predict for this profile</button>
        </form>
      </div>
      {error && <p className="empty error" role="alert">{error}</p>}
      {result && (
        <div className="result" role="status">
          <strong>{(result.probability * 100).toFixed(1)}%</strong>
          <div className="meter"><i style={{ width: `${Math.min(100, result.probability * 100)}%` }} /><b style={{ left: `${result.threshold * 100}%` }} title="Decision threshold" /></div>
          <span>{result.willPurchase ? "Likely to buy again" : "Unlikely to buy again"} (decision threshold {(result.threshold * 100).toFixed(0)}%)</span>
        </div>)}
    </div>
  );
}

export default function Insights() {
  const ins = useApi("/api/insights");
  const seg = useApi("/api/segments");
  const columns = [
    { key: "name", label: "Segment" },
    { key: "customers", label: "Customers", num: true, render: (r) => `${r.customers.toLocaleString()} (${r.share}%)` },
    { key: "avgRecency", label: "Days since last order", num: true },
    { key: "avgMonetary", label: "Average spend", num: true, render: (r) => money(r.avgMonetary) },
    { key: "revenueShare", label: "Revenue share", num: true, render: (r) => r.revenueShare + "%" },
    { key: "action", label: "Suggested action" },
  ];
  return (
    <Page title="AI insights" note="Customer segments from K-Means on recency, frequency and spend" demo={ins.demo || seg.demo}
      loading={ins.loading || seg.loading} error={ins.error || seg.error}>
      <div className="insights">
        {ins.data?.items.map((i) => <article key={i.title} className={`insight ${i.tone}`}><h3>{i.title}</h3><p>{i.text}</p></article>)}
      </div>
      <div className="panel"><h2>Share of revenue by segment</h2>
        <div className="chart short"><RankBars percent items={(seg.data?.segments ?? []).map((s) => ({ name: s.name, sales: s.revenueShare }))} /></div></div>
      <div className="panel"><h2>Segments</h2><DataTable columns={columns} rows={(seg.data?.segments ?? []).map((s) => ({ ...s, id: s.name }))} pageSize={10} /></div>
      <Predictor demo={ins.demo} />
    </Page>
  );
}
