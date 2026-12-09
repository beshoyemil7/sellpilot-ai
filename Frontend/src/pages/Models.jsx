import Page from "../components/Page.jsx";
import { useApi } from "../api/useApi.js";
import { BASE } from "../api/client.js";

const n0 = (v) => Number(v).toLocaleString("en", { maximumFractionDigits: 0 });
const n3 = (v) => Number(v).toFixed(3);

function Table({ head, rows }) {
  return <div className="table-wrap"><table><thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead>
    <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody></table></div>;
}

export default function Models() {
  const ev = useApi("/api/evaluation");
  const st = useApi("/api/models/status");
  const e = ev.data;
  const empty = !e && !ev.loading && !ev.error;
  return (
    <Page title="Model performance" demo={ev.demo} loading={ev.loading} error={ev.error}
      note={st.data ? `Forecast source: ${st.data.forecast}. Purchase model: ${st.data.purchase}.` : "Results of the two PyTorch models"}>
      {(empty || ev.demo) && <p className="empty">No results yet. Start the backend and run <code>python -m ml.run_all</code>.</p>}
      {e && (<>
        <div className="panel"><h2>Sales forecasting</h2>
          <Table head={["Model", "MAE (R$)", "RMSE (R$)"]} rows={[
            [`MLP ${e.forecasting.best.hidden}`, n0(e.forecasting.test.mae), n0(e.forecasting.test.rmse)],
            ["Baseline: tomorrow = today", n0(e.forecasting.baseline.mae), n0(e.forecasting.baseline.rmse)]]} />
          <p className="note">MLP vs baseline (MAE): {e.forecasting.improvementOverBaselinePct.toFixed(1)}%</p>
          <Table head={["Hidden", "Learning rate", "Train loss", "Validation loss", "Test MAE", "Fit"]}
            rows={e.forecasting.experiments.map((r) => [r.hidden, r.lr, n3(r.trainLoss), n3(r.valLoss), n0(r.testMae), r.fit])} />
        </div>
        <div className="panel"><h2>Purchase prediction</h2>
          <Table head={["Model", "Accuracy", "Precision", "Recall", "F1", "AUC"]} rows={[
            [`MLP ${e.purchase.best.hidden}`, ...["accuracy", "precision", "recall", "f1", "auc"].map((k) => n3(e.purchase.test[k]))],
            ["Logistic regression", ...["accuracy", "precision", "recall", "f1", "auc"].map((k) => n3(e.purchase.logisticRegression[k]))]]} />
          <p className="note">Only {(e.purchase.positiveRate * 100).toFixed(1)}% of customers buy again, so accuracy alone is misleading; look at recall and F1.</p>
          <Table head={["Hidden", "Learning rate", "Train loss", "Validation loss", "Validation F1", "Fit"]}
            rows={e.purchase.experiments.map((r) => [r.hidden, r.lr, n3(r.trainLoss), n3(r.valLoss), n3(r.valF1), r.fit])} />
        </div>
        <div className="plots">{e.plots.map((f) => <img key={f} src={`${BASE}/plots/${f}`} alt={f.replace(".png", "").replace(/_/g, " ")} />)}</div>
      </>)}
    </Page>
  );
}
