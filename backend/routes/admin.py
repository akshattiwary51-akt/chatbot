"""Admin endpoints: stats, conversations, and handover."""
from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timezone, timedelta
from typing import List
from utils.debs import require_admin
from db import get_db
from models.schemas import AdminStats, ConversationOut, MessageIn

router = APIRouter(prefix="/admin", tags=["admin"])

SENTIMENT_SCORE = {"positive": 1.0, "neutral": 0.6, "negative": 0.3, "angry": 0.0}


@router.get("/stats", response_model=AdminStats)
async def stats(admin: dict = Depends(require_admin)):
    db = get_db()
    today_iso = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()

    active_chats = await db.conversations.count_documents({"status": {"$in": ["bot", "human"]}})
    open_tickets = await db.tickets.count_documents({"status": {"$in": ["open", "in_progress"]}})
    urgent_tickets = await db.tickets.count_documents({"priority": "urgent", "status": {"$ne": "closed"}})
    escalations_today = await db.conversations.count_documents({
        "escalated": True,
        "updated_at": {"$gte": today_iso},
    })
    total_messages_today = await db.messages.count_documents({"created_at": {"$gte": today_iso}})

    # avg sentiment over last 100 user msgs
    recent = await db.messages.find(
        {"role": "user", "sentiment": {"$ne": None}}, {"sentiment": 1}
    ).sort("created_at", -1).to_list(100)
    if recent:
        avg = sum(SENTIMENT_SCORE.get(m.get("sentiment", "neutral"), 0.6) for m in recent) / len(recent)
    else:
        avg = 0.6

    total_convs = await db.conversations.count_documents({})
    escalated = await db.conversations.count_documents({"escalated": True})
    bot_resolution_rate = ((total_convs - escalated) / total_convs * 100) if total_convs else 100.0

    return AdminStats(
        active_chats=active_chats, open_tickets=open_tickets,
        urgent_tickets=urgent_tickets, escalations_today=escalations_today,
        avg_sentiment_score=round(avg, 2),
        total_messages_today=total_messages_today,
        bot_resolution_rate=round(bot_resolution_rate, 1),
    )


@router.get("/conversations", response_model=List[ConversationOut])
async def all_conversations(admin: dict = Depends(require_admin)):
    db = get_db()
    convs = await db.conversations.find({}).sort("updated_at", -1).to_list(300)
    out = []
    for c in convs:
        out.append({
            "id": c["_id"],
            "user_id": c["user_id"],
            "user_name": c["user_name"],
            "title": c.get("title", ""),
            "status": c.get("status", "bot"),
            "last_intent": c.get("last_intent"),
            "last_sentiment": c.get("last_sentiment"),
            "escalated": c.get("escalated", False),
            "ticket_id": c.get("ticket_id"),
            "created_at": c["created_at"],
            "updated_at": c["updated_at"],
            "unread_admin": c.get("unread_admin", 0),
        })
    return out


@router.post("/conversations/{cid}/takeover")
async def take_over(cid: str, admin: dict = Depends(require_admin)):
    db = get_db()
    conv = await db.conversations.find_one({"_id": cid})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.conversations.update_one(
        {"_id": cid},
        {"$set": {"status": "human", "escalated": True, "assigned_to": admin["id"], "unread_admin": 0}},
    )
    notice = f"Agent {admin['name']} has joined the chat and will assist you from here."
    from services.chat import save_message
    await save_message(cid, "system", notice)
    return {"ok": True}


@router.post("/conversations/{cid}/reply")
async def admin_reply(cid: str, payload: MessageIn, admin: dict = Depends(require_admin)):
    db = get_db()
    conv = await db.conversations.find_one({"_id": cid})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    from services.chat import save_message
    msg = await save_message(cid, "agent", payload.text)
    await db.conversations.update_one({"_id": cid}, {"$set": {"unread_admin": 0}})
    return {
        "id": msg["_id"],
        "conversation_id": cid,
        "role": "agent",
        "text": payload.text,
        "intent": None,
        "sentiment": None,
        "created_at": msg["created_at"],
    }
