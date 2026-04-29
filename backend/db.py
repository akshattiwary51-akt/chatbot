import os
import uuid
from datetime import datetime, timezone
from typing import Optional

import certifi
from motor.motor_asyncio import AsyncIOMotorClient

from utils.security import hash_password, verify_password


_client: Optional[AsyncIOMotorClient] = None
_db = None


def init_db(mongo_url: Optional[str] = None):
    global _client, _db

    mongo_url = mongo_url or os.environ["MONGO_URL"]
    db_name = os.environ["DB_NAME"]

    client_kwargs = {
        "serverSelectionTimeoutMS": int(os.environ.get("MONGO_SERVER_SELECTION_TIMEOUT_MS", "30000")),
        "connectTimeoutMS": int(os.environ.get("MONGO_CONNECT_TIMEOUT_MS", "20000")),
        "socketTimeoutMS": int(os.environ.get("MONGO_SOCKET_TIMEOUT_MS", "20000")),
    }
    # Atlas/SRV connections can fail TLS handshake on some Windows setups unless CA file is explicit.
    if mongo_url.startswith("mongodb+srv://") and "tlsCAFile=" not in mongo_url:
        client_kwargs["tlsCAFile"] = certifi.where()

    _client = AsyncIOMotorClient(mongo_url, **client_kwargs)
    _db = _client[db_name]

    return _db


def get_db():
    return _db


async def shutdown_db():
    if _client:
        _client.close()


async def ensure_indexes():
    db = get_db()

    await db.users.create_index("email", unique=True)
    await db.conversations.create_index([("user_id", 1), ("updated_at", -1)])
    await db.conversations.create_index([("status", 1), ("updated_at", -1)])
    await db.messages.create_index([("conversation_id", 1), ("created_at", 1)])
    await db.tickets.create_index([("status", 1), ("priority", 1), ("created_at", -1)])
    await db.tickets.create_index("user_id")
    await db.faqs.create_index([("question", "text"), ("answer", "text")])


async def seed_admin():
    db = get_db()

    email = os.environ.get("ADMIN_EMAIL", "admin@helpdesk.ai").lower()
    password = os.environ.get("ADMIN_PASSWORD", "Admin@12345")

    existing = await db.users.find_one({"email": email})
    now = datetime.now(timezone.utc).isoformat()

    if not existing:
        await db.users.insert_one({
            "_id": str(uuid.uuid4()),
            "email": email,
            "password_hash": hash_password(password),
            "name": "Admin",
            "role": "admin",
            "created_at": now,
        })
    elif not verify_password(password, existing["password_hash"]):
        await db.users.update_one(
            {"email": email},
            {"$set": {"password_hash": hash_password(password)}},
        )

    customer_email = "demo@shopper.com"

    if not await db.users.find_one({"email": customer_email}):
        await db.users.insert_one({
            "_id": str(uuid.uuid4()),
            "email": customer_email,
            "password_hash": hash_password("Demo@12345"),
            "name": "Demo Shopper",
            "role": "customer",
            "created_at": now,
        })


async def seed_demo_data():
    """Seed a sample order and a few FAQs so the bot has concrete context."""
    db = get_db()

    if await db.faqs.count_documents({}) == 0:
        await db.faqs.insert_many([
            {
                "_id": str(uuid.uuid4()),
                "question": "What is the return window?",
                "answer": (
                    "We offer a 30-day return window from the date of delivery on most items. "
                    "Final-sale items are not returnable."
                ),
            },
            {
                "_id": str(uuid.uuid4()),
                "question": "How long does shipping take?",
                "answer": (
                    "Standard shipping takes 3-5 business days within India. "
                    "Express shipping (INR 199 extra) takes 1-2 business days."
                ),
            },
            {
                "_id": str(uuid.uuid4()),
                "question": "What payment methods do you accept?",
                "answer": (
                    "We accept UPI, all major credit/debit cards, net banking, Razorpay, "
                    "Stripe, and Cash on Delivery for orders under INR 10,000."
                ),
            },
            {
                "_id": str(uuid.uuid4()),
                "question": "How do I track my order?",
                "answer": (
                    "Once shipped, you'll receive an SMS and email with a tracking link. "
                    "You can also check your order status in My Orders."
                ),
            },
            {
                "_id": str(uuid.uuid4()),
                "question": "How do I cancel an order?",
                "answer": (
                    "You can cancel any Pending or Processing order from My Orders. "
                    "Once shipped, cancellation is not possible; use the return flow instead."
                ),
            },
        ])

    demo = await db.users.find_one({"email": "demo@shopper.com"})

    if demo and await db.orders.count_documents({"user_id": demo["_id"]}) == 0:
        now_iso = datetime.now(timezone.utc).isoformat()

        await db.orders.insert_many([
            {
                "_id": "ORD-1042",
                "user_id": demo["_id"],
                "status": "shipped",
                "total": 2499.0,
                "items": [
                    {
                        "name": "Wireless Headphones",
                        "qty": 1,
                        "price": 2499,
                    },
                ],
                "tracking_url": "https://example-shipping.com/track/IN9X42",
                "estimated_delivery": "2026-01-12",
                "created_at": now_iso,
            },
            {
                "_id": "ORD-1078",
                "user_id": demo["_id"],
                "status": "delivered",
                "total": 899.0,
                "items": [
                    {
                        "name": "Cotton T-Shirt",
                        "qty": 2,
                        "price": 449,
                    },
                ],
                "delivered_at": "2026-01-04",
                "created_at": now_iso,
            },
        ])
