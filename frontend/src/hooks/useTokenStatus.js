import { useCallback, useEffect, useRef, useState } from "react";
import { getToken } from "../api/visitorApi";
import { useQueueRealtime, useVisibilityPolling } from "./useQueueRealtime";

const FALLBACK_POLL_MS = 5000;
const LIVE_SAFETY_POLL_MS = 60000;
const TERMINAL_STATUSES = new Set(["COMPLETED", "CANCELLED"]);

export function useTokenStatus(tokenId, realtimeOptions = {}) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const fetchLatest = useCallback(async () => {
    if (!tokenId) {
      return null;
    }
    try {
      const next = await getToken(tokenId);
      if (!mountedRef.current) return null;
      setData(next);
      setError(null);
      return next;
    } catch (err) {
      if (!mountedRef.current) return null;
      setError(err);
      return null;
    } finally {
      if (mountedRef.current) {
        setLoading(false);
      }
    }
  }, [tokenId]);

  useEffect(() => {
    setData(null);
    setError(null);
    setLoading(true);
    fetchLatest();
  }, [fetchLatest]);

  const isFinished = TERMINAL_STATUSES.has(data?.status);

  const connectionMode = useQueueRealtime({
    queueId: data?.queueId,
    tokenId,
    enabled: Boolean(tokenId) && !isFinished,
    wsUrl: realtimeOptions.wsUrl,
    WebSocketImpl: realtimeOptions.WebSocketImpl,
    onQueueUpdated: fetchLatest,
  });

  useVisibilityPolling({
    onPoll: fetchLatest,
    intervalMs:
      connectionMode === "live" ? LIVE_SAFETY_POLL_MS : FALLBACK_POLL_MS,
    enabled: Boolean(tokenId) && !isFinished,
  });

  return {
    data,
    error,
    loading,
    connectionMode,
    refresh: fetchLatest,
  };
}
