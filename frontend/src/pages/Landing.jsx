import { Link } from  "react-router-dom";
import Navbar from  "../components/Navbar";

const features = [
  { k:  "01 ", t:  "Order-aware answers ", d:  "The bot reads the customer's actual order history and quotes real tracking, ETA, and policy details — never invents data. " },
  { k:  "02 ", t:  "Sentiment + auto-escalation ", d:  "Every message is scored. Angry or urgent? A ticket is created and the chat is handed to a human in the same breath. " },
  { k:  "03 ", t:  "One inbox for everything ", d:  "Bot conversations, escalated tickets, and live human handovers — all in a single admin workspace with priority queue. " },
  { k:  "04 ", t:  "Drop-in widget ", d:  "One <script> tag. Authenticated session passed through. Ships with your existing checkout, account, and order pages. " },
];

const useCases = [
   "Order status & tracking ",  "Refund requests ",  "Return policy ",  "Shipping ETA ",
   "Payment failures ",  "Product availability ",  "Account / login help ",  "FAQ retrieval ",
   "Complaint registration ",  "Priority escalation ",
];

export default function Landing() {
  return (
    <div className= "App " data-testid= "landing-page ">
      <Navbar />

      {/* HERO */}
      <section className= "hero-grid " style={{ padding:  "80px 0 100px ", borderBottom:  "1px solid var(--line) " }}>
        <div className= "container-app fade-up ">
          <span className= "tag-mono " data-testid= "hero-tag ">customer support · re-imagined</span>
          <h1 className= "font-display " style={{ fontSize:  "clamp(44px, 7vw, 92px) ", lineHeight: 1, fontWeight: 500,
                margin:  "26px 0 22px ", letterSpacing:  "-0.03em ", maxWidth: 920 }}>
            Support that reads <em className= "serif-italic " style={{ color:  "var(--accent) " }}>the order</em>,
            feels <em className= "serif-italic " style={{ color:  "var(--pulse) " }}>the mood</em>,
            and knows when to call a human.
          </h1>
          <p style={{ maxWidth: 640, fontSize: 18, color:  "var(--ink-2) ", marginBottom: 32 }}>
            HelpDesk·ai is an embeddable, ai-powered support layer for e-commerce.
            Ships with sentiment routing, ticket generation, and a real-time admin console — out of the box.
          </p>
          <div style={{ display:  "flex ", gap: 12, flexWrap:  "wrap " }}>
            <Link to="/register" className="btn btn-primary" data-testid="hero-cta-primary">Try the demo →</Link>
            <Link to="/login" className="btn btn-ghost" data-testid="hero-cta-secondary">Sign in</Link>
            <span className= "tag-mono " style={{ alignSelf:  "center " }}>demo: demo@shopper.com / Demo@12345</span>
          </div>
        </div>
      </section>

      {/* USE CASES MARQUEE */}
      <section style={{ padding:  "32px 0 ", borderBottom:  "1px solid var(--line) ", background:  "var(--paper-2) " }}>
        <div className= "container-app " style={{ display:  "flex ", gap: 10, flexWrap:  "wrap " }}>
          {useCases.map((u, i) => (
            <span key={i} className= "badge " data-testid={`use-case-${i}`}>{u}</span>
          ))}
        </div>
      </section>

      {/* FEATURES */}
      <section style={{ padding:  "100px 0 " }}>
        <div className= "container-app " style={{ display:  "grid ", gridTemplateColumns:  "300px 1fr ", gap: 80 }}>
          <div>
            <span className= "tag-mono ">/features</span>
            <h2 className= "font-display " style={{ fontSize: 44, fontWeight: 500, margin:  "16px 0 ", letterSpacing:  "-0.02em " }}>
              Built like a senior support team — distilled into software.
            </h2>
          </div>
          <div style={{ display:  "grid ", gridTemplateColumns:  "1fr 1fr ", gap: 40 }}>
            {features.map((f, i) => (
              <div key={i} data-testid={`feature-${i}`}>
                <div className= "font-mono " style={{ fontSize: 12, color:  "var(--accent) ", marginBottom: 10 }}>{f.k}</div>
                <h3 className= "font-display " style={{ fontSize: 24, fontWeight: 500, marginBottom: 8 }}>{f.t}</h3>
                <p style={{ color:  "var(--ink-2) " }}>{f.d}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer style={{ borderTop:  "1px solid var(--line) ", padding:  "32px 0 ", background:  "var(--paper-2) " }}>
        <div className= "container-app " style={{ display:  "flex ", justifyContent:  "space-between ",
              alignItems:  "center ", flexWrap:  "wrap ", gap: 12 }}>
          <span className= "font-mono " style={{ fontSize: 12, color:  "var(--muted) " }}>© 2026 HelpDesk·ai · powered by AI</span>
          <span className= "font-mono " style={{ fontSize: 12, color:  "var(--muted) " }}>{`<script src= "/helpdesk-widget.js " />`}</span>
        </div>
      </footer>
    </div>
  );
}
