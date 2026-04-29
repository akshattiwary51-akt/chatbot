import { useEffect, useRef, useState, useCallback } from  "react";
import { useAuth } from  "../context/AuthContext";
import client from  "../lib/api";
import Navbar from  "../components/Navbar";
import ChatPanel from  "../components/ChatPanel";

export default function CustomerChat() {
  const { user } = useAuth();
  const [conversations, setConversations] = useState([]);
  const [active, setActive] = useState(null);
  const loadingRef = useRef(false);

  const load = useCallback(async () => {
    if (loadingRef.current) return;
    loadingRef.current = true;
    try {
      const { data } = await client.get("/chat/conversations");
      if (data.length === 0) {
        const { data: c } = await client.post("/chat/conversations");
        setConversations([c]);
        setActive(c);
        return;
      }

      setConversations(data);
      setActive((current) => {
        if (!current) return data[0];
        return data.find((x) => x.id === current.id) || data[0];
      });
    } finally {
      loadingRef.current = false;
    }
  }, []);

  useEffect(() => { if (user) load(); }, [user, load]);

  const startNew = async () => {
    const { data } = await client.post("/chat/conversations");
    setConversations((prev) => [data, ...prev]);
    setActive(data);
  };

  if (user === undefined) return null;
  if (!user) return <div className= "container-app " style={{ padding: 80 }}>Please sign in.</div>;

  return (
    <div className= "App ">
      <Navbar />
      <div className= "container-app " style={{ paddingTop: 24, paddingBottom: 24 }}>
        <div className= "card fade-up " style={{ display:  "grid ", gridTemplateColumns:  "300px 1fr ",
              minHeight:  "calc(100vh - 130px) ", overflow:  "hidden " }} data-testid= "customer-chat ">
          {/* Sidebar */}
          <aside style={{ borderRight:  "1px solid var(--line) ", display:  "flex ", flexDirection:  "column " }}>
            <div style={{ padding: 18, borderBottom:  "1px solid var(--line) ", display:  "flex ",
                  alignItems:  "center ", justifyContent:  "space-between " }}>
              <span className= "tag-mono ">/conversations</span>
              <button className= "btn btn-accent btn-sm " onClick={startNew} data-testid= "new-chat-btn ">+ New</button>
            </div>
            <div className= "scroll-area " style={{ flex: 1 }}>
              {conversations.map((c) => (
                <button key={c.id} onClick={() => setActive(c)}
                        className= "w-full "
                        style={{ display:  "block ", width:  "100% ", textAlign:  "left ", padding:  "14px 18px ",
                                 background: active?.id === c.id ?  "var(--paper-2) " :  "transparent ",
                                 borderBottom:  "1px solid var(--line) ", border:  "none ", cursor:  "pointer " }}
                        data-testid={`conv-item-${c.id}`}>
                  <p style={{ fontWeight: 500, fontSize: 14, marginBottom: 4,
                              overflow:  "hidden ", textOverflow:  "ellipsis ", whiteSpace:  "nowrap " }}>
                    {c.title}
                  </p>
                  <div style={{ display:  "flex ", gap: 6 }}>
                    {c.last_sentiment && <span className={`dot dot-${c.last_sentiment}`} />}
                    <span className= "font-mono " style={{ fontSize: 11, color:  "var(--muted) " }}>
                      {c.escalated ?  "⚡ ticket  " + c.ticket_id : c.status}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          </aside>
          {/* Main panel */}
          <ChatPanel conversation={active} onChange={load} />
        </div>
      </div>
    </div>
  );
}
