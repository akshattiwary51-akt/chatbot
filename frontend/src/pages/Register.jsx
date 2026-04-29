import { useState } from  "react";
import { Link, useNavigate } from  "react-router-dom";
import { useAuth } from  "../context/AuthContext";
import Navbar from  "../components/Navbar";

export default function Register() {
  const { register, formatErr } = useAuth();
  const nav = useNavigate();
  const [name, setName] = useState( " ");
  const [email, setEmail] = useState( " ");
  const [password, setPassword] = useState( " ");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState( " ");

  const submit = async (e) => {
    e.preventDefault(); setErr( " "); setBusy(true);
    try { await register(name, email, password); nav("/chat"); }
    catch (e) { setErr(formatErr(e)); } finally { setBusy(false); }
  };

  return (
    <div className= "App ">
      <Navbar />
      <div className= "container-app " style={{ paddingTop: 64, display:  "grid ", placeItems:  "center " }}>
        <div className= "card fade-up " style={{ padding: 40, width:  "100% ", maxWidth: 460 }} data-testid= "register-card ">
          <span className= "tag-mono ">/sign-up</span>
          <h1 className= "font-display " style={{ fontSize: 40, fontWeight: 500, margin:  "10px 0 6px " }}>
            Get <em className= "serif-italic " style={{ color:  "var(--pulse) " }}>started</em>.
          </h1>
          <p style={{ color:  "var(--muted) ", marginBottom: 28 }}>Create your customer account in seconds.</p>
          <form onSubmit={submit} style={{ display:  "grid ", gap: 16 }}>
            <div>
              <label className= "label ">Name</label>
              <input className= "input " required value={name} onChange={(e) => setName(e.target.value)}
                     data-testid= "register-name " />
            </div>
            <div>
              <label className= "label ">Email</label>
              <input className= "input " type= "email " required value={email}
                     onChange={(e) => setEmail(e.target.value)} data-testid= "register-email " />
            </div>
            <div>
              <label className= "label ">Password</label>
              <input className= "input " type= "password " required minLength={6} value={password}
                     onChange={(e) => setPassword(e.target.value)} data-testid= "register-password " />
            </div>
            {err && <div style={{ color:  "var(--bad) ", fontSize: 13 }} data-testid= "register-error ">{err}</div>}
            <button className= "btn btn-primary " type= "submit " disabled={busy} data-testid= "register-submit ">
              {busy ?  "Creating… " :  "Create account → "}
            </button>
          </form>
          <p style={{ marginTop: 24, fontSize: 13, color:  "var(--muted) " }}>
            Already have one?{ "  "}
            <Link to="/login" style={{ color: "var(--accent)", fontWeight: 500 }} data-testid="register-login-link ">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
