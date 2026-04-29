"# HelpDesk·ai — Production-Grade AI Customer Support for E-commerce

A startup-grade, embeddable customer-support chatbot built with **FastAPI + React + MongoDB + WebSockets + Claude Sonnet 4.5**.

> Reads the order. Feels the mood. Knows when to call a human.

---

## 1. Folder structure

```
/app
├── backend/
│   ├── server.py                  # FastAPI entrypoint, route registration, startup hooks
│   ├── requirements.txt
│   ├── .env                       # MONGO_URL, DB_NAME, JWT_SECRET, ADMIN_*, EMERGENT_LLM_KEY
│   └── app/
│       ├── db.py                  # Motor client, indexes, admin & demo seed
│       ├── models/schemas.py      # Pydantic models (User, Conv, Msg, Ticket, Stats)
│       ├── utils/
│       │   ├── security.py        # bcrypt + PyJWT
│       │   └── deps.py            # get_current_user / get_current_user_ws / require_admin
│       ├── services/
│       │   ├── ai.py              # Claude Sonnet 4.5: classify() + reply() + parse_action()
│       │   └── chat.py            # Conversation orchestration, escalation, ticketing
│       └── routes/
│           ├── auth.py            # /api/auth/{register,login,me}
│           ├── chat.py            # /api/chat/conversations[, /messages]
│           ├── tickets.py         # /api/tickets (CRUD + filters)
│           ├── admin.py           # /api/admin/{stats,conversations,takeover,reply}
│           └── ws.py              # WebSocket endpoints (chat + admin live feed)
└── frontend/
    ├── public/helpdesk-widget.js  # Drop-in <script> embeddable widget
    └── src/
        ├── App.js                 # Router + AuthProvider
        ├── index.css              # Editorial design system (Fraunces / Geist / JetBrains Mono)
        ├── lib/api.js             # Axios client + token interceptor
        ├── context/AuthContext.js # Login/register/logout, JWT in localStorage
        ├── components/
        │   ├── Navbar.jsx
        │   └── ChatPanel.jsx      # Shared real-time chat UI (WS) — used by customer & admin
        └── pages/
            ├── Landing.jsx        # Marketing page
            ├── Login.jsx / Register.jsx
            ├── CustomerChat.jsx   # Sidebar + active chat
            └── AdminDashboard.jsx # KPIs + conv list + tickets + take-over
```

---

## 2. Database schema (MongoDB)

| Collection            | Purpose                              | Key fields |
| --------------------- | ------------------------------------ | --- |
| `users`               | auth identities                      | `_id (uuid)`, `email (unique)`, `password_hash`, `name`, `role` |
| `conversations`       | chat sessions                        | `_id`, `user_id`, `title`, `status` (bot/human/closed), `last_intent`, `last_sentiment`, `escalated`, `ticket_id`, `unread_admin` |
| `messages`            | every turn                           | `_id`, `conversation_id`, `role` (user/assistant/agent/system), `text`, `intent`, `sentiment`, `created_at` |
| `tickets`             | escalations / complaints             | `_id (TCK-…)`, `user_id`, `conversation_id`, `subject`, `description`, `category`, `priority`, `status`, `sentiment` |
| `orders` (seed/demo)  | customer order data the bot reads    | `_id`, `user_id`, `status`, `total`, `tracking_url`, `estimated_delivery` |
| `faqs`                | policy / FAQ corpus injected as context | `question`, `answer` |

Indexes (created on startup): `users.email (unique)`, `conversations.user_id+updated_at`, `messages.conversation_id+created_at`, `tickets.status+priority+created_at`, `faqs` text index.

---

## 3. API flow

### Customer chat (happy path)
1. `POST /api/auth/login` → JWT (7-day TTL).
2. `POST /api/chat/conversations` → creates conv + greeting message.
3. Frontend opens `WS /api/ws/chat/{cid}?token=…` — receives a `connected` event.
4. User types → frontend sends `{  "text ":  "... " }` over WS.
5. **Backend pipeline (per turn):**
   - `ai.classify(text)` → `{intent, sentiment, priority}` (Claude, fast structured pre-pass).
   - persist user message.
   - `_gather_context(user)` → recent orders + FAQs.
   - `ai.reply(...)` → Claude Sonnet 4.5 with system prompt + context + replayed history.
   - `parse_action()` → detects `[[ESCALATE]]` / `[[RESOLVED]]` markers.
   - persist assistant message; broadcast on WS to all subscribers (customer + admin viewer).
   - **Escalation rule**: `parsed.escalate OR sentiment=='angry' OR priority=='urgent' OR intent=='ESCALATE'` → create `tickets` doc, set `conversations.status='human'`, post system notice, fire `escalation` event to admin WS.

