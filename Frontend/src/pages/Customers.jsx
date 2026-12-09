import { useEffect, useState } from "react";
import Page from "../components/Page.jsx";
import DataTable from "../components/DataTable.jsx";
import { useApi } from "../api/useApi.js";
import { api } from "../api/client.js";

const money = (v) => "R$ " + Number(v).toLocaleString("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const blank = { id: "", city: "", state: "" };
const short = (id) => <span title={id}>{id.length > 12 ? id.slice(0, 8) + "…" : id}</span>;

export default function Customers() {
  const [q, setQ] = useState("");
  const [dq, setDq] = useState("");
  useEffect(() => { const t = setTimeout(() => setDq(q), 300); return () => clearTimeout(t); }, [q]);
  const { data, demo, loading, error } = useApi(`/api/customers?limit=200${dq ? `&q=${encodeURIComponent(dq)}` : ""}`);
  const [rows, setRows] = useState([]);
  const [form, setForm] = useState(null);
  const [msg, setMsg] = useState("");

  useEffect(() => { if (data) setRows(data); }, [data]);

  async function save(e) {
    e.preventDefault();
    const c = { id: form.id.trim(), city: form.city.trim(), state: form.state.trim().toUpperCase() };
    const r = await api("/api/customers", { method: "POST", body: JSON.stringify(c) });
    if (r.error) { setMsg(r.error); return; }
    setRows([r.data && !r.demo ? r.data : { ...c, orders: 0, spent: 0, recency: null }, ...rows]);
    setForm(null); setMsg(`Added customer ${c.id}.`);
  }
  async function remove(r) {
    const res = await api(`/api/customers/${encodeURIComponent(r.id)}`, { method: "DELETE" });
    if (res.error) { setMsg(res.error); return; }
    setRows(rows.filter((x) => x.id !== r.id)); setMsg(`Deleted customer ${r.id}.`);
  }

  const columns = [
    { key: "id", label: "Customer", render: (r) => short(r.id) }, { key: "city", label: "City" }, { key: "state", label: "State" },
    { key: "orders", label: "Orders", num: true }, { key: "spent", label: "Total spent", num: true, render: (r) => money(r.spent) },
    { key: "recency", label: "Days since last order", num: true },
    { key: "act", label: "", render: (r) => <button className="link danger" onClick={() => remove(r)}>Delete</button> },
  ];

  return (
    <Page title="Customers" note="Top 200 matching customers by total spend" demo={demo} loading={loading} error={error}
      actions={<button className="primary" onClick={() => setForm(blank)}>Add customer</button>}>
      {msg && <p className="toast" role="status">{msg}</p>}
      {form && (
        <form className="panel form" onSubmit={save}>
          {[["id", "Customer ID", 64], ["city", "City", 40], ["state", "State (2 letters)", 2]].map(([k, l, max]) => (
            <label key={k}>{l}<input required value={form[k]} maxLength={max} onChange={(e) => setForm({ ...form, [k]: e.target.value })} /></label>))}
          <div className="form-actions"><button className="primary">Save customer</button><button type="button" onClick={() => setForm(null)}>Cancel</button></div>
        </form>)}
      <input className="search" type="search" placeholder="Search by ID, city or state" aria-label="Search customers" value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="panel"><DataTable columns={columns} rows={rows} /></div>
    </Page>
  );
}
