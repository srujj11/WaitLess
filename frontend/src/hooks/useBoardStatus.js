import { useCallback, useEffect, useState } from "react";
import { getQueue } from "../api/visitorApi";
import { useQueueRealtime, useVisibilityPolling } from "./useQueueRealtime";

const BOARD_POLL_MS = 4000;
const LIVE_SAFETY_POLL_MS = 60000;

export function useBoardStatus(queueId, realtimeOptions = {}) {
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
      connectionMode === "live" ? LIVE_SAFETY_POLL_MS : BOARD_POLL_MS,
    enabled: Boolean(queueId),
  });

  return { queue, loading, error, connectionMode, refresh };
}
