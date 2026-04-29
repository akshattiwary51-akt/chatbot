import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  const nav = useNavigate();

  return (
    <nav
      style={{
        borderBottom: "1px solid var(--line)",
        background: "rgba(245,242,235,0.85)",
        backdropFilter: "blur(10px)",
        position: "sticky",
        top: 0,
        zIndex: 30,
      }}
    >
      <div
        className="container-app"
        style={{ display: "flex", alignItems: "center", justifyContent: "space-between", height: 64 }}
      >
        <Link
          to="/"
          style={{ display: "flex", alignItems: "center", gap: 10, textDecoration: "none", color: "var(--ink)" }}
          data-testid="brand-link"
        >
          <div
            style={{
              width: 28,
              height: 28,
              borderRadius: 8,
              background: "var(--ink)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "var(--paper)",
            }}
          >
            <span className="font-display" style={{ fontSize: 20, fontWeight: 600, lineHeight: 1 }}>
              h
            </span>
          </div>
          <span className="font-display" style={{ fontSize: 22, fontWeight: 500 }}>
            HelpDesk
            <em className="serif-italic" style={{ color: "var(--accent)" }}>
              ·ai
            </em>
          </span>
        </Link>
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <span className="tag-mono">v1.0 · live</span>
          {user === undefined ? null : user ? (
            <>
              {(user.role === "admin" || user.role === "agent") && (
                <Link to="/admin" className="btn btn-ghost btn-sm" data-testid="nav-admin">
                  Admin
                </Link>
              )}
              <Link to="/chat" className="btn btn-ghost btn-sm" data-testid="nav-chat">
                Open chat
              </Link>
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => {
                  logout();
                  nav("/");
                }}
                data-testid="nav-logout"
              >
                Sign out · {user.name.split(" ")[0]}
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn btn-ghost btn-sm" data-testid="nav-login">
                Sign in
              </Link>
              <Link to="/register" className="btn btn-primary btn-sm" data-testid="nav-register">
                Get started
              </Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}
