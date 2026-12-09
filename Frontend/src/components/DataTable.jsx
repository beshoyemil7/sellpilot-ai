import { useMemo, useState } from "react";

export default function DataTable({ columns, rows, pageSize = 12 }) {
  const [sort, setSort] = useState(null);
  const [page, setPage] = useState(0);

  const sorted = useMemo(() => {
    if (!sort) return rows;
    const { key, dir } = sort;
    return [...rows].sort((a, b) => (a[key] > b[key] ? 1 : a[key] < b[key] ? -1 : 0) * dir);
  }, [rows, sort]);

  const pages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const view = sorted.slice(page * pageSize, (page + 1) * pageSize);
  const toggle = (key) => { setPage(0); setSort((s) => (s?.key === key ? { key, dir: -s.dir } : { key, dir: 1 })); };

  if (!rows.length) return <p className="empty">No rows match. Clear the search to see all records.</p>;
  return (
    <>
      <div className="table-wrap">
        <table>
          <thead><tr>{columns.map((c) => (
            <th key={c.key} className={c.num ? "num" : ""} aria-sort={sort?.key === c.key ? (sort.dir === 1 ? "ascending" : "descending") : "none"}>
              <button onClick={() => toggle(c.key)}>{c.label}{sort?.key === c.key ? (sort.dir === 1 ? " ↑" : " ↓") : ""}</button>
            </th>))}</tr></thead>
          <tbody>{view.map((r, i) => (
            <tr key={r.id ?? i}>{columns.map((c) => <td key={c.key} className={c.num ? "num" : ""}>{c.render ? c.render(r) : r[c.key]}</td>)}</tr>))}
          </tbody>
        </table>
      </div>
      <div className="pager">
        <span>{sorted.length} records</span>
        <button disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</button>
        <span>Page {page + 1} of {pages}</span>
        <button disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </>
  );
}
