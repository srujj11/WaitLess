import { Link } from "react-router-dom";

export function Layout({ children }) {
  return (
    <div className="layout-shell">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <header className="layout-header">
        <div className="layout-header-inner">
          <Link className="layout-brand" to="/?stay=1">
            WaitLess
          </Link>
        </div>
      </header>
      <main id="main-content" className="layout-main" tabIndex={-1}>
        {children}
      </main>
    </div>
  );
}
