import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends
from db import get_db
from models.schemas import UserRegister, UserLogin, UserPublic, AuthResponse
from utils.security import hash_password, verify_password, create_access_token
from utils.debs import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


def _to_public(u: dict) -> UserPublic:
    return UserPublic(
        id=u["_id"] if "_id" in u else u["id"],
        email=u["email"],
        name=u["name"],
        role=u["role"],
        created_at=datetime.fromisoformat(u["created_at"]) if isinstance(u["created_at"], str) else u["created_at"],
    )


@router.post("/register", response_model=AuthResponse)
async def register(payload: UserRegister):
    db = get_db()
    email = payload.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=400, detail="Email already registered")
    user_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()
    doc = {
        "_id": user_id,
        "email": email,
        "name": payload.name.strip(),
        "password_hash": hash_password(payload.password),
        "role": "customer",
        "created_at": now_iso,
    }
    await db.users.insert_one(doc)
    token = create_access_token(user_id, email, "customer")
    return AuthResponse(user=_to_public(doc), token=token)


@router.post("/login", response_model=AuthResponse)
async def login(payload: UserLogin):
    db = get_db()
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_access_token(user["_id"], user["email"], user["role"])
    return AuthResponse(user=_to_public(user), token=token)


@router.get("/me", response_model=UserPublic)
async def me(user: dict = Depends(get_current_user)):
    return _to_public({**user, "_id": user["id"]})