### Admin live console
1. `GET /api/admin/stats` → KPI cards.
2. `WS /api/ws/admin?token=…` → on every new message / escalation, refreshes the dashboard.
3. `POST /api/admin/conversations/{cid}/takeover` → flips status to `human`, posts system notice; the same WS now lets the agent reply via the shared `ChatPanel`.

---

## 4. Admin dashboard

- **6 KPI cards**: Active chats · Open tickets · Urgent · Escalations 24h · Avg sentiment (0..1) · Bot resolution rate (%).
- **Conversations tab**: live-updating list, sentiment dot, unread badge, click → live transcript +  "Take over chat " button + agent reply box.
- **Tickets tab**: priority-sorted (urgent → low), inline status select (open / in_progress / resolved / closed).

---

## 5. Security best practices implemented

- **JWT** (HS256, 7-day TTL) signed with a long random `JWT_SECRET`.
- **bcrypt** password hashing (12 rounds via gensalt default).
- **Role-based access** (`require_admin` dependency).
- **No secret keys in frontend**: only `EMERGENT_LLM_KEY` lives in backend `.env`.
- **WebSocket auth**: token via query string, validated on connect, sockets closed with 4401/4403/4404 on failure.
- **Role check on chat WS**: only the conversation owner *or* staff can subscribe.
- **CORS**: configurable via `CORS_ORIGINS`; locked down per environment in production.
- **Pydantic input validation** on every endpoint (rejects malformed JSON automatically).

### To harden further before launch
- Move JWT to httpOnly cookies + add CSRF tokens.
- Rate-limit `/api/auth/login` (5 attempts / 15 min per IP+email).
- Add Redis for WS pub/sub if running > 1 backend instance.
- Add a `webhook_events` audit collection.

---

## 6. Production optimization tips

1. **LLM cost**: cache the `classify()` JSON for identical short messages (Redis, TTL 24h) — most  "track my order " type queries repeat.
2. **Stream tokens**: the `emergentintegrations` lib currently returns the full reply; swap to a streaming variant in `ai.reply` to push chunks over WS (UX win on long replies).
3. **History compaction**: after every 20 turns, summarize older history with a cheap model and inject the summary as system context — keeps prompt size flat.
4. **Vector FAQ retrieval**: replace the  "inject all FAQs " approach with embeddings + top-3 retrieval (Mongo Atlas Vector Search) once your KB grows past 30 docs.
5. **Background ticket priority bump**: a cron that re-scores open tickets every hour using sentiment-of-latest-message — auto-promotes silent escalations.

---

## 7. Deployment guide

### One-command (Emergent platform)
- Click **Deploy** in the chat input. The `/app` template ships supervisor + nginx + Mongo.

### Self-host (Docker outline)
```yaml
services:
  mongo: { image: mongo:7, volumes: [mongo_data:/data/db] }
  api:
    build: ./backend
    environment:
      MONGO_URL: mongodb://mongo:27017
      DB_NAME: helpdesk
      JWT_SECRET: <64-char-hex>
      ADMIN_EMAIL: ...
      ADMIN_PASSWORD: ...
      EMERGENT_LLM_KEY: ...
    ports: [ "8001:8001 "]
  web:
    build: ./frontend
    environment:
      REACT_APP_BACKEND_URL: https://api.your-domain.com
    ports: [ "3000:3000 "]
```

### Embedding into your e-commerce site
Drop into any page:
```html
<script src= "https://YOUR-HELPDESK-HOST/helpdesk-widget.js "
        data-host= "https://YOUR-HELPDESK-HOST "
        data-token= "<JWT minted server-side after your own login> "
        defer></script>
```
The widget renders a floating bubble; clicking opens the chat in an iframe with the user already authenticated.

---

## 8. Future scalability roadmap

| Priority | Feature |
|---|---|
| P0 | Token streaming over WebSocket (true typewriter UX) |
| P0 | Redis pub/sub adapter for multi-instance WS |
| P1 | Vector retrieval over FAQ + product catalog (Atlas Search) |
| P1 | Multilingual support (auto-detect + per-locale prompts) |
| P1 | Voice channel (WebRTC + Whisper-1) |
| P2 | Slack / WhatsApp / Email connectors (one inbox) |
| P2 | Auto-suggest replies for human agents |
| P2 | CSAT survey after `[[RESOLVED]]` |

---

## 9. Quick-start for testing

```bash
# Login as customer
curl -X POST $API/auth/login -H 'Content-Type: application/json'  
  -d '{ "email ": "demo@shopper.com ", "password ": "Demo@12345 "}'

# Try an order query — bot will quote real ORD-1042 status
# Try an angry payment complaint — bot will auto-escalate and create a ticket
```

Built with Claude Sonnet 4.5 via Emergent's universal LLM key.
"