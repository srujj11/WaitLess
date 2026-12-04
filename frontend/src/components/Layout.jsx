import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export function Layout({ children }) {
  const { authMode, user, logout } = useAuth();

  return (
    <div className="layout-shell">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      {authMode === "dev" && (
        <div
          className="no-print"
          style={{
            backgroundColor: "var(--color-warn-bg)",
            color: "var(--color-warn-text)",
            borderBottom: "1px solid var(--color-warn-border)",
            padding: "0.35rem 1rem",
            textAlign: "center",
            fontSize: "0.85rem",
            fontWeight: 700,
          }}
        >
          DEV MODE — Local development auth (`X-Dev-User`)
        </div>
      )}
      <header className="layout-header">
        <div className="layout-header-inner">
          <Link className="layout-brand" to="/?stay=1">
            WaitLess
          </Link>
          <div className="row-between" style={{ gap: "0.75rem" }}>
            <Link className="ui-btn ui-btn--secondary" to="/staff">
              Staff
            </Link>
            {user && (
              <button
                type="button"
                className="ui-btn ui-btn--secondary"
                onClick={logout}
              >
                Sign out
              </button>
            )}
          </div>
        </div>
      </header>
      <main id="main-content" className="layout-main" tabIndex={-1}>
        {children}
      </main>
    </div>
  );
}
