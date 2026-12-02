import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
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
    expect(window.localStorage.getItem("waitless_active_token")).toBe("tok_1");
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
});
