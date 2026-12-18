"""WhatsApp lead-qualification chatbot logic.

Demo build with fictional sample data. The state machine collects a name,
a service, and a preferred time, confirms the details, and builds a CRM
payload. It never sends messages or calls a real API by itself; app.main
handles the webhook and dry-run mode is the default there.
"""

from __future__ import annotations

import re
from typing import Any

# Replace with the real service list for a live business.
SERVICES = [
    "leak repair",
    "boiler service",
    "bathroom fitting",
    "general enquiry",
]

GREETING = (
    "Hi, thanks for messaging us. I can help you book a visit. "
    "What is your name?"
)


def new_session(phone: str = "") -> dict[str, Any]:
    return {
        "phone": phone,
        "step": "awaiting_name",
        "name": "",
        "service": "",
        "preferred_time": "",
        "complete": False,
    }


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def match_service(text: str, services: list[str] | None = None) -> str:
    """Match free text to a known service, or return empty string."""
    services = services or SERVICES
    lowered = _clean(text).lower()
    for service in services:
        if service in lowered:
            return service
    # A few natural synonyms callers and customers actually type.
    synonyms = {
        "leak": "leak repair",
        "dripping": "leak repair",
        "boiler": "boiler service",
        "heating": "boiler service",
        "bathroom": "bathroom fitting",
        "quote": "general enquiry",
        "price": "general enquiry",
    }
    for keyword, service in synonyms.items():
        if keyword in lowered and service in services:
            return service
    return ""


def _is_yes(text: str) -> bool:
    return _clean(text).lower() in {"yes", "y", "yeah", "yep", "correct", "ok", "okay", "sure"}


def _is_no(text: str) -> bool:
    return _clean(text).lower() in {"no", "n", "nope", "wrong", "change"}


def handle_message(session: dict[str, Any], text: str) -> str:
    """Advance the conversation by one message and return the reply."""
    message = _clean(text)
    step = session.get("step", "awaiting_name")

    if session.get("complete"):
        return (
            "Thanks, your details are already with the team. "
            "They will reply here during opening hours."
        )

    if step == "awaiting_name":
        if not message or len(message) < 2:
            return "Sorry, I did not catch that. What is your name?"
        # Allow a greeting first, then take the name on the next message.
        if message.lower() in {"hi", "hello", "hey", "salam", "assalamualaikum"}:
            return GREETING
        session["name"] = message.title()
        session["step"] = "awaiting_service"
        options = ", ".join(SERVICES[:-1]) + f", or {SERVICES[-1]}"
        return (
            f"Thanks {session['name']}. What do you need help with? "
            f"For example: {options}."
        )

    if step == "awaiting_service":
        service = match_service(message)
        if not service:
            options = ", ".join(SERVICES)
            return (
                "I want to make sure I book the right visit. "
                f"Is it one of these: {options}? You can also describe the job."
            )
        session["service"] = service
        session["step"] = "awaiting_time"
        return "Got it. What day and time suits you best for a visit?"

    if step == "awaiting_time":
        if not message or len(message) < 3:
            return "No problem. Just tell me a day and rough time, like Friday morning."
        session["preferred_time"] = message
        session["step"] = "awaiting_confirmation"
        return (
            "Let me confirm: "
            f"{session['name']}, {session['service']}, {session['preferred_time']}. "
            "Is that correct? Reply yes or no."
        )

    if step == "awaiting_confirmation":
        if _is_yes(message):
            session["complete"] = True
            session["step"] = "complete"
            return (
                "Perfect, thank you. The team will confirm your appointment "
                "here during opening hours."
            )
        if _is_no(message):
            session["step"] = "awaiting_service"
            session["service"] = ""
            session["preferred_time"] = ""
            return "No problem, let us fix that. What do you need help with?"
        return "Please reply yes if the details are correct, or no to change them."

    # Unknown step: restart safely rather than getting stuck.
    fresh = new_session(session.get("phone", ""))
    session.update(fresh)
    return GREETING


def build_crm_payload(session: dict[str, Any]) -> dict[str, Any]:
    """Build a GoHighLevel style contact payload from a finished session."""
    name_parts = session.get("name", "").split()
    first_name = name_parts[0] if name_parts else ""
    last_name = " ".join(name_parts[1:])
    return {
        "locationId": "YOUR_GHL_LOCATION_ID",
        "firstName": first_name,
        "lastName": last_name,
        "phone": session.get("phone", ""),
        "source": "WhatsApp chatbot",
        "tags": ["whatsapp-chatbot", "lead-qualified"],
        "customFields": [
            {"key": "service_requested", "field_value": session.get("service", "")},
            {"key": "preferred_time", "field_value": session.get("preferred_time", "")},
        ],
    }


def extract_whatsapp_message(payload: dict[str, Any]) -> dict[str, str]:
    """Pull sender and text out of a WhatsApp Cloud API webhook payload."""
    try:
        value = payload["entry"][0]["changes"][0]["value"]
        message = value["messages"][0]
        return {
            "phone": str(message.get("from", "")),
            "text": str(message.get("text", {}).get("body", "")),
            "message_id": str(message.get("id", "")),
        }
    except (KeyError, IndexError, TypeError, AttributeError):
        return {"phone": "", "text": "", "message_id": ""}
