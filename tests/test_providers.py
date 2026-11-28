"""Tests for ROSE's provider-neutral chat contracts."""

import unittest

from rose.core.providers import (
    AIProvider,
    ChatMessage,
    ChatResponse,
    ProviderError,
)


class FakeProvider:
    def complete(self, messages):
        self.messages = tuple(messages)
        return ChatResponse(content="Hello from a test provider.", model="fake")


class ChatMessageTests(unittest.TestCase):
    def test_supported_roles_are_accepted(self):
        for role in ("system", "user", "assistant"):
            with self.subTest(role=role):
                self.assertEqual(ChatMessage(role, "Hello").role, role)

    def test_unknown_role_is_rejected(self):
        with self.assertRaises(ValueError):
            ChatMessage("tool", "Hello")

    def test_blank_content_is_rejected(self):
        with self.assertRaises(ValueError):
            ChatMessage("user", "   ")

    def test_non_string_content_is_rejected(self):
        with self.assertRaises(TypeError):
            ChatMessage("user", 123)


class ChatResponseTests(unittest.TestCase):
    def test_blank_response_is_rejected(self):
        with self.assertRaises(ValueError):
            ChatResponse("  ")

    def test_non_string_response_is_rejected(self):
        with self.assertRaises(TypeError):
            ChatResponse(42)

    def test_blank_model_is_rejected(self):
        with self.assertRaises(ValueError):
            ChatResponse("Hello", model=" ")

    def test_non_string_model_is_rejected(self):
        with self.assertRaises(TypeError):
            ChatResponse("Hello", model=42)

    def test_model_is_optional(self):
        self.assertIsNone(ChatResponse("Hello").model)


class ProviderContractTests(unittest.TestCase):
    def test_fake_provider_satisfies_protocol(self):
        self.assertIsInstance(FakeProvider(), AIProvider)

    def test_provider_returns_standard_response(self):
        provider = FakeProvider()
        messages = [ChatMessage("user", "Hi")]
        response = provider.complete(messages)

        self.assertEqual(provider.messages, tuple(messages))
        self.assertEqual(response.content, "Hello from a test provider.")
        self.assertEqual(response.model, "fake")

    def test_provider_error_is_a_runtime_error(self):
        self.assertTrue(issubclass(ProviderError, RuntimeError))


if __name__ == "__main__":
    unittest.main()
