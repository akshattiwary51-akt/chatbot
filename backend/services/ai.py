import os
import json
import re
from typing import List, Dict

try:
    from emergentintegrations.llm.chat import LlmChat, UserMessage
except Exception:  # Optional dependency in local/dev environments
    LlmChat = None

    class UserMessage:  # Minimal compatibility shim
        def __init__(self, text: str):
            self.text = text


PROVIDER = os.environ.get("LLM_PROVIDER", "anthropic")
MODEL = os.environ.get("LLM_MODEL", "claude-sonnet-4-5-20250929")
API_KEY = os.environ.get("EMERGENT_LLM_KEY", "")

SYSTEM_PROMPT = (
    "You are HelpDesk AI, a customer support assistant for an e-commerce store. "
    "Use the CONTEXT to understand the customer's recent orders and store policies. "
    "Answer their questions and help resolve their issues. "
    "Be concise, helpful, and polite. "
    "If you detect an urgent issue or angry sentiment, escalate to a human with [[ESCALATE]]. "
    "If you resolve the customer's issue, mark it with [[RESOLVED]]. "
)


def _build_context(user: dict, orders: List[dict], faqs: List[dict]) -> str:
    parts = [
        f"CUSTOMER: name={user.get('name')}, email={user.get('email')}, id={user.get('id')}"
    ]

    if orders:
        parts.append("RECENT_ORDERS:")

        for order in orders[:5]:
            line = (
                f"- {order['_id']} | "
                f"status={order.get('status')} | "
                f"total=₹{order.get('total')}"
            )

            if order.get("estimated_delivery"):
                line += f" | ETA={order['estimated_delivery']}"

            if order.get("tracking_url"):
                line += f" | tracking={order['tracking_url']}"

            parts.append(line)
    else:
        parts.append("RECENT_ORDERS: (none)")

    if faqs:
        parts.append("\nSTORE_POLICIES_AND_FAQ:")

        for faq in faqs[:8]:
            parts.append(f"Q: {faq['question']}\nA: {faq['answer']}")

    return "\n".join(parts)


async def classify(text: str) -> Dict:
    """Single short call that returns intent, sentiment, and priority as JSON."""
    if LlmChat is None or not API_KEY:
        t = (text or "").lower()
        intent = "OTHER"
        if any(x in t for x in ["refund", "money back"]):
            intent = "REFUND"
        elif any(x in t for x in ["return", "replace"]):
            intent = "RETURN"
        elif any(x in t for x in ["track", "where is my order", "delivery"]):
            intent = "ORDER_STATUS"
        elif any(x in t for x in ["payment", "upi", "card", "failed"]):
            intent = "PAYMENT"
        elif any(x in t for x in ["agent", "human", "escalate", "complaint"]):
            intent = "ESCALATE"

        sentiment = "angry" if any(x in t for x in ["angry", "worst", "hate", "frustrat"]) else "neutral"
        priority = "urgent" if intent == "ESCALATE" or sentiment == "angry" else "low"
        return {"intent": intent, "sentiment": sentiment, "priority": priority}

    chat = LlmChat(
        api_key=API_KEY,
        session_id=f"classify-{abs(hash(text)) % 10**9}",
        system_message=(
            "You are a strict JSON classifier for an e-commerce support chat. "
            "Return ONLY a compact JSON object. No prose, no code fences."
        ),
    ).with_model(PROVIDER, MODEL)

    prompt = (
        "Classify the user message and return JSON with keys:\n"
        "intent: one of [ORDER_STATUS, REFUND, RETURN, SHIPPING, PAYMENT, PRODUCT, ACCOUNT, FAQ, COMPLAINT, ESCALATE, OTHER]\n"
        "sentiment: one of [positive, neutral, negative, angry]\n"
        "priority: one of [low, medium, high, urgent]\n\n"
        f'Message: "{text}"\n'
        "Respond with JSON only."
    )

    try:
        raw = await chat.send_message(UserMessage(text=prompt))

        match = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(match.group(0)) if match else {}

        intent = data.get("intent", "OTHER").upper()
        sentiment = data.get("sentiment", "neutral").lower()
        priority = data.get("priority", "low").lower()

        valid_intents = {
            "ORDER_STATUS",
            "REFUND",
            "RETURN",
            "SHIPPING",
            "PAYMENT",
            "PRODUCT",
            "ACCOUNT",
            "FAQ",
            "COMPLAINT",
            "ESCALATE",
            "OTHER",
        }

        if intent not in valid_intents:
            intent = "OTHER"

        if sentiment not in {"positive", "neutral", "negative", "angry"}:
            sentiment = "neutral"

        if priority not in {"low", "medium", "high", "urgent"}:
            priority = "low"

        return {
            "intent": intent,
            "sentiment": sentiment,
            "priority": priority,
        }

    except Exception as e:
        return {
            "intent": "OTHER",
            "sentiment": "neutral",
            "priority": "low",
            "error": str(e),
        }


async def reply(
    session_id: str,
    user: dict,
    history: List[Dict],
    user_text: str,
    orders: List[dict],
    faqs: List[dict],
) -> str:
    """Multi-turn reply using recent conversation history."""
    if LlmChat is None or not API_KEY:
        return (
            "Thanks for your message. I can help with order status, returns, refunds, or payment issues. "
            "If this is urgent, I can escalate you to a human agent right away [[ESCALATE]]."
        )

    context = _build_context(user, orders, faqs)

    system = (
        SYSTEM_PROMPT
        + "\n\nCONTEXT:\n"
        + context
    )

    chat = LlmChat(
        api_key=API_KEY,
        session_id=session_id,
        system_message=system,
    ).with_model(PROVIDER, MODEL)

    recent = history[-12:]

    for message in recent:
        if message["role"] == "user":
            await chat.send_message(UserMessage(text=message["text"]))

    response = await chat.send_message(UserMessage(text=user_text))

    return response or (
        "I'm sorry, I'm having trouble responding right now. "
        "Let me get a human to help."
    )


def parse_action(reply_text: str) -> Dict:
    """Detect [[ESCALATE]] and [[RESOLVED]] markers."""
    escalate = "[[ESCALATE]]" in reply_text
    resolved = "[[RESOLVED]]" in reply_text

    cleaned = (
        reply_text
        .replace("[[ESCALATE]]", "")
        .replace("[[RESOLVED]]", "")
        .strip()
    )

    return {
        "text": cleaned,
        "escalate": escalate,
        "resolved": resolved,
    }
