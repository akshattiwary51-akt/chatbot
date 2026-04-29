from fastapi import APIRouter, Depends, HTTPException
from typing import List
from utils.debs import get_current_user
from services import chat as chat_svc
from models.schemas import ConversationOut, MessageOut, MessageIn

router = APIRouter(prefix="/chat", tags=["chat"])


def _conv_to_out(c: dict) -> dict:
    return {
        "id": c["_id"],
        "user_id": c["user_id"],
        "user_name": c["user_name"],
        "title": c.get("title", "New conversation"),
        "status": c.get("status", "bot"),
        "last_intent": c.get("last_intent"),
        "last_sentiment": c.get("last_sentiment"),
        "escalated": c.get("escalated", False),
        "ticket_id": c.get("ticket_id"),
        "created_at": c["created_at"],
        "updated_at": c["updated_at"],
        "unread_admin": c.get("unread_admin", 0),
    }


def _msg_to_out(m: dict) -> dict:
    return {
        "id": m["_id"],
        "conversation_id": m["conversation_id"],
        "role": m["role"],
        "text": m["text"],
        "intent": m.get("intent"),
        "sentiment": m.get("sentiment"),
        "created_at": m["created_at"],
    }


@router.get("/conversations", response_model=List[ConversationOut])
async def my_conversations(user: dict = Depends(get_current_user)):
    convs = await chat_svc.list_conversations(user["id"])
    return [_conv_to_out(c) for c in convs]


@router.post("/conversations", response_model=ConversationOut)
async def start_conversation(user: dict = Depends(get_current_user)):
    conv = await chat_svc.get_or_create_conversation(user)
    return _conv_to_out(conv)


@router.get("/conversations/{cid}/messages", response_model=List[MessageOut])
async def get_messages(cid: str, user: dict = Depends(get_current_user)):
    from db import get_db
    db = get_db()
    conv = await db.conversations.find_one({"_id": cid})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conv["user_id"] != user["id"] and user["role"] not in ("admin", "agent"):
        raise HTTPException(status_code=403, detail="Forbidden")
    msgs = await chat_svc.list_messages(cid)
    return [_msg_to_out(m) for m in msgs]


@router.post("/conversations/{cid}/messages")
async def send_message(cid: str, payload: MessageIn, user: dict = Depends(get_current_user)):
    from db import get_db
    db = get_db()
    conv = await db.conversations.find_one({"_id": cid})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conv["user_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Forbidden")
    result = await chat_svc.handle_user_message(user, cid, payload.text)
    return {
        "user_message": _msg_to_out(result["user_message"]),
        "assistant_message": _msg_to_out(result["assistant_message"]) if result["assistant_message"] else None,
        "escalated": result["escalated"],
        "ticket_id": result.get("ticket_id"),
        "intent": result["intent"],
        "sentiment": result["sentiment"],
        "priority": result["priority"],
    }