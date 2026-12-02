import { useCallback, useEffect, useState } from "react";
import { getQueue } from "../api/visitorApi";

const BOARD_POLL_MS = 4000;

export function useBoardStatus(queueId) {
  const [queue, setQueue] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    if (!queueId) return;
    try {
      const next = await getQueue(queueId);
      setQueue(next);
      setError(null);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [queueId]);

  useEffect(() => {
    setLoading(true);
    setError(null);
    let cancelled = false;
    let timerId = null;

    function clearTimer() {
      if (timerId !== null) {
        clearInterval(timerId);
        timerId = null;
      }
    }

    function startPolling() {
      clearTimer();
      if (cancelled || document.visibilityState === "hidden") return;
      timerId = setInterval(() => {
        if (!cancelled && document.visibilityState !== "hidden") {
          refresh();
        }
      }, BOARD_POLL_MS);
    }

    function handleVisibility() {
      if (document.visibilityState === "hidden") {
        clearTimer();
      } else if (!cancelled) {
        refresh();
        startPolling();
      }
    }

    refresh().then(() => {
      if (!cancelled) startPolling();
    });
    document.addEventListener("visibilitychange", handleVisibility);

    return () => {
      cancelled = true;
      clearTimer();
      document.removeEventListener("visibilitychange", handleVisibility);
    };
  }, [refresh]);

  return { queue, loading, error, refresh };
}
