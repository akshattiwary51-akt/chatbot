"""FastAPI dependencies for authentication."""

from typing import Optional

from fastapi import Depends, Header, HTTPException

from db import get_db
from utils.security import decode_token


async def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization[7:]
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    db = get_db()
    user = await db.users.find_one({"_id": payload["sub"]}, {"password_hash": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    user["id"] = user.pop("_id")
    return user


async def get_current_user_ws(token: str) -> Optional[dict]:
    """Auth helper for WebSocket connections (token via query param)."""
    payload = decode_token(token)
    if not payload:
        return None
    db = get_db()
    user = await db.users.find_one({"_id": payload["sub"]}, {"password_hash": 0})
    if not user:
        return None
    user["id"] = user.pop("_id")
    return user


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") not in ("admin", "agent"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return user