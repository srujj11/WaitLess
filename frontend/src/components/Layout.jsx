import { Link } from "react-router-dom";

export function Layout({ children }) {
  return (
    <div className="layout-shell">
      <header className="layout-header">
        <Link className="layout-brand" to="/">
          WaitLess
        </Link>
      </header>
      <main className="layout-main">{children}</main>
    </div>
  );
}
