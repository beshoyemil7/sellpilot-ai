import mock from "../data/mock.json";

export const BASE = import.meta.env.VITE_API_URL || "";

const has = (row, q) => Object.values(row).join(" ").toLowerCase().includes(q.toLowerCase());

// Same shapes as the FastAPI backend. Used only when the backend cannot be reached.
const FALLBACK = {
  "/api/dashboard/summary": () => mock.summary,
  "/api/sales/daily": () => mock.daily,
  "/api/sales/forecast": () => mock.forecast,
  "/api/sales/top-states": () => mock.topStates,
  "/api/sales/top-categories": () => mock.topCategories,
  "/api/customers": (p) => mock.customers.filter((c) => !p.get("q") || has(c, p.get("q"))),
  "/api/orders": (p) => mock.orders.filter((o) => (!p.get("state") || o.state === p.get("state")) && (!p.get("q") || has(o, p.get("q")))),
  "/api/segments": () => mock.segments,
  "/api/insights": () => mock.insights,
};

export async function api(path, options) {
  if (BASE) {
    let res = null;
    try {
      res = await fetch(BASE + path, { headers: { "Content-Type": "application/json" }, ...options });
    } catch (e) {
      console.warn("Backend unreachable, using demo data for", path);
    }
    if (res) {
      if (res.ok) return { data: await res.json(), demo: false, error: null };
      const body = await res.json().catch(() => ({}));
      const detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? "");
      return { data: null, demo: false, error: detail || `Request failed (${res.status})` };
    }
  }
  const [key, query] = path.split("?");
  const fn = FALLBACK[key];
  return { data: fn ? fn(new URLSearchParams(query || "")) : null, demo: true, error: null };
}
