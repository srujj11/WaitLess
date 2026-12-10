import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

const THEME_STORAGE_KEY = "waitless_theme";

function getInitialTheme() {
  try {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
    if (saved === "light" || saved === "dark") {
      return saved;
    }
  } catch {
    // Ignore storage read errors
  }
  if (
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-color-scheme: dark)").matches
  ) {
    return "dark";
  }
  return "light";
}

function BrandMark() {
  return (
    <span className="layout-brand-mark" aria-hidden="true">
      <svg
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <circle cx="12" cy="12" r="9" />
        <polyline points="12 7 12 12 15.5 14" />
      </svg>
    </span>
  );
}

export function Layout({ children }) {
  const { authMode, user, logout } = useAuth();
  const location = useLocation();
  const [theme, setTheme] = useState(getInitialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // Ignore storage write errors
    }
  }, [theme]);

  const isStaffArea = location.pathname.startsWith("/staff");
  const isHomeArea =
    location.pathname === "/" ||
    location.pathname.startsWith("/q/") ||
    location.pathname.startsWith("/t/");

  return (
    <div className="layout-shell">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      {authMode === "dev" && (
        <div className="dev-auth-bar no-print">
          DEV MODE — Local development auth (`X-Dev-User`)
        </div>
      )}
      <header className="layout-header">
        <div className="layout-header-inner">
          <Link className="layout-brand" to="/?stay=1">
            <BrandMark />
            <span>WaitLess</span>
          </Link>

          <nav className="layout-nav" aria-label="Primary">
            <Link
              className={`nav-pill ${isHomeArea ? "nav-pill--active" : ""}`}
              to="/?stay=1"
            >
              Join Queue
            </Link>
            <Link
              className={`nav-pill ${isStaffArea ? "nav-pill--active" : ""}`}
              to="/staff"
            >
              Staff
            </Link>
            <button
              type="button"
              className="nav-pill"
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
              title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              onClick={() => setTheme((prev) => (prev === "dark" ? "light" : "dark"))}
            >
              <span aria-hidden="true">{theme === "dark" ? "☀" : "☾"}</span>
            </button>
            {user && (
              <button
                type="button"
                className="ui-btn ui-btn--secondary ui-btn--sm"
                onClick={logout}
              >
                Sign out
              </button>
            )}
          </nav>
        </div>
      </header>
      <main
        id="main-content"
        className={`layout-main ${isStaffArea ? "layout-main--wide" : ""}`}
        tabIndex={-1}
      >
        {children}
      </main>
      <footer className="layout-footer no-print">
        <div className="layout-footer-inner">
          <span>WaitLess · QR Virtual Queue &amp; Live Turn Tracker</span>
          <div className="row-wrap">
            <Link to="/?stay=1" style={{ color: "inherit" }}>
              Enter queue code
            </Link>
            <span aria-hidden="true">·</span>
            <Link to="/staff" style={{ color: "inherit" }}>
              Staff portal
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
