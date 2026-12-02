import { useCallback, useEffect, useState } from "react";
import { getQueueSummary, listQueueTokens } from "../api/staffApi";
import { getQueue } from "../api/visitorApi";
import { useAuth } from "../auth/AuthContext";

const POLL_INTERVAL_MS = 5000;

export function useStaffQueue(queueId) {
  const { getAuthHeaders } = useAuth();
  const [queue, setQueue] = useState(null);
  const [tokens, setTokens] = useState([]);
  const [waitingOrder, setWaitingOrder] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    if (!queueId) return;
    const headers = getAuthHeaders();
    try {
      const [qData, tokData, sumData] = await Promise.all([
        getQueue(queueId),
        listQueueTokens(queueId, headers),
        getQueueSummary(queueId, headers),
      ]);
      setQueue(qData);
      setTokens(tokData.tokens || []);
      setWaitingOrder(tokData.waitingOrder || []);
      setSummary(sumData);
      setError(null);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [getAuthHeaders, queueId]);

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
      if (cancelled || document.visibilityState === "hidden") {
        return;
      }
      timerId = setInterval(() => {
        if (!cancelled && document.visibilityState !== "hidden") {
          refresh();
        }
      }, POLL_INTERVAL_MS);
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
      if (!cancelled) {
        startPolling();
      }
    });
    document.addEventListener("visibilitychange", handleVisibility);

    return () => {
      cancelled = true;
      clearTimer();
      document.removeEventListener("visibilitychange", handleVisibility);
    };
  }, [refresh]);

  return {
    queue,
    tokens,
    waitingOrder,
    summary,
    loading,
    error,
    connectionMode: "polling",
    refresh,
  };
}
