import { useEffect, useState } from "react";
import { RealtimeClient, getWsBaseUrl } from "../realtime/RealtimeClient";

export function useQueueRealtime({
  queueId,
  tokenId = null,
  enabled = true,
  wsUrl,
  WebSocketImpl,
  onQueueUpdated,
}) {
  const effectiveUrl = wsUrl !== undefined ? wsUrl : getWsBaseUrl();
  const [wsStatus, setWsStatus] = useState("idle");

  useEffect(() => {
    if (!effectiveUrl || !queueId || !enabled) {
      setWsStatus("idle");
      return undefined;
    }
    const client = new RealtimeClient({
      url: effectiveUrl,
      queueId,
      tokenId,
      WebSocketImpl,
      onStatusChange: (status) => setWsStatus(status),
      onEvent: (event) => {
        if (
          event?.type === "queue_updated" &&
          (!event.queueId || event.queueId === queueId)
        ) {
          onQueueUpdated?.();
        }
      },
    });
    client.connect();
    return () => client.close();
  }, [effectiveUrl, queueId, tokenId, enabled, WebSocketImpl, onQueueUpdated]);

  if (!effectiveUrl || !enabled || wsStatus === "idle" || wsStatus === "closed") {
    return "polling";
  }
  if (wsStatus === "open") {
    return "live";
  }
  return "reconnecting";
}

export function useVisibilityPolling({
  onPoll,
  onResume,
  intervalMs,
  enabled = true,
}) {
  useEffect(() => {
    if (!enabled) {
      return undefined;
    }
    let timerId = null;

    function clearTimer() {
      if (timerId !== null) {
        clearInterval(timerId);
        timerId = null;
      }
    }

    function startTimer() {
      clearTimer();
      if (document.visibilityState === "hidden") {
        return;
      }
      timerId = setInterval(() => {
        if (document.visibilityState !== "hidden") {
          onPoll();
        }
      }, intervalMs);
    }

    function handleVisibility() {
      if (document.visibilityState === "hidden") {
        clearTimer();
      } else {
        (onResume || onPoll)();
        startTimer();
      }
    }

    startTimer();
    document.addEventListener("visibilitychange", handleVisibility);

    return () => {
      clearTimer();
      document.removeEventListener("visibilitychange", handleVisibility);
    };
  }, [onPoll, onResume, intervalMs, enabled]);
}
