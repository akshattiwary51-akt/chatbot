import uuid
from datetime import datetime, timezone
from typing import List, Optional

from db import get_db
from services import ai


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def get_or_create_conversation(
    user: dict,
    conversation_id: Optional[str] = None,
) -> dict:
    db = get_db()

    if conversation_id:
        conv = await db.conversations.find_one({
            "_id": conversation_id,
            "user_id": user["id"],
        })
        if conv:
            return conv

    conv_id = str(uuid.uuid4())
    now = _now_iso()

    doc = {
        "_id": conv_id,
        "user_id": user["id"],
        "user_name": user["name"],
        "user_email": user["email"],
        "title": "New conversation",
        "status": "bot",
        "last_intent": None,
        "last_sentiment": None,
        "escalated": False,
        "ticket_id": None,
        "created_at": now,
        "updated_at": now,
        "unread_admin": 0,
    }

    await db.conversations.insert_one(doc)

    greet = (
        f"Hi {user['name'].split()[0]} 👋 I'm HelpDesk AI. "
        "I can help with orders, refunds, returns, shipping, payments, or account issues. "
        "What can I help you with today?"
    )

    await save_message(conv_id, "assistant", greet)

    return doc


async def list_conversations(user_id: str) -> List[dict]:
    db = get_db()
    return await db.conversations.find({
        "user_id": user_id,
    }).sort("updated_at", -1).to_list(200)


async def list_messages(conversation_id: str, limit: int = 200) -> List[dict]:
    db = get_db()
    return await db.messages.find({
        "conversation_id": conversation_id,
    }).sort("created_at", 1).to_list(limit)


async def save_message(
    conversation_id: str,
    role: str,
    text: str,
    intent: Optional[str] = None,
    sentiment: Optional[str] = None,
) -> dict:
    db = get_db()

    msg = {
        "_id": str(uuid.uuid4()),
        "conversation_id": conversation_id,
        "role": role,
        "text": text,
        "intent": intent,
        "sentiment": sentiment,
        "created_at": _now_iso(),
    }

    await db.messages.insert_one(msg)

    set_update = {
        "updated_at": msg["created_at"],
    }

    if intent:
        set_update["last_intent"] = intent

    if sentiment:
        set_update["last_sentiment"] = sentiment

    update_op = {
        "$set": set_update,
    }

    if role == "user":
        update_op["$inc"] = {
            "unread_admin": 1,
        }

    await db.conversations.update_one(
        {"_id": conversation_id},
        update_op,
    )

    return msg


async def _gather_context(user: dict) -> dict:
    db = get_db()

    orders = await db.orders.find(
        {"user_id": user["id"]},
        {
            "_id": 1,
            "status": 1,
            "total": 1,
            "items": 1,
            "tracking_url": 1,
            "estimated_delivery": 1,
            "delivered_at": 1,
        },
    ).sort("created_at", -1).to_list(10)

    faqs = await db.faqs.find(
        {},
        {
            "_id": 0,
            "question": 1,
            "answer": 1,
        },
    ).to_list(20)

    return {
        "orders": orders,
        "faqs": faqs,
    }


async def handle_user_message(user: dict, conversation_id: str, text: str) -> dict:
    """Full pipeline: classify -> save user msg -> call LLM -> save assistant msg -> maybe escalate."""
    db = get_db()

    cls = await ai.classify(text)
    intent = cls["intent"]
    sentiment = cls["sentiment"]
    priority = cls["priority"]

    user_msg = await save_message(
        conversation_id,
        "user",
        text,
        intent=intent,
        sentiment=sentiment,
    )

    ctx = await _gather_context(user)
    history = await list_messages(conversation_id)

    history_for_ai = [
        {
            "role": m["role"],
            "text": m["text"],
        }
        for m in history
        if m["role"] == "user"
    ][:-1]

    conv = await db.conversations.find_one({"_id": conversation_id})

    if conv and conv.get("status") == "human":
        return {
            "user_message": user_msg,
            "assistant_message": None,
            "escalated": True,
            "intent": intent,
            "sentiment": sentiment,
            "priority": priority,
        }

    raw = await ai.reply(
        session_id=conversation_id,
        user=user,
        history=history_for_ai,
        user_text=text,
        orders=ctx["orders"],
        faqs=ctx["faqs"],
    )

    parsed = ai.parse_action(raw)

    assistant_msg = await save_message(
        conversation_id,
        "assistant",
        parsed["text"],
        intent=intent,
        sentiment=sentiment,
    )

    must_escalate = (
        parsed["escalate"]
        or sentiment == "angry"
        or priority == "urgent"
        or intent == "ESCALATE"
    )

    ticket_id = None

    if must_escalate and conv and not conv.get("escalated"):
        ticket_id = await create_ticket_from_conversation(
            user,
            conversation_id,
            intent,
            sentiment,
            priority,
            text,
        )

        await db.conversations.update_one(
            {"_id": conversation_id},
            {
                "$set": {
                    "escalated": True,
                    "ticket_id": ticket_id,
                    "status": "human",
                },
            },
        )

        notice = (
            "I've alerted a human specialist and created a ticket for you. "
            "They'll take over this chat shortly."
        )

        await save_message(conversation_id, "system", notice)

    if parsed["resolved"]:
        await db.conversations.update_one(
            {"_id": conversation_id},
            {"$set": {"status": "closed"}},
        )

    if conv and conv.get("title") == "New conversation":
        title = f"{text[:60]}..." if len(text) > 60 else text

        await db.conversations.update_one(
            {"_id": conversation_id},
            {"$set": {"title": title}},
        )

    return {
        "user_message": user_msg,
        "assistant_message": assistant_msg,
        "escalated": must_escalate,
        "ticket_id": ticket_id,
        "intent": intent,
        "sentiment": sentiment,
        "priority": priority,
    }


async def create_ticket_from_conversation(
    user: dict,
    conversation_id: str,
    intent: str,
    sentiment: str,
    priority: str,
    last_user_text: str,
) -> str:
    db = get_db()

    tid = "TCK-" + uuid.uuid4().hex[:8].upper()
    now = _now_iso()

    doc = {
        "_id": tid,
        "user_id": user["id"],
        "user_name": user["name"],
        "user_email": user["email"],
        "conversation_id": conversation_id,
        "subject": f"[{intent}] " + (
            f"{last_user_text[:80]}..." if len(last_user_text) > 80 else last_user_text
        ),
        "description": last_user_text,
        "category": intent,
        "priority": priority if priority != "low" else "medium",
        "status": "open",
        "sentiment": sentiment,
        "assigned_to": None,
        "created_at": now,
        "updated_at": now,
    }

    await db.tickets.insert_one(doc)

    return tid
