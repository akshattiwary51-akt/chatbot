"# HelpDesk·ai — Test Credentials

## Admin
- Email: `admin@helpdesk.ai`
- Password: `Admin@12345`
- Role: `admin`

## Demo Customer
- Email: `demo@shopper.com`
- Password: `Demo@12345`
- Role: `customer`
- Pre-seeded orders: `ORD-1042` (shipped), `ORD-1078` (delivered)

## Endpoints
- POST `/api/auth/register` — public
- POST `/api/auth/login` — public
- GET  `/api/auth/me` — bearer
- POST `/api/chat/conversations` — bearer (customer)
- GET  `/api/chat/conversations` — bearer
- GET  `/api/chat/conversations/{id}/messages` — bearer
- POST `/api/chat/conversations/{id}/messages` — bearer
- GET  `/api/admin/stats` — admin
- GET  `/api/admin/conversations` — admin
- POST `/api/admin/conversations/{id}/takeover` — admin
- POST `/api/admin/conversations/{id}/reply` — admin
- GET  `/api/tickets` — admin (list all)
- GET  `/api/tickets/mine` — bearer
- POST `/api/tickets` — bearer (manual create)
- PATCH `/api/tickets/{id}` — admin
- WS `/api/ws/chat/{conversation_id}?token=<JWT>`
- WS `/api/ws/admin?token=<JWT>`
"