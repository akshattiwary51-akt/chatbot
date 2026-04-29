from datetime import datetime, timezone
from typing import Optional, List, Literal
from pydantic import BaseModel, EmailStr, Field
import uuid


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uid() -> str:
    return str(uuid.uuid4())


# ---------- AUTH ----------
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    name: str = Field(min_length=1, max_length=80)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    name: str
    role: Literal["customer", "agent", "admin"]
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserPublic
    token: str


# ---------- CHAT ----------
Sentiment = Literal[ "positive ",  "neutral ",  "negative ",  "angry "]
Intent = Literal[
     "ORDER_STATUS ",  "REFUND ",  "RETURN ",  "SHIPPING ",  "PAYMENT ",
     "PRODUCT ",  "ACCOUNT ",  "FAQ ",  "COMPLAINT ",  "ESCALATE ",  "OTHER ",
]
Priority = Literal[ "low ",  "medium ",  "high ",  "urgent "]
TicketStatus = Literal[ "open ",  "in_progress ",  "resolved ",  "closed "]


class ConversationOut(BaseModel):
    id: str
    user_id: str
    user_name: str
    title: str
    status: Literal[ "bot ",  "human ",  "closed "]
    last_intent: Optional[Intent] = None
    last_sentiment: Optional[Sentiment] = None
    escalated: bool = False
    ticket_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    unread_admin: int = 0


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    role: Literal[ "user ",  "assistant ",  "agent ",  "system "]
    text: str
    intent: Optional[Intent] = None
    sentiment: Optional[Sentiment] = None
    created_at: datetime


# ---------- TICKETS ----------
class TicketCreate(BaseModel):
    conversation_id: str
    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=4000)
    priority: Priority =  "medium "
    category: Intent =  "COMPLAINT "


class TicketOut(BaseModel):
    id: str
    user_id: str
    user_name: str
    user_email: str
    conversation_id: Optional[str]
    subject: str
    description: str
    category: Intent
    priority: Priority
    status: TicketStatus
    sentiment: Optional[Sentiment] = None
    assigned_to: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class TicketUpdate(BaseModel):
    status: Optional[TicketStatus] = None
    priority: Optional[Priority] = None
    assigned_to: Optional[str] = None


# ---------- ADMIN STATS ----------
class AdminStats(BaseModel):
    active_chats: int
    open_tickets: int
    urgent_tickets: int
    escalations_today: int
    avg_sentiment_score: float  # 0..1
    total_messages_today: int
    bot_resolution_rate: float  # %