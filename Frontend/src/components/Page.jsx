export default function Page({ title, note, demo, loading, error, actions, children }) {
  return (
    <section>
      <header className="page-head">
        <div><h1>{title}</h1>{note && <p className="note">{note}</p>}</div>
        <div className="head-side">{demo && <span className="badge" title="Backend not reachable. Showing sample data from the Olist dataset.">Demo data</span>}{actions}</div>
      </header>
      {error ? <p className="empty error" role="alert">{error}</p> : loading ? <p className="empty">Loading…</p> : children}
    </section>
  );
}
