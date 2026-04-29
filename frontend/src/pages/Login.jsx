import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import Navbar from "../components/Navbar";

export default function Login() {
  const { login, formatErr } = useAuth();
  const nav = useNavigate();
  const [email, setEmail] = useState("demo@shopper.com");
  const [password, setPassword] = useState("Demo@12345");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(" ");

  const submit = async (e) => {
    e.preventDefault(); setErr(" "); setBusy(true);
    try {
      const u = await login(email, password);
      nav(u.role === "admin" || u.role === "agent" ? "/admin" : "/chat");
    } catch (e) { setErr(formatErr(e)); } finally { setBusy(false); }
  };

  return (
    <div className="App">
      <Navbar />
      <div className="container-app" style={{ paddingTop: 64, display: "grid", placeItems: "center" }}>
        <div className="card fade-up" style={{ padding: 40, width: "100%", maxWidth: 460 }} data-testid="login-card ">
          <span className= "tag-mono ">/sign-in</span>
          <h1 className= "font-display " style={{ fontSize: 40, fontWeight: 500, margin:  "10px 0 6px " }}>
            Welcome <em className= "serif-italic " style={{ color:  "var(--accent) " }}>back</em>.
          </h1>
          <p style={{ color:  "var(--muted) ", marginBottom: 28 }}>Sign in to your support workspace.</p>
          <form onSubmit={submit} style={{ display:  "grid ", gap: 16 }}>
            <div>
              <label className= "label ">Email</label>
              <input className= "input " type= "email " required value={email}
                     onChange={(e) => setEmail(e.target.value)} data-testid= "login-email " />
            </div>
            <div>
              <label className= "label ">Password</label>
              <input className= "input " type= "password " required value={password}
                     onChange={(e) => setPassword(e.target.value)} data-testid= "login-password " />
            </div>
            {err && <div style={{ color:  "var(--bad) ", fontSize: 13 }} data-testid= "login-error ">{err}</div>}
            <button className= "btn btn-primary " type= "submit " disabled={busy} data-testid= "login-submit ">
              {busy ?  "Signing in… " :  "Sign in → "}
            </button>
          </form>
          <p style={{ marginTop: 24, fontSize: 13, color:  "var(--muted) " }}>
            New here?{ "  "}
            <Link to="/register" style={{ color: "var(--accent)", fontWeight: 500 }} data-testid="login-register-link ">
              Create an account
            </Link>
          </p>
          <div className= "font-mono " style={{ marginTop: 22, padding: 12, background:  "var(--paper-2) ",
                borderRadius: 8, fontSize: 11.5, color:  "var(--muted) " }}>
            admin@helpdesk.ai / Admin@12345 · admin<br />
            demo@shopper.com / Demo@12345 · customer
          </div>
        </div>
      </div>
    </div>
  );
}
