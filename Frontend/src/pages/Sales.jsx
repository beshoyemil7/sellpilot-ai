import { useState } from "react";
import Page from "../components/Page.jsx";
import { SalesLine, RankBars } from "../components/Charts.jsx";
import { useApi } from "../api/useApi.js";

const money = (v) => "R$ " + Number(v).toLocaleString("en", { maximumFractionDigits: 0 });
const RANGES = [["Last 30 days", 30], ["Last 90 days", 90], ["All time", 9999]];

export default function Sales() {
  const [range, setRange] = useState(90);
  const [days, setDays] = useState(14);
  const d = useApi("/api/sales/daily");
  const f = useApi(`/api/sales/forecast?days=${days}`);
  const st = useApi("/api/sales/top-states");
  const cat = useApi("/api/sales/top-categories");
  const loading = d.loading || f.loading || st.loading || cat.loading;

  const history = d.data?.slice(-range) ?? [];
  const forecast = (f.data ?? []).slice(0, days);
  const total = (a) => a.reduce((s, x) => s + x.sales, 0);
  const prev = d.data?.slice(-days) ?? [];
  const change = total(prev) ? ((total(forecast) - total(prev)) / total(prev)) * 100 : 0;

  return (
    <Page title="Sales analytics" demo={d.demo || f.demo} loading={loading} error={d.error || f.error || st.error || cat.error}
      note={`Expected ${money(total(forecast))} over the next ${days} days, ${change >= 0 ? "up" : "down"} ${Math.abs(change).toFixed(1)}% on the previous ${days} days.`}
      actions={
        <div className="controls">
          <label>History<select value={range} onChange={(e) => setRange(+e.target.value)}>{RANGES.map(([l, v]) => <option key={v} value={v}>{l}</option>)}</select></label>
          <label>Forecast<select value={days} onChange={(e) => setDays(+e.target.value)}>{[7, 14].map((v) => <option key={v} value={v}>{v} days</option>)}</select></label>
        </div>}>
      <div className="panel tall"><h2>Sales trend</h2><div className="chart"><SalesLine history={history} forecast={forecast} /></div></div>
      <div className="two">
        <div className="panel"><h2>Top states</h2><div className="chart short"><RankBars items={st.data ?? []} /></div></div>
        <div className="panel"><h2>Top product categories</h2><div className="chart short"><RankBars items={cat.data ?? []} color="#d9951c" /></div></div>
      </div>
    </Page>
  );
}
