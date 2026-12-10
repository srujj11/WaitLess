import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Toast } from "../components/Toast";

export function StaffLoginPage() {
  const { user, authMode, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("dev-staff-1");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const destination = location.state?.from || "/staff";

  if (user) {
    return <Navigate to={destination} replace />;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login({ username });
      navigate(destination, { replace: true });
    } catch (err) {
      setError(err?.message || "Sign-in failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="stack-md">
      {authMode === "dev" && (
        <Toast
          tone="warn"
          title="DEV MODE"
          message="Local dev authentication is active (no password required). Sign in cleanly as dev-staff-1 to manage seeded queues."
        />
      )}

      <Card className="ui-card--accent">
        <form className="stack-md" onSubmit={handleSubmit} noValidate>
          <div className="stack-sm" style={{ gap: "0.25rem" }}>
            <span className="ui-eyebrow">Staff Portal</span>
            <h1 style={{ margin: 0 }}>Staff Sign In</h1>
            <p className="ui-hint">
              Manage your queues, call waiting visitors, print QR posters, and view analytics.
            </p>
          </div>
          <div className="ui-field">
            <label className="ui-label" htmlFor="staff-id-input">
              {authMode === "dev" ? "Staff user ID" : "Email"}
            </label>
            <input
              id="staff-id-input"
              className="ui-input"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="dev-staff-1"
            />
          </div>
          {error && <ErrorMessage title="Cannot sign in" message={error} />}
          <Button type="submit" fullWidth loading={submitting}>
            Sign in as staff
          </Button>
        </form>
      </Card>
    </div>
  );
}
