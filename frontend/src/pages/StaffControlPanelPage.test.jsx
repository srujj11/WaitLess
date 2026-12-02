import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import * as staffApi from "../api/staffApi";
import * as visitorApi from "../api/visitorApi";
import { AuthProvider } from "../auth/AuthContext";
import { StaffControlPanelPage } from "./StaffControlPanelPage";

function renderPanel() {
  return render(
    <AuthProvider modeOverride="dev">
      <MemoryRouter initialEntries={["/staff/queues/demo-clinic"]}>
        <Routes>
          <Route
            path="/staff/queues/:queueId"
            element={<StaffControlPanelPage />}
          />
        </Routes>
      </MemoryRouter>
    </AuthProvider>
  );
}

function mockPanelData({ tokens = [], waitingOrder = [] } = {}) {
  vi.spyOn(visitorApi, "getQueue").mockResolvedValue({
    queueId: "demo-clinic",
    name: "Dr. Rao",
    orgName: "City Clinic",
    status: "OPEN",
  });
  vi.spyOn(staffApi, "listQueueTokens").mockResolvedValue({
    tokens,
    waitingOrder,
  });
  vi.spyOn(staffApi, "getQueueSummary").mockResolvedValue({
    served: 2,
    waiting: waitingOrder.length,
    skipped: 1,
    cancelled: 0,
    averageServiceMinutes: 4.5,
  });
}

describe("StaffControlPanelPage", () => {
  beforeEach(() => {
    window.localStorage.setItem("waitless_dev_staff_user", "dev-staff-1");
  });

  afterEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it("disables Call next when nobody is waiting", async () => {
    mockPanelData({ tokens: [], waitingOrder: [] });
    renderPanel();

    expect(await screen.findByText(/nobody is waiting yet/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Call next" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Start" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Complete" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Skip" })).toBeDisabled();
  });

  it("renders waiting list in backend order with priority badge and enables Call next", async () => {
    const t1 = {
      tokenId: "t1",
      displayCode: "A-001",
      visitorName: "Asha",
      isPriority: false,
      status: "WAITING",
      createdAt: new Date().toISOString(),
    };
    const t2 = {
      tokenId: "t2",
      displayCode: "A-002",
      visitorName: "Dev",
      isPriority: true,
      status: "WAITING",
      createdAt: new Date().toISOString(),
    };
    mockPanelData({ tokens: [t1, t2], waitingOrder: ["t2", "t1"] });
    const callSpy = vi
      .spyOn(staffApi, "callNextToken")
      .mockResolvedValueOnce({ token: { ...t2, status: "CALLED" } });

    renderPanel();
    expect(await screen.findByText("Waiting list (2)")).toBeInTheDocument();
    expect(screen.getByText("★ Priority")).toBeInTheDocument();

    const rows = screen.getAllByRole("listitem");
    expect(rows[0]).toHaveTextContent("A-002");
    expect(rows[1]).toHaveTextContent("A-001");

    // Keyboard shortcut N triggers Call next
    fireEvent.keyDown(window, { key: "n" });
    await waitFor(() => {
      expect(callSpy).toHaveBeenCalledWith("demo-clinic", {
        "X-Dev-User": "dev-staff-1",
      });
    });
  });

  it("enables Complete when SERVING and surfaces 409 conflict error cleanly", async () => {
    const active = {
      tokenId: "t1",
      displayCode: "A-001",
      visitorName: "Asha",
      status: "SERVING",
      startedAt: new Date().toISOString(),
    };
    mockPanelData({ tokens: [active], waitingOrder: [] });
    vi.spyOn(staffApi, "completeToken").mockRejectedValueOnce(
      new ApiError(409, "CONFLICT", "Someone else already updated this token.")
    );

    renderPanel();
    const completeBtn = await screen.findByRole("button", { name: "Complete" });
    expect(completeBtn).toBeEnabled();
    expect(screen.getByRole("button", { name: "Call next" })).toBeDisabled();

    fireEvent.keyDown(window, { key: "c" });
    expect(
      await screen.findByText("Someone else already updated this token.")
    ).toBeInTheDocument();
  });

  it("renders daily summary strip metrics from mocked API data", async () => {
    mockPanelData({ tokens: [], waitingOrder: [] });
    renderPanel();

    const summaryRegion = await screen.findByRole("region", {
      name: "Today summary",
    });
    expect(summaryRegion).toHaveTextContent("Served today");
    expect(summaryRegion).toHaveTextContent("2");
    expect(summaryRegion).toHaveTextContent("Waiting now");
    expect(summaryRegion).toHaveTextContent("Skipped");
    expect(summaryRegion).toHaveTextContent("1");
    expect(summaryRegion).toHaveTextContent("Cancelled");
    expect(summaryRegion).toHaveTextContent("4.5m");
  });

  it("enables Start and Skip when CALLED, and Recall when SKIPPED and idle", async () => {
    const calledToken = {
      tokenId: "t1",
      displayCode: "A-001",
      visitorName: "Asha",
      status: "CALLED",
      calledAt: new Date().toISOString(),
    };
    const skippedToken = {
      tokenId: "t2",
      displayCode: "A-002",
      visitorName: "Bala",
      status: "SKIPPED",
    };
    mockPanelData({ tokens: [calledToken, skippedToken], waitingOrder: [] });
    const startSpy = vi
      .spyOn(staffApi, "startToken")
      .mockResolvedValueOnce({ ...calledToken, status: "SERVING" });

    renderPanel();
    const startBtn = await screen.findByRole("button", { name: "Start" });
    expect(startBtn).toBeEnabled();
    expect(screen.getByRole("button", { name: "Skip" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Complete" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Recall" })).toBeDisabled();

    fireEvent.click(startBtn);
    await waitFor(() => {
      expect(startSpy).toHaveBeenCalledWith("t1", {
        "X-Dev-User": "dev-staff-1",
      });
    });
  });

  it("allows Recall for skipped token when no active token and handles initial load error", async () => {
    vi.spyOn(visitorApi, "getQueue").mockRejectedValueOnce(
      new ApiError(500, "INTERNAL_ERROR", "Server unavailable")
    );
    vi.spyOn(staffApi, "listQueueTokens").mockRejectedValueOnce(
      new ApiError(500, "INTERNAL_ERROR", "Server unavailable")
    );
    vi.spyOn(staffApi, "getQueueSummary").mockRejectedValueOnce(
      new ApiError(500, "INTERNAL_ERROR", "Server unavailable")
    );

    const { unmount } = renderPanel();
    expect(await screen.findByText("Server unavailable")).toBeInTheDocument();
    unmount();

    const skippedToken = {
      tokenId: "t2",
      displayCode: "A-002",
      visitorName: "Bala",
      status: "SKIPPED",
    };
    mockPanelData({ tokens: [skippedToken], waitingOrder: [] });
    const recallSpy = vi
      .spyOn(staffApi, "recallToken")
      .mockResolvedValueOnce({ ...skippedToken, status: "CALLED" });

    renderPanel();
    const recallBtn = await screen.findByRole("button", { name: "Recall" });
    expect(recallBtn).toBeEnabled();
    fireEvent.click(recallBtn);
    await waitFor(() => {
      expect(recallSpy).toHaveBeenCalledWith("t2", {
        "X-Dev-User": "dev-staff-1",
      });
    });
  });
});
