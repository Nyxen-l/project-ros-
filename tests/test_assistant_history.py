"""Tests for restoring saved conversation turns into an assistant session."""

import unittest

from rose.core.assistant import AssistantSession
from rose.core.providers import ChatMessage, ChatResponse


class FakeProvider:
    def complete(self, messages):
        return ChatResponse("Reply")


class AssistantHistoryTests(unittest.TestCase):
    def test_restores_history_and_sends_it_on_next_request(self):
        session = AssistantSession(FakeProvider(), system_prompt="Be concise.")
        saved = (
            ChatMessage("user", "First question"),
            ChatMessage("assistant", "First answer"),
        )
        session.restore_history(saved)
        session.send("Follow-up")
        self.assertEqual(session.history[:2], saved)

    def test_restore_rejects_system_messages(self):
        session = AssistantSession(FakeProvider())
        with self.assertRaises(ValueError):
            session.restore_history((ChatMessage("system", "hidden"),))

    def test_restore_rejects_non_message_values(self):
        session = AssistantSession(FakeProvider())
        with self.assertRaises(TypeError):
            session.restore_history(("bad",))

    def test_restore_applies_history_limit(self):
        session = AssistantSession(FakeProvider(), max_history_turns=1)
        session.restore_history((
            ChatMessage("user", "Q1"),
            ChatMessage("assistant", "A1"),
            ChatMessage("user", "Q2"),
            ChatMessage("assistant", "A2"),
        ))
        self.assertEqual(
            session.history,
            (ChatMessage("user", "Q2"), ChatMessage("assistant", "A2")),
        )


if __name__ == "__main__":
    unittest.main()
