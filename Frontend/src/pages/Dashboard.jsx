import Page from "../components/Page.jsx";
import { SalesLine, RankBars } from "../components/Charts.jsx";
import { useApi } from "../api/useApi.js";

const money = (v) => "R$ " + Number(v).toLocaleString("en", { maximumFractionDigits: 0 });

export default function Dashboard() {
  const s = useApi("/api/dashboard/summary");
  const d = useApi("/api/sales/daily");
  const f = useApi("/api/sales/forecast?days=14");
  const st = useApi("/api/sales/top-states");
  const loading = s.loading || d.loading || f.loading || st.loading;
  const demo = s.demo || d.demo || f.demo || st.demo;

  const next14 = f.data?.reduce((a, x) => a + x.sales, 0) ?? 0;
  const stats = s.data && [
    ["Total sales", money(s.data.totalSales)],
    ["Orders", s.data.orders.toLocaleString()],
    ["Customers", s.data.customers.toLocaleString()],
    ["Average order", money(s.data.avgOrder)],
    ["Bought again", s.data.repeatRate + "%"],
    ["Forecast, next 14 days", money(next14)],
  ];

  return (
    <Page title="Dashboard" note="Delivered orders, Jan 2017 to Aug 2018" demo={demo} loading={loading} error={s.error || d.error || f.error || st.error}>
      <div className="stats">{stats?.map(([k, v]) => <div className="stat" key={k}><span>{k}</span><strong>{v}</strong></div>)}</div>
      <div className="panel tall">
        <h2>Daily sales and 14-day forecast</h2>
        <div className="chart"><SalesLine history={d.data?.slice(-120) ?? []} forecast={f.data ?? []} /></div>
      </div>
      <div className="panel">
        <h2>Top states by sales</h2>
        <div className="chart short"><RankBars items={st.data ?? []} /></div>
      </div>
    </Page>
  );
}
