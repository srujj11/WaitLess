import { Link } from "react-router-dom";

export function Layout({ children }) {
  return (
    <div className="layout-shell">
      <header className="layout-header">
        <div className="layout-header-inner">
          <Link className="layout-brand" to="/">
            WaitLess
          </Link>
        </div>
      </header>
      <main className="layout-main">{children}</main>
    </div>
  );
}
