import { useEffect, useState } from "react";
import { api } from "./client.js";

// Keeps the previous data on screen while a new request (e.g. a search) is loading.
export function useApi(path) {
  const [state, setState] = useState({ data: null, demo: false, error: null, loading: true });
  useEffect(() => {
    let alive = true;
    api(path).then((r) => alive && setState({ ...r, loading: false }));
    return () => { alive = false; };
  }, [path]);
  return state;
}
