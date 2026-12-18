"""Unit tests for the WhatsApp qualification logic.

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.chatbot import (  # noqa: E402
    build_crm_payload,
    extract_whatsapp_message,
    handle_message,
    match_service,
    new_session,
)


class TestQualificationFlow(unittest.TestCase):
    def test_happy_path_completes(self):
        session = new_session("+15550101234")
        reply = handle_message(session, "Hi")
        self.assertIn("name", reply.lower())
        reply = handle_message(session, "Alex Example")
        self.assertIn("help with", reply)
        reply = handle_message(session, "I have a leak under the sink")
        self.assertIn("day and time", reply)
        reply = handle_message(session, "Friday morning")
        self.assertIn("confirm", reply.lower())
        reply = handle_message(session, "yes")
        self.assertTrue(session["complete"])
        self.assertEqual(session["name"], "Alex Example")
        self.assertEqual(session["service"], "leak repair")
        self.assertEqual(session["preferred_time"], "Friday morning")
        self.assertIn("thank you", reply.lower())

    def test_name_can_be_first_message(self):
        session = new_session("+15550101234")
        handle_message(session, "Jamie Sample")
        self.assertEqual(session["name"], "Jamie Sample")
        self.assertEqual(session["step"], "awaiting_service")

    def test_unknown_service_asks_again(self):
        session = new_session()
        handle_message(session, "Alex Example")
        reply = handle_message(session, "I need a haircut")
        self.assertEqual(session["step"], "awaiting_service")
        self.assertIn("one of these", reply)

    def test_no_at_confirmation_restarts_service_step(self):
        session = new_session()
        handle_message(session, "Alex Example")
        handle_message(session, "boiler service")
        handle_message(session, "Monday afternoon")
        reply = handle_message(session, "no")
        self.assertEqual(session["step"], "awaiting_service")
        self.assertFalse(session["complete"])
        self.assertIn("fix", reply)

    def test_completed_session_does_not_restart(self):
        session = new_session()
        for text in ["Alex Example", "leak repair", "Friday morning", "yes"]:
            handle_message(session, text)
        reply = handle_message(session, "hello again")
        self.assertTrue(session["complete"])
        self.assertIn("already", reply)


class TestMatchService(unittest.TestCase):
    def test_exact_and_synonym_matches(self):
        self.assertEqual(match_service("I need leak repair"), "leak repair")
        self.assertEqual(match_service("the tap is dripping"), "leak repair")
        self.assertEqual(match_service("boiler not heating"), "boiler service")
        self.assertEqual(match_service("new bathroom please"), "bathroom fitting")
        self.assertEqual(match_service("can I get a quote"), "general enquiry")

    def test_no_match_returns_empty(self):
        self.assertEqual(match_service("I need a haircut"), "")


class TestCrmPayload(unittest.TestCase):
    def test_payload_shape(self):
        session = new_session("+15550101234")
        for text in ["Alex Example", "leak repair", "Friday morning", "yes"]:
            handle_message(session, text)
        payload = build_crm_payload(session)
        self.assertEqual(payload["firstName"], "Alex")
        self.assertEqual(payload["lastName"], "Example")
        self.assertEqual(payload["phone"], "+15550101234")
        self.assertIn("whatsapp-chatbot", payload["tags"])


class TestExtractMessage(unittest.TestCase):
    def test_extracts_sender_and_text(self):
        payload = {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {
                                        "from": "15550101234",
                                        "id": "wamid.demo",
                                        "text": {"body": "Hi there"},
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }
        result = extract_whatsapp_message(payload)
        self.assertEqual(result["phone"], "15550101234")
        self.assertEqual(result["text"], "Hi there")

    def test_status_callback_returns_empty(self):
        result = extract_whatsapp_message({"entry": [{"changes": [{"value": {}}]}]})
        self.assertEqual(result["phone"], "")


if __name__ == "__main__":
    unittest.main()
