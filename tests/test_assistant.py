"""Tests for provider-neutral assistant conversation orchestration."""

import unittest

from rose.core.assistant import AssistantSession
from rose.core.providers import ChatMessage, ChatResponse, ProviderError


class FakeProvider:
    def __init__(self, responses=None, error=None):
        self.responses = list(responses or [ChatResponse("Hello back.", "fake")])
        self.error = error
        self.calls = []

    def complete(self, messages):
        self.calls.append(tuple(messages))
        if self.error is not None:
            raise self.error
        if self.responses:
            return self.responses.pop(0)
        return ChatResponse("Another reply.", "fake")


class AssistantSessionTests(unittest.TestCase):
    def test_records_user_and_assistant_messages(self):
        provider = FakeProvider([ChatResponse("Hi there.", "fake")])
        session = AssistantSession(provider)

        response = session.send("Hello")

        self.assertEqual(response.content, "Hi there.")
        self.assertEqual(
            session.history,
            (
                ChatMessage("user", "Hello"),
                ChatMessage("assistant", "Hi there."),
            ),
        )

    def test_system_prompt_is_sent_but_not_in_history(self):
        provider = FakeProvider()
        session = AssistantSession(provider, system_prompt="Be concise.")

        session.send("Hello")

        self.assertEqual(
            provider.calls[0][0],
            ChatMessage("system", "Be concise."),
        )
        self.assertEqual(len(session.history), 2)

    def test_follow_up_includes_prior_turns(self):
        provider = FakeProvider(
            [
                ChatResponse("First.", "fake"),
                ChatResponse("Second.", "fake"),
            ]
        )
        session = AssistantSession(provider)
        session.send("First question")
        session.send("Follow-up")

        self.assertEqual(
            provider.calls[1],
            (
                ChatMessage("user", "First question"),
                ChatMessage("assistant", "First."),
                ChatMessage("user", "Follow-up"),
            ),
        )

    def test_provider_failure_does_not_change_history(self):
        session = AssistantSession(
            FakeProvider(error=ProviderError("temporary failure"))
        )

        with self.assertRaises(ProviderError):
            session.send("Try this")

        self.assertEqual(session.history, ())

    def test_invalid_provider_response_does_not_change_history(self):
        provider = FakeProvider()
        provider.complete = lambda messages: "not a ChatResponse"
        session = AssistantSession(provider)

        with self.assertRaises(ProviderError):
            session.send("Try this")

        self.assertEqual(session.history, ())

    def test_reset_clears_turns_and_keeps_system_prompt(self):
        provider = FakeProvider()
        session = AssistantSession(provider, system_prompt="Be concise.")
        session.send("Hello")

        session.reset()
        session.send("Start over")

        self.assertEqual(
            session.history[0],
            ChatMessage("user", "Start over"),
        )
        self.assertEqual(
            provider.calls[1][0],
            ChatMessage("system", "Be concise."),
        )
        self.assertEqual(len(provider.calls[1]), 2)

    def test_blank_message_is_rejected_before_provider_call(self):
        provider = FakeProvider()
        session = AssistantSession(provider)

        with self.assertRaises(ValueError):
            session.send("  ")

        self.assertEqual(provider.calls, [])
        self.assertEqual(session.history, ())

    def test_non_provider_object_is_rejected(self):
        with self.assertRaises(TypeError):
            AssistantSession(object())

    def test_history_is_limited_to_newest_complete_turns(self):
        provider = FakeProvider(
            [
                ChatResponse("A1"),
                ChatResponse("A2"),
                ChatResponse("A3"),
            ]
        )
        session = AssistantSession(
            provider,
            system_prompt="Keep answers concise.",
            max_history_turns=2,
        )

        session.send("Q1")
        session.send("Q2")
        session.send("Q3")

        self.assertEqual(
            session.history,
            (
                ChatMessage("user", "Q2"),
                ChatMessage("assistant", "A2"),
                ChatMessage("user", "Q3"),
                ChatMessage("assistant", "A3"),
            ),
        )
        self.assertEqual(
            provider.calls[2],
            (
                ChatMessage("system", "Keep answers concise."),
                ChatMessage("user", "Q1"),
                ChatMessage("assistant", "A1"),
                ChatMessage("user", "Q2"),
                ChatMessage("assistant", "A2"),
                ChatMessage("user", "Q3"),
            ),
        )

    def test_none_disables_history_limit(self):
        provider = FakeProvider(
            [
                ChatResponse("A1"),
                ChatResponse("A2"),
                ChatResponse("A3"),
            ]
        )
        session = AssistantSession(provider, max_history_turns=None)

        for question in ("Q1", "Q2", "Q3"):
            session.send(question)

        self.assertEqual(len(session.history), 6)

    def test_invalid_history_limits_are_rejected(self):
        for value in (True, False, 1.5, "2"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    AssistantSession(FakeProvider(), max_history_turns=value)

        for value in (0, -1):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    AssistantSession(FakeProvider(), max_history_turns=value)


if __name__ == "__main__":
    unittest.main()
