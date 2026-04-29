import asyncio
import json
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from utils.debs import get_current_user_ws
from services import chat as chat_svc
from db import get_db

router = APIRouter(tags=["ws"])

# In-process pub/sub registries
_chat_subs: Dict[str, Set[WebSocket]] = {}      # conversation_id -> sockets
_admin_subs: Set[WebSocket] = set()


async def _broadcast_chat(conversation_id: str, event: dict):
    dead = []
    for ws in _chat_subs.get(conversation_id, set()):
        try:
            await ws.send_json(event)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _chat_subs.get(conversation_id, set()).discard(ws)


async def _broadcast_admin(event: dict):
    dead = []
    for ws in list(_admin_subs):
        try:
            await ws.send_json(event)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _admin_subs.discard(ws)


@router.websocket("/ws/chat/{conversation_id}")
async def ws_chat(websocket: WebSocket, conversation_id: str, token: str = Query(...)):
    user = await get_current_user_ws(token)
    if not user:
        await websocket.close(code=4401)
        return
    db = get_db()
    conv = await db.conversations.find_one({"_id": conversation_id})
    if not conv:
        await websocket.close(code=4404)
        return
    is_owner = conv["user_id"] == user["id"]
    is_staff = user["role"] in ("admin", "agent")
    if not (is_owner or is_staff):
        await websocket.close(code=4403)
        return

    await websocket.accept()
    _chat_subs.setdefault(conversation_id, set()).add(websocket)
    try:
        await websocket.send_json({"type": "connected", "conversation_id": conversation_id})
        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "invalid json"})
                continue

            text = (payload.get("text") or "").strip()
            if not text:
                continue

            if is_owner:
                # broadcast typing indicator → other subscribers (admin viewer)
                await _broadcast_chat(conversation_id,
                                      {"type": "typing", "who": "user"})
                # full pipeline
                result = await chat_svc.handle_user_message(user, conversation_id, text)
                # user message event
                await _broadcast_chat(conversation_id, {
                    "type": "message",
                    "message": {**result["user_message"], "id": result["user_message"]["_id"]},
                })
                # assistant message event (if bot replied)
                if result["assistant_message"]:
                    await _broadcast_chat(conversation_id, {
                        "type": "message",
                        "message": {**result["assistant_message"], "id": result["assistant_message"]["_id"]},
                        "intent": result["intent"],
                        "sentiment": result["sentiment"],
                    })
                if result["escalated"]:
                    await _broadcast_chat(conversation_id, {
                        "type": "escalated", "ticket_id": result.get("ticket_id"),
                    })
                    await _broadcast_admin({
                        "type": "escalation", "conversation_id": conversation_id,
                        "ticket_id": result.get("ticket_id"),
                        "user_name": user["name"], "sentiment": result["sentiment"],
                    })
                await _broadcast_admin({
                    "type": "new_message", "conversation_id": conversation_id,
                    "sentiment": result["sentiment"], "intent": result["intent"],
                })

            elif is_staff:
                # agent reply
                from services.chat import save_message
                msg = await save_message(conversation_id, "agent", text)
                await db.conversations.update_one({"_id": conversation_id},
                                                  {"$set": {"unread_admin": 0, "status": "human"}})
                await _broadcast_chat(conversation_id, {
                    "type": "message",
                    "message": {**msg, "id": msg["_id"]},
                })

    except WebSocketDisconnect:
        pass
    finally:
        _chat_subs.get(conversation_id, set()).discard(websocket)


@router.websocket("/ws/admin")
async def ws_admin(websocket: WebSocket, token: str = Query(...)):
    user = await get_current_user_ws(token)
    if not user or user["role"] not in ("admin", "agent"):
        await websocket.close(code=4403)
        return
    await websocket.accept()
    _admin_subs.add(websocket)
    try:
        await websocket.send_json({"type": "connected"})
        while True:
            # keep-alive: just consume any pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        _admin_subs.discard(websocket)