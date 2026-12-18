"""Standard-library webhook handler for the WhatsApp chatbot demo.

Dry-run mode is the default: replies and CRM payloads are returned in the
HTTP response instead of being sent to WhatsApp or GoHighLevel. Connect
real credentials in .env only when you are ready for a live number.

Run from the repository root:

    python3 -m app.main
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from app.chatbot import build_crm_payload, extract_whatsapp_message, handle_message, new_session

# In-memory demo sessions keyed by phone number. Use a database or Redis
# for a production deployment.
SESSIONS: dict[str, dict] = {}


def load_env(path: str = ".env") -> None:
    env_file = Path(path)
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


class WebhookHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 (stdlib naming)
        """WhatsApp webhook verification handshake."""
        query = parse_qs(urlparse(self.path).query)
        mode = query.get("hub.mode", [""])[0]
        token = query.get("hub.verify_token", [""])[0]
        challenge = query.get("hub.challenge", [""])[0]
        expected = os.environ.get("WHATSAPP_VERIFY_TOKEN", "YOUR_VERIFY_TOKEN")
        if mode == "subscribe" and token == expected:
            self._send(200, challenge.encode("utf-8"), "text/plain")
        else:
            self._send(403, b"Verification failed", "text/plain")

    def do_POST(self) -> None:  # noqa: N802 (stdlib naming)
        if urlparse(self.path).path != "/webhook":
            self._send_json(404, {"error": "Not found. POST to /webhook"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError as error:
            self._send_json(400, {"error": str(error)})
            return

        incoming = extract_whatsapp_message(payload)
        if not incoming["phone"]:
            # Status callbacks and other events have no message. Acknowledge.
            self._send_json(200, {"ok": True, "ignored": True})
            return

        session = SESSIONS.setdefault(incoming["phone"], new_session(incoming["phone"]))
        reply = handle_message(session, incoming["text"])
        dry_run = os.environ.get("DRY_RUN", "true").lower() != "false"

        result = {
            "ok": True,
            "dry_run": dry_run,
            "reply": reply,
            "session": session,
        }
        if session.get("complete"):
            result["crm_payload"] = build_crm_payload(session)
        self._send_json(200, result)

    def _send_json(self, status: int, body: dict) -> None:
        self._send(status, json.dumps(body, indent=2).encode("utf-8"), "application/json")

    def _send(self, status: int, data: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args) -> None:
        print(f"{self.address_string()} - {format % args}")


def main() -> None:
    load_env()
    port = int(os.environ.get("PORT", "8080"))
    server = HTTPServer(("0.0.0.0", port), WebhookHandler)
    mode = "dry-run" if os.environ.get("DRY_RUN", "true").lower() != "false" else "live"
    print(f"Listening on http://localhost:{port}/webhook ({mode} mode)")
    server.serve_forever()


if __name__ == "__main__":
    main()
