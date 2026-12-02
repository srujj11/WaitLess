import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import * as visitorApi from "../api/visitorApi";
import { QueueJoinPage } from "./QueueJoinPage";

function renderJoinPage(queueId = "demo-clinic") {
  return render(
    <MemoryRouter initialEntries={[`/q/${queueId}`]}>
      <Routes>
        <Route path="/q/:queueId" element={<QueueJoinPage />} />
        <Route path="/t/:tokenId" element={<div>Token screen</div>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("QueueJoinPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("validates form fields and navigates to token screen on submit", async () => {
    vi.spyOn(visitorApi, "getQueue").mockResolvedValueOnce({
      queueId: "demo-clinic",
      name: "Dr. Rao",
      orgName: "City Clinic",
      status: "OPEN",
      waitingCount: 2,
      estimatedWaitMinutes: 10,
    });
    const joinSpy = vi.spyOn(visitorApi, "joinQueue").mockResolvedValueOnce({
      tokenId: "tok_abc",
    });

    renderJoinPage();
    expect(await screen.findByRole("heading", { name: "Dr. Rao" })).toBeInTheDocument();

    // Empty name triggers validation without calling API
    fireEvent.click(screen.getByRole("button", { name: "Get my token" }));
    expect(screen.getByRole("alert")).toHaveTextContent(/enter your name/i);
    expect(joinSpy).not.toHaveBeenCalled();

    // Invalid email triggers validation
    fireEvent.change(screen.getByLabelText(/your name/i), {
      target: { value: "Asha" },
    });
    fireEvent.change(screen.getByLabelText(/email/i), {
      target: { value: "bad-email" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Get my token" }));
    expect(screen.getByRole("alert")).toHaveTextContent(/valid email/i);
    expect(joinSpy).not.toHaveBeenCalled();

    // Valid submit navigates to /t/tok_abc
    fireEvent.change(screen.getByLabelText(/email/i), {
      target: { value: "asha@example.com" },
    });
    fireEvent.click(screen.getByLabelText(/priority assistance/i));
    fireEvent.click(screen.getByRole("button", { name: "Get my token" }));

    await waitFor(() => {
      expect(screen.getByText("Token screen")).toBeInTheDocument();
    });
    expect(joinSpy).toHaveBeenCalledWith(
      "demo-clinic",
      expect.objectContaining({
        visitorName: "Asha",
        visitorEmail: "asha@example.com",
        isPriority: true,
      })
    );
  });

  it("shows paused banner and hides join form when queue is PAUSED", async () => {
    vi.spyOn(visitorApi, "getQueue").mockResolvedValueOnce({
      queueId: "demo-clinic",
      name: "Dr. Rao",
      orgName: "City Clinic",
      status: "PAUSED",
      waitingCount: 3,
      estimatedWaitMinutes: 15,
    });

    renderJoinPage();
    expect(await screen.findByText("Queue is paused")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Get my token" })).not.toBeInTheDocument();
  });

  it("shows friendly not-found screen on 404", async () => {
    vi.spyOn(visitorApi, "getQueue").mockRejectedValueOnce(
      new ApiError(404, "NOT_FOUND", "Queue not found")
    );

    renderJoinPage("missing");
    expect(
      await screen.findByRole("heading", { name: "Queue not found" })
    ).toBeInTheDocument();
  });
});
