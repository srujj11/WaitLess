import { useCallback, useEffect, useRef, useState } from "react";
import { getToken } from "../api/visitorApi";

const POLL_INTERVAL_MS = 5000;
const TERMINAL_STATUSES = new Set(["COMPLETED", "CANCELLED"]);

export function useTokenStatus(tokenId) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const dataRef = useRef(null);

  const fetchLatest = useCallback(async () => {
    if (!tokenId) {
      return null;
    }
    try {
      const next = await getToken(tokenId);
      dataRef.current = next;
      setData(next);
      setError(null);
      return next;
    } catch (err) {
      setError(err);
      return null;
    } finally {
      setLoading(false);
    }
  }, [tokenId]);

  useEffect(() => {
    dataRef.current = null;
    setData(null);
    setError(null);
    setLoading(true);

    let cancelled = false;
    let timerId = null;

    function clearTimer() {
      if (timerId !== null) {
        clearInterval(timerId);
        timerId = null;
      }
    }

    function isFinished() {
      return TERMINAL_STATUSES.has(dataRef.current?.status);
    }

    function startPolling() {
      clearTimer();
      if (
        cancelled ||
        isFinished() ||
        document.visibilityState === "hidden"
      ) {
        return;
      }
      timerId = setInterval(() => {
        if (!cancelled && !isFinished() && document.visibilityState !== "hidden") {
          fetchLatest();
        } else if (isFinished()) {
          clearTimer();
        }
      }, POLL_INTERVAL_MS);
    }

    async function init() {
      const first = await fetchLatest();
      if (!cancelled && !TERMINAL_STATUSES.has(first?.status)) {
        startPolling();
      }
    }

    function handleVisibilityChange() {
      if (document.visibilityState === "hidden") {
        clearTimer();
      } else if (!cancelled && !isFinished()) {
        fetchLatest();
        startPolling();
      }
    }

    init();
    document.addEventListener("visibilitychange", handleVisibilityChange);

    return () => {
      cancelled = true;
      clearTimer();
      document.removeEventListener("visibilitychange", handleVisibilityChange);
    };
  }, [fetchLatest]);

  return {
    data,
    error,
    loading,
    connectionMode: "polling",
    refresh: fetchLatest,
  };
}
