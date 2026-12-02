import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "./client";
import { cancelToken, getQueue, getToken, joinQueue } from "./visitorApi";

function mockResponse(status, payload) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    text: () => Promise.resolve(payload !== undefined ? JSON.stringify(payload) : ""),
  });
}

describe("visitorApi", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("fetches public queue info", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockReturnValueOnce(mockResponse(200, { queueId: "demo-clinic", name: "Dr. Rao" }));

    const queue = await getQueue("demo-clinic");
    expect(queue).toEqual({ queueId: "demo-clinic", name: "Dr. Rao" });
    expect(fetchSpy).toHaveBeenCalledWith(
      "http://localhost:8000/queues/demo-clinic",
      expect.objectContaining({ method: "GET" })
    );
  });

  it("joins a queue with trimmed payload and Idempotency-Key header", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockReturnValueOnce(mockResponse(201, { tokenId: "tok_1", displayCode: "A-001" }));

    const result = await joinQueue("demo-clinic", {
      visitorName: "  Asha  ",
      visitorEmail: "  asha@example.com ",
      isPriority: true,
      idempotencyKey: "key-123",
    });

    expect(result.tokenId).toBe("tok_1");
    const [, init] = fetchSpy.mock.calls[0];
    expect(init.method).toBe("POST");
    expect(init.headers["Idempotency-Key"]).toBe("key-123");
    expect(JSON.parse(init.body)).toEqual({
      visitorName: "Asha",
      visitorEmail: "asha@example.com",
      isPriority: true,
    });
  });

  it("maps 404 and 409 backend error JSON into ApiError", async () => {
    vi.spyOn(globalThis, "fetch").mockReturnValueOnce(
      mockResponse(404, { error: { code: "NOT_FOUND", message: "Queue not found" } })
    );

    await expect(getToken("missing")).rejects.toMatchObject({
      name: "ApiError",
      status: 404,
      code: "NOT_FOUND",
      message: "Queue not found",
    });

    vi.spyOn(globalThis, "fetch").mockReturnValueOnce(
      mockResponse(409, { error: { code: "QUEUE_CLOSED", message: "Queue is paused" } })
    );

    await expect(cancelToken("tok_1")).rejects.toBeInstanceOf(ApiError);
  });

  it("throws NETWORK_ERROR ApiError when fetch rejects", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new TypeError("Failed to fetch"));

    await expect(getQueue("demo-clinic")).rejects.toMatchObject({
      status: 0,
      code: "NETWORK_ERROR",
    });
  });
});
