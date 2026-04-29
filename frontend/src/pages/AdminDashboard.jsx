import { useEffect, useState, useCallback } from  "react";
import { useAuth } from  "../context/AuthContext";
import client, { BACKEND_URL } from  "../lib/api";
import Navbar from  "../components/Navbar";
import ChatPanel from  "../components/ChatPanel";

const priorityClass = (p) => p ===  "urgent " ?  "badge-bad " : p ===  "high " ?  "badge-pulse " :
                              p ===  "medium " ?  "badge-warn " :  "badge-info ";

export default function AdminDashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [convs, setConvs] = useState([]);
  const [tickets, setTickets] = useState([]);
  const [active, setActive] = useState(null);
  const [tab, setTab] = useState( "conversations ");

  const load = useCallback(async () => {
    const [s, c, t] = await Promise.all([
      client.get("/admin/stats"),
      client.get("/admin/conversations"),
      client.get("/tickets"),
    ]);
    setStats(s.data); setConvs(c.data); setTickets(t.data);
  }, []);

  useEffect(() => { if (user) load(); }, [user, load]);

  // Admin live feed
  useEffect(() => {
    if (!user || (user.role !==  "admin " && user.role !==  "agent ")) return;
    const token = localStorage.getItem("hd_token");
    const ws = new WebSocket(BACKEND_URL.replace(/^http/, "ws") + `/api/ws/admin?token=${token}`);
    ws.onmessage = () => load();
    return () => ws.close();
  }, [user, load]);

  const takeOver = async (cid) => {
    await client.post(`/admin/conversations/${cid}/takeover`);
    await load();
  };
  const updateTicket = async (tid, patch) => {
    await client.patch(`/tickets/${tid}`, patch);
    await load();
  };

  if (user === undefined) return null;
  if (!user || (user.role !==  "admin " && user.role !==  "agent "))
    return <div className= "container-app " style={{ padding: 80 }}>Admin only.</div>;

  return (
    <div className= "App ">
      <Navbar />
      <div className= "container-app " style={{ paddingTop: 24, paddingBottom: 24 }} data-testid= "admin-dashboard ">
        <div style={{ display:  "flex ", alignItems:  "baseline ", justifyContent:  "space-between ", marginBottom: 18 }}>
          <h1 className= "font-display " style={{ fontSize: 36, fontWeight: 500 }}>
            Operator <em className= "serif-italic " style={{ color:  "var(--accent) " }}>console</em>
          </h1>
          <span className= "tag-mono ">live · auto-refreshing</span>
        </div>

        {/* KPI cards */}
        {stats && (
          <div style={{ display:  "grid ", gridTemplateColumns:  "repeat(6, 1fr) ", gap: 14, marginBottom: 24 }} data-testid= "admin-kpis ">
            <div className= "kpi "><div className= "k ">Active chats</div><div className= "v ">{stats.active_chats}</div></div>
            <div className= "kpi "><div className= "k ">Open tickets</div><div className= "v ">{stats.open_tickets}</div></div>
            <div className= "kpi "><div className= "k ">Urgent</div><div className= "v " style={{ color:  "var(--bad) " }}>{stats.urgent_tickets}</div></div>
            <div className= "kpi "><div className= "k ">Escalations 24h</div><div className= "v ">{stats.escalations_today}</div></div>
            <div className= "kpi "><div className= "k ">Avg sentiment</div><div className= "v ">{stats.avg_sentiment_score}</div></div>
            <div className= "kpi "><div className= "k ">Bot resolution</div><div className= "v ">{stats.bot_resolution_rate}%</div></div>
          </div>
        )}

        {/* Tabs */}
        <div style={{ display:  "flex ", gap: 8, marginBottom: 14 }}>
          <button className={`btn btn-sm ${tab ===  "conversations " ?  "btn-primary " :  "btn-ghost "}`}
                  onClick={() => setTab( "conversations ")} data-testid= "tab-conversations ">Conversations</button>
          <button className={`btn btn-sm ${tab ===  "tickets " ?  "btn-primary " :  "btn-ghost "}`}
                  onClick={() => setTab( "tickets ")} data-testid= "tab-tickets ">Tickets</button>
        </div>

        {tab ===  "conversations " && (
          <div className= "card " style={{ display:  "grid ", gridTemplateColumns:  "380px 1fr ",
                minHeight: 560, overflow:  "hidden " }}>
            <aside style={{ borderRight:  "1px solid var(--line) " }}>
              <div style={{ padding: 14, borderBottom:  "1px solid var(--line) " }}>
                <span className= "tag-mono ">/all-conversations</span>
              </div>
              <div className= "scroll-area " style={{ maxHeight: 560 }}>
                {convs.map((c) => (
                  <button key={c.id} onClick={() => setActive(c)}
                          style={{ display:  "block ", width:  "100% ", textAlign:  "left ",
                                   padding:  "14px 16px ", border:  "none ", cursor:  "pointer ",
                                   background: active?.id === c.id ?  "var(--paper-2) " :  "transparent ",
                                   borderBottom:  "1px solid var(--line) " }}
                          data-testid={`admin-conv-${c.id}`}>
                    <div style={{ display:  "flex ", justifyContent:  "space-between ", alignItems:  "center " }}>
                      <p style={{ fontWeight: 500, fontSize: 14 }}>{c.user_name}</p>
                      {c.unread_admin > 0 && (
                        <span className= "badge badge-pulse ">{c.unread_admin}</span>
                      )}
                    </div>
                    <p style={{ fontSize: 12.5, color:  "var(--muted) ", margin:  "4px 0 6px ",
                                overflow:  "hidden ", textOverflow:  "ellipsis ", whiteSpace:  "nowrap " }}>
                      {c.title}
                    </p>
                    <div style={{ display:  "flex ", gap: 6, alignItems:  "center " }}>
                      {c.last_sentiment && <span className={`dot dot-${c.last_sentiment}`} />}
                      <span className= "font-mono " style={{ fontSize: 11, color:  "var(--muted) " }}>
                        {c.status}{c.escalated ?  " · ⚡ " :  " "}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            </aside>
            <div style={{ display:  "flex ", flexDirection:  "column " }}>
              {active && active.status !==  "human " && (
                <div style={{ padding: 12, borderBottom:  "1px solid var(--line) ",
                      background:  "var(--paper-2) ", display:  "flex ", justifyContent:  "flex-end " }}>
                  <button className= "btn btn-pulse btn-sm " onClick={() => takeOver(active.id)}
                          data-testid= "takeover-btn ">Take over chat</button>
                </div>
              )}
              <div style={{ flex: 1 }}>
                <ChatPanel conversation={active} asAgent={true} onChange={load} />
              </div>
            </div>
          </div>
        )}

        {tab ===  "tickets " && (
          <div className= "card " style={{ overflow:  "hidden " }}>
            <table style={{ width:  "100% ", borderCollapse:  "collapse " }} data-testid= "tickets-table ">
              <thead style={{ background:  "var(--paper-2) " }}>
                <tr>
                  {[ "ID ",  "Customer ",  "Subject ",  "Category ",  "Priority ",  "Status ",  "Created "].map((h) => (
                    <th key={h} style={{ textAlign:  "left ", padding: 14, fontSize: 11.5,
                          fontFamily:  "JetBrains Mono ", textTransform:  "uppercase ",
                          letterSpacing:  ".08em ", color:  "var(--muted) ",
                          borderBottom:  "1px solid var(--line) " }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {tickets.map((t) => (
                  <tr key={t.id} style={{ borderBottom:  "1px solid var(--line) " }}>
                    <td style={{ padding: 14 }} className= "font-mono "><strong>{t.id}</strong></td>
                    <td style={{ padding: 14 }}>{t.user_name}<br />
                      <span style={{ fontSize: 12, color:  "var(--muted) " }}>{t.user_email}</span></td>
                    <td style={{ padding: 14, maxWidth: 320 }}>{t.subject}</td>
                    <td style={{ padding: 14 }}><span className= "badge ">{t.category}</span></td>
                    <td style={{ padding: 14 }}><span className={`badge ${priorityClass(t.priority)}`}>{t.priority}</span></td>
                    <td style={{ padding: 14 }}>
                      <select className= "input " style={{ padding:  "6px 10px ", fontSize: 13 }}
                              value={t.status}
                              onChange={(e) => updateTicket(t.id, { status: e.target.value })}
                              data-testid={`ticket-status-${t.id}`}>
                        <option value= "open ">open</option>
                        <option value= "in_progress ">in_progress</option>
                        <option value= "resolved ">resolved</option>
                        <option value= "closed ">closed</option>
                      </select>
                    </td>
                    <td style={{ padding: 14, fontSize: 12, color:  "var(--muted) " }} className= "font-mono ">
                      {new Date(t.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
                {tickets.length === 0 && (
                  <tr><td colSpan={7} style={{ padding: 40, textAlign:  "center ", color:  "var(--muted) " }}>
                    No tickets yet. They'll appear here when customers escalate.
                  </td></tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
