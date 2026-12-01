import { useCallback, useEffect, useRef, useState } from "react";

export const useLoad = (fn, intervalMs = 0, key = null) => {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const fnRef = useRef(fn);
  fnRef.current = fn;

  const reload = useCallback(async () => {
    try {
      setData(await fnRef.current());
      setError(null);
    } catch (e) {
      setError(e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    reload();
    const onRefresh = () => { reload(); };
    window.addEventListener("lm:refresh", onRefresh);
    const t = intervalMs ? setInterval(reload, intervalMs) : null;
    return () => {
      window.removeEventListener("lm:refresh", onRefresh);
      if (t) clearInterval(t);
    };
  }, [reload, intervalMs, key]);

  return { data, error, loading, reload };
};
