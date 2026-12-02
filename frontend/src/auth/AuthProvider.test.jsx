import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";
import { AuthProvider, useAuth } from "./AuthContext";
import { ProtectedRoute } from "./ProtectedRoute";

function AuthInspector() {
  const { user, authMode, getAuthHeaders, logout } = useAuth();
  return (
    <div>
      <span>mode:{authMode}</span>
      <span>user:{user ? user.id : "none"}</span>
      <span>header:{getAuthHeaders()["X-Dev-User"] || "none"}</span>
      <button type="button" onClick={logout}>
        Log out
      </button>
    </div>
  );
}

describe("AuthProvider and ProtectedRoute", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it("redirects unauthenticated visitors to /staff/login", () => {
    render(
      <AuthProvider modeOverride="dev">
        <MemoryRouter initialEntries={["/staff"]}>
          <Routes>
            <Route path="/staff/login" element={<div>Login page</div>} />
            <Route
              path="/staff"
              element={
                <ProtectedRoute>
                  <div>Secret staff screen</div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    expect(screen.getByText("Login page")).toBeInTheDocument();
    expect(screen.queryByText("Secret staff screen")).not.toBeInTheDocument();
  });

  it("persists dev user and attaches X-Dev-User header after login", async () => {
    function LoginTrigger() {
      const { login } = useAuth();
      return (
        <button type="button" onClick={() => login({ username: "dev-staff-1" })}>
          Do login
        </button>
      );
    }

    render(
      <AuthProvider modeOverride="dev">
        <LoginTrigger />
        <AuthInspector />
      </AuthProvider>
    );

    expect(screen.getByText("mode:dev")).toBeInTheDocument();
    expect(screen.getByText("user:none")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Do login" }));
    await waitFor(() => {
      expect(screen.getByText("user:dev-staff-1")).toBeInTheDocument();
    });
    expect(screen.getByText("header:dev-staff-1")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Log out" }));
    expect(screen.getByText("user:none")).toBeInTheDocument();
  });
});
