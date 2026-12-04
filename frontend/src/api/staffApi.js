import { request } from "./client";

export function listMyQueues(authHeaders) {
  return request("/my/queues", { headers: authHeaders });
}

export function createQueue(payload, authHeaders) {
  return request("/queues", {
    method: "POST",
    headers: authHeaders,
    body: payload,
  });
}

export function updateQueue(queueId, payload, authHeaders) {
  return request(`/queues/${encodeURIComponent(queueId)}`, {
    method: "PATCH",
    headers: authHeaders,
    body: payload,
  });
}

export function listQueueTokens(queueId, authHeaders) {
  return request(`/queues/${encodeURIComponent(queueId)}/tokens`, {
    headers: authHeaders,
  });
}

export function getQueueSummary(queueId, authHeaders) {
  return request(`/queues/${encodeURIComponent(queueId)}/summary`, {
    headers: authHeaders,
  });
}

export function getQueueAnalytics(queueId, days, authHeaders) {
  const query = days ? `?days=${encodeURIComponent(days)}` : "";
  return request(`/queues/${encodeURIComponent(queueId)}/analytics${query}`, {
    headers: authHeaders,
  });
}

export function callNextToken(queueId, authHeaders) {
  return request(`/queues/${encodeURIComponent(queueId)}/call-next`, {
    method: "POST",
    headers: authHeaders,
  });
}

export function startToken(tokenId, authHeaders) {
  return request(`/tokens/${encodeURIComponent(tokenId)}/start`, {
    method: "POST",
    headers: authHeaders,
  });
}

export function completeToken(tokenId, authHeaders) {
  return request(`/tokens/${encodeURIComponent(tokenId)}/complete`, {
    method: "POST",
    headers: authHeaders,
  });
}

export function skipToken(tokenId, authHeaders) {
  return request(`/tokens/${encodeURIComponent(tokenId)}/skip`, {
    method: "POST",
    headers: authHeaders,
  });
}

export function recallToken(tokenId, authHeaders) {
  return request(`/tokens/${encodeURIComponent(tokenId)}/recall`, {
    method: "POST",
    headers: authHeaders,
  });
}
