import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as staffApi from "../api/staffApi";
import { AuthProvider } from "../auth/AuthContext";
import { QueueFormPage } from "./QueueFormPage";

describe("QueueFormPage", () => {
  beforeEach(() => {
    window.localStorage.setItem("waitless_dev_staff_user", "dev-staff-1");
  });

  afterEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it("validates fields and creates a queue", async () => {
    const createSpy = vi.spyOn(staffApi, "createQueue").mockResolvedValueOnce({
      queueId: "q_new",
      name: "Lab",
    });

    render(
      <AuthProvider modeOverride="dev">
        <MemoryRouter initialEntries={["/staff/queues/new"]}>
          <Routes>
            <Route path="/staff/queues/new" element={<QueueFormPage />} />
            <Route path="/staff/queues/:queueId" element={<div>Control Panel</div>} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    fireEvent.click(screen.getByRole("button", { name: "Create queue" }));
    expect(screen.getByRole("alert")).toHaveTextContent(/queue name is required/i);
    expect(createSpy).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText(/queue name/i), {
      target: { value: "Lab Counter" },
    });
    fireEvent.change(screen.getByLabelText(/organisation name/i), {
      target: { value: "City Clinic" },
    });
    fireEvent.change(screen.getByLabelText(/prefix/i), {
      target: { value: "l" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create queue" }));

    await waitFor(() => {
      expect(screen.getByText("Control Panel")).toBeInTheDocument();
    });
    expect(createSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        name: "Lab Counter",
        orgName: "City Clinic",
        prefix: "L",
      }),
      { "X-Dev-User": "dev-staff-1" }
    );
  });

  it("requires confirmation before closing a queue", async () => {
    vi.spyOn(staffApi, "listMyQueues").mockResolvedValueOnce({
      queues: [
        {
          queueId: "demo-clinic",
          name: "Dr. Rao",
          orgName: "City Clinic",
          prefix: "A",
          status: "OPEN",
          defaultServiceMinutes: 5,
          maxWaiting: 100,
          timezone: "Asia/Kolkata",
          graceMinutes: 5,
        },
      ],
    });
    const updateSpy = vi
      .spyOn(staffApi, "updateQueue")
      .mockResolvedValueOnce({ status: "CLOSED" });

    render(
      <AuthProvider modeOverride="dev">
        <MemoryRouter initialEntries={["/staff/queues/demo-clinic/edit"]}>
          <Routes>
            <Route path="/staff/queues/:queueId/edit" element={<QueueFormPage />} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    expect(await screen.findByDisplayValue("Dr. Rao")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.getByText("Close this queue?")).toBeInTheDocument();
    expect(updateSpy).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Confirm close" }));
    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(
        "demo-clinic",
        { status: "CLOSED" },
        { "X-Dev-User": "dev-staff-1" }
      );
    });
  });
});
