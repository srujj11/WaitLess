import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import * as visitorApi from "../api/visitorApi";
import { Home } from "./Home";
import { TokenPage } from "./TokenPage";

function baseToken(overrides = {}) {
  return {
    tokenId: "tok_1",
    queueId: "demo-clinic",
    displayCode: "A-004",
    visitorName: "Asha",
    status: "WAITING",
    queueName: "Dr. Rao",
    orgName: "City Clinic",
    queueStatus: "OPEN",
    position: 2,
    estimatedWaitMinutes: 5,
    createdAt: "2026-12-02T05:00:00+00:00",
    ...overrides,
  };
}

describe("TokenPage", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows You're next at position 1 and saves active token in localStorage", async () => {
    vi.spyOn(visitorApi, "getToken").mockResolvedValueOnce(
      baseToken({ position: 1, estimatedWaitMinutes: 0 })
    );

    render(
      <MemoryRouter initialEntries={["/t/tok_1"]}>
        <Routes>
          <Route path="/t/:tokenId" element={<TokenPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText("A-004")).toBeInTheDocument();
    expect(screen.getByText("You're next")).toBeInTheDocument();
    await waitFor(() => {
      expect(window.localStorage.getItem("waitless_active_token")).toBe("tok_1");
    });
  });

  it("shows counter alert when CALLED and clears storage when COMPLETED", async () => {
    const getTokenSpy = vi.spyOn(visitorApi, "getToken");
    getTokenSpy.mockResolvedValueOnce(baseToken({ status: "CALLED", position: 0 }));

    const { unmount } = render(
      <MemoryRouter initialEntries={["/t/tok_1"]}>
        <Routes>
          <Route path="/t/:tokenId" element={<TokenPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText(/please go to the counter now/i)).toBeInTheDocument();
    unmount();

    getTokenSpy.mockResolvedValueOnce(baseToken({ status: "COMPLETED", position: 0 }));
    render(
      <MemoryRouter initialEntries={["/t/tok_1"]}>
        <Routes>
          <Route path="/t/:tokenId" element={<TokenPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText("Thank you")).toBeInTheDocument();
    await waitFor(() => {
      expect(window.localStorage.getItem("waitless_active_token")).toBeNull();
    });
  });

  it("redirects Home back to saved active token when reopening the site", async () => {
    window.localStorage.setItem("waitless_active_token", "tok_saved");
    vi.spyOn(visitorApi, "getToken").mockResolvedValueOnce(
      baseToken({ tokenId: "tok_saved", status: "SKIPPED", position: 0 })
    );

    render(
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/t/:tokenId" element={<TokenPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(
      await screen.findByText(/you were skipped — ask at the desk or rejoin/i)
    ).toBeInTheDocument();
  });

  it("supports two-step leave-queue confirmation and cancels token", async () => {
    const getTokenSpy = vi
      .spyOn(visitorApi, "getToken")
      .mockResolvedValueOnce(baseToken())
      .mockResolvedValueOnce(baseToken({ status: "CANCELLED", position: 0 }));
    const cancelSpy = vi
      .spyOn(visitorApi, "cancelToken")
      .mockResolvedValueOnce({ tokenId: "tok_1", status: "CANCELLED" });

    render(
      <MemoryRouter initialEntries={["/t/tok_1"]}>
        <Routes>
          <Route path="/t/:tokenId" element={<TokenPage />} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.click(await screen.findByRole("button", { name: "Leave the queue" }));
    expect(
      screen.getByText(/are you sure you want to leave the queue/i)
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Yes, leave queue" }));
    expect(await screen.findByText("Token cancelled")).toBeInTheDocument();
    expect(cancelSpy).toHaveBeenCalledWith("tok_1");
    expect(getTokenSpy).toHaveBeenCalledTimes(2);
  });

  it("keeps last known data and shows Reconnecting banner on offline/error", async () => {
    vi.useFakeTimers();
    vi.spyOn(visitorApi, "getToken")
      .mockResolvedValueOnce(baseToken({ queueStatus: "PAUSED" }))
      .mockRejectedValueOnce(new ApiError(0, "NETWORK_ERROR", "Offline"));

    render(
      <MemoryRouter initialEntries={["/t/tok_1"]}>
        <Routes>
          <Route path="/t/:tokenId" element={<TokenPage />} />
        </Routes>
      </MemoryRouter>
    );

    await act(async () => {
      await Promise.resolve();
    });
    expect(screen.getByText("A-004")).toBeInTheDocument();
    expect(screen.getByText("Queue paused")).toBeInTheDocument();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000);
    });
    expect(screen.getByText("Reconnecting…")).toBeInTheDocument();
    expect(screen.getByText("A-004")).toBeInTheDocument();
    vi.useRealTimers();
  });

  it("shows Token not found on 404", async () => {
    vi.spyOn(visitorApi, "getToken").mockRejectedValueOnce(
      new ApiError(404, "NOT_FOUND", "Token not found")
    );

    render(
      <MemoryRouter initialEntries={["/t/missing"]}>
        <Routes>
          <Route path="/t/:tokenId" element={<TokenPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(
      await screen.findByRole("heading", { name: "Token not found" })
    ).toBeInTheDocument();
  });

  it("announces token status via aria-live polite region and updates document title", async () => {
    vi.spyOn(visitorApi, "getToken").mockResolvedValueOnce(
      baseToken({ status: "CALLED", position: 0 })
    );

    render(
      <MemoryRouter initialEntries={["/t/tok_1"]}>
        <Routes>
          <Route path="/t/:tokenId" element={<TokenPage />} />
        </Routes>
      </MemoryRouter>
    );

    const liveRegion = await screen.findByText(
      /token a-004 called\. go to counter\./i
    );
    expect(liveRegion).toHaveAttribute("aria-live", "polite");
    expect(document.title).toContain("IT'S YOUR TURN (A-004)");
  });
});
