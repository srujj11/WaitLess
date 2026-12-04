import { useCallback, useEffect, useState } from "react";
import { getQueueSummary, listQueueTokens } from "../api/staffApi";
import { getQueue } from "../api/visitorApi";
import { useAuth } from "../auth/AuthContext";
import { useQueueRealtime, useVisibilityPolling } from "./useQueueRealtime";

const FALLBACK_POLL_MS = 5000;
const LIVE_SAFETY_POLL_MS = 60000;

export function useStaffQueue(queueId, realtimeOptions = {}) {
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
    refresh();
  }, [refresh]);

  const connectionMode = useQueueRealtime({
    queueId,
    enabled: Boolean(queueId),
    wsUrl: realtimeOptions.wsUrl,
    WebSocketImpl: realtimeOptions.WebSocketImpl,
    onQueueUpdated: refresh,
  });

  useVisibilityPolling({
    onPoll: refresh,
    intervalMs:
      connectionMode === "live" ? LIVE_SAFETY_POLL_MS : FALLBACK_POLL_MS,
    enabled: Boolean(queueId),
  });

  return {
    queue,
    tokens,
    waitingOrder,
    summary,
    loading,
    error,
    connectionMode,
    refresh,
  };
}
