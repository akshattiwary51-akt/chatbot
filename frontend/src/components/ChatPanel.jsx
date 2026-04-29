/* Shared real-time chat panel used by both customer & admin views. */
import { useEffect, useRef, useState } from  "react";
import client, { BACKEND_URL } from  "../lib/api";

const sentimentClass = (s) => `dot dot-${s ||  "neutral "}`;

export default function ChatPanel({ conversation, asAgent = false, onChange }) {
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState( " ");
  const [sending, setSending] = useState(false);
  const [typing, setTyping] = useState(false);
  const wsRef = useRef(null);
  const scrollRef = useRef(null);
  const onChangeRef = useRef(onChange);

  const cid = conversation?.id;

  useEffect(() => {
    onChangeRef.current = onChange;
  }, [onChange]);

  // Load history
  useEffect(() => {
    if (!cid) return;
    let cancelled = false;
    (async () => {
      const { data } = await client.get(`/chat/conversations/${cid}/messages`);
      if (!cancelled) setMessages(data);
    })();
    return () => { cancelled = true; };
  }, [cid]);

  // WebSocket
  useEffect(() => {
    if (!cid) return;
    const token = localStorage.getItem("hd_token");
    if (!token) return;
    const wsUrl = BACKEND_URL.replace(/^http/, "ws") + `/api/ws/chat/${cid}?token=${token}`;
    let ws = null;
    let cancelled = false;

    const connectTimer = window.setTimeout(() => {
      if (cancelled) return;
      ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onmessage = (e) => {
        const ev = JSON.parse(e.data);
        if (ev.type === "message") {
          setTyping(false);
          const m = ev.message;
          setMessages((prev) => prev.some((x) => x.id === m.id) ? prev : [...prev, m]);
          if (onChangeRef.current) onChangeRef.current();
        } else if (ev.type === "typing") {
          setTyping(true);
          setTimeout(() => setTyping(false), 4000);
        } else if (ev.type === "escalated") {
          if (onChangeRef.current) onChangeRef.current();
        }
      };
      ws.onclose = () => {
        if (wsRef.current === ws) wsRef.current = null;
      };
    }, 0);

    return () => {
      cancelled = true;
      window.clearTimeout(connectTimer);
      if (ws && (ws.readyState === WebSocket.CONNECTING || ws.readyState === WebSocket.OPEN)) {
        ws.close();
      }
    };
  }, [cid]);

  // Auto-scroll
  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [messages, typing]);

  const send = async (e) => {
    e?.preventDefault();
    const t = text.trim(); if (!t || sending) return;
    setSending(true); setText( " ");
    if (asAgent) {
      // REST for admin replies (also broadcasts via save_message)
      try {
        await client.post(`/admin/conversations/${cid}/reply`, { text: t });
      } finally { setSending(false); }
    } else if (wsRef.current && wsRef.current.readyState === 1) {
      setTyping(true);
      wsRef.current.send(JSON.stringify({ text: t }));
      setSending(false);
    } else {
      try {
        await client.post(`/chat/conversations/${cid}/messages`, { text: t });
      } finally { setSending(false); }
    }
  };

  if (!conversation) {
    return (
      <div style={{ display:  "grid ", placeItems:  "center ", height:  "100% ",
                    color:  "var(--muted) " }}>
        <span className= "font-mono " style={{ fontSize: 13 }}>Select or start a conversation</span>
      </div>
    );
  }

  const status = conversation.status;
  const sentiment = conversation.last_sentiment;

  return (
    <div style={{ display:  "flex ", flexDirection:  "column ", height:  "100% " }} data-testid= "chat-panel ">
      <div style={{ padding:  "16px 22px ", borderBottom:  "1px solid var(--line) ",
            display:  "flex ", alignItems:  "center ", justifyContent:  "space-between ", background:  "white " }}>
        <div>
          <p style={{ fontWeight: 500, fontSize: 15 }} data-testid= "chat-title ">{conversation.title}</p>
          <div style={{ display:  "flex ", alignItems:  "center ", gap: 8, marginTop: 4 }}>
            <span className= "badge " data-testid= "chat-status ">
              {status === "bot" ? "Bot · live" : status === "human" ? "Human handover" : "Closed"}
            </span>
            {sentiment && (
              <span className= "badge " data-testid= "chat-sentiment ">
                <span className={sentimentClass(sentiment)} /> {sentiment}
              </span>
            )}
            {conversation.escalated && (
              <span className= "badge badge-pulse " data-testid= "chat-escalated ">
                ⚡ escalated · {conversation.ticket_id}
              </span>
            )}
          </div>
        </div>
      </div>

      <div ref={scrollRef} className= "scroll-area " style={{ flex: 1, padding:  "20px 22px ",
            display:  "flex ", flexDirection:  "column ", gap: 10, background:  "var(--paper) " }}>
        {messages.map((m) => {
          if (m.role === "system")
            return <div key={m.id} className= "bubble bubble-system " data-testid= "msg-system ">{m.text}</div>;
          if (m.role === "agent")
            return <div key={m.id} className= "bubble bubble-agent " data-testid= "msg-agent "><strong>Agent · </strong>{m.text}</div>;
          if (m.role === "user")
            return <div key={m.id} className= "bubble bubble-user " data-testid= "msg-user ">{m.text}</div>;
          return <div key={m.id} className= "bubble bubble-bot " data-testid= "msg-bot ">{m.text}</div>;
        })}
        {typing && (
          <div className= "typing " data-testid= "typing-indicator ">
            <span /><span /><span />
          </div>
        )}
      </div>

      <form onSubmit={send} style={{ padding: 16, borderTop:  "1px solid var(--line) ",
            display:  "flex ", gap: 10, background:  "white " }}>
        <input className= "input " placeholder={asAgent ?  "Reply as agent… " :  "Type a message… "}
               value={text} onChange={(e) => setText(e.target.value)}
               disabled={sending} data-testid= "chat-input " />
        <button className= "btn btn-primary " disabled={sending || !text.trim()} data-testid= "chat-send ">
          {sending ?  "Sending… " :  "Send "}
        </button>
      </form>
    </div>
  );
}
