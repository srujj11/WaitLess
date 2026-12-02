import { request } from "./client";

export function generateIdempotencyKey() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `idem-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function getQueue(queueId) {
  return request(`/queues/${encodeURIComponent(queueId)}`);
}

export function joinQueue(
  queueId,
  { visitorName, visitorEmail, isPriority = false, idempotencyKey }
) {
  const key = idempotencyKey || generateIdempotencyKey();
  const payload = {
    visitorName: visitorName.trim(),
    isPriority: Boolean(isPriority),
  };
  if (visitorEmail && visitorEmail.trim()) {
    payload.visitorEmail = visitorEmail.trim();
  }
  return request(`/queues/${encodeURIComponent(queueId)}/tokens`, {
    method: "POST",
    headers: {
      "Idempotency-Key": key,
    },
    body: payload,
  });
}

export function getToken(tokenId) {
  return request(`/tokens/${encodeURIComponent(tokenId)}`);
}

export function cancelToken(tokenId) {
  return request(`/tokens/${encodeURIComponent(tokenId)}/cancel`, {
    method: "POST",
  });
}
