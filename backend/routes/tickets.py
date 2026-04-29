from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional
from datetime import datetime, timezone
from utils.debs import get_current_user, require_admin
from db import get_db
from models.schemas import TicketCreate, TicketOut, TicketUpdate

router = APIRouter(prefix="/tickets", tags=["tickets"])


def _to_out(t: dict) -> dict:
    return {
        "id": t["_id"],
        "user_id": t["user_id"],
        "user_name": t["user_name"],
        "user_email": t["user_email"],
        "conversation_id": t.get("conversation_id"),
        "subject": t["subject"],
        "description": t["description"],
        "category": t["category"],
        "priority": t["priority"],
        "status": t["status"],
        "sentiment": t.get("sentiment"),
        "assigned_to": t.get("assigned_to"),
        "created_at": t["created_at"],
        "updated_at": t["updated_at"],
    }


@router.post("", response_model=TicketOut)
async def create_ticket(payload: TicketCreate, user: dict = Depends(get_current_user)):
    db = get_db()
    import uuid
    tid = "TCK-" + uuid.uuid4().hex[:8].upper()
    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "_id": tid,
        "user_id": user["id"],
        "user_name": user["name"],
        "user_email": user["email"],
        "conversation_id": payload.conversation_id,
        "subject": payload.subject,
        "description": payload.description,
        "category": payload.category,
        "priority": payload.priority,
        "status": "open",
        "sentiment": "neutral",
        "assigned_to": None,
        "created_at": now,
        "updated_at": now,
    }
    await db.tickets.insert_one(doc)
    return _to_out(doc)


@router.get("/mine", response_model=List[TicketOut])
async def my_tickets(user: dict = Depends(get_current_user)):
    db = get_db()
    tickets = await db.tickets.find({"user_id": user["id"]}).sort("created_at", -1).to_list(200)
    return [_to_out(t) for t in tickets]


@router.get("", response_model=List[TicketOut])
async def list_all_tickets(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    admin: dict = Depends(require_admin),
):
    db = get_db()
    q = {}
    if status:
        q["status"] = status
    if priority:
        q["priority"] = priority
    tickets = await db.tickets.find(q).sort([("priority", -1), ("created_at", -1)]).to_list(500)
    # simple priority ordering
    pri_order = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
    tickets.sort(key=lambda t: pri_order.get(t.get("priority", "low"), 3))
    return [_to_out(t) for t in tickets]


@router.patch("/{tid}", response_model=TicketOut)
async def update_ticket(tid: str, payload: TicketUpdate, admin: dict = Depends(require_admin)):
    db = get_db()
    update = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if not update:
        raise HTTPException(status_code=400, detail="Nothing to update")
    update["updated_at"] = datetime.now(timezone.utc).isoformat()
    result = await db.tickets.find_one_and_update(
        {"_id": tid}, {"$set": update}, return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return _to_out(result)