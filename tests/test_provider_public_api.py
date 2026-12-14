"""Tests for the stable public provider import surface."""

import unittest

from rose.core.providers import (
    AIProvider as CoreAIProvider,
    ChatMessage as CoreChatMessage,
    ChatResponse as CoreChatResponse,
    ProviderError as CoreProviderError,
)
from rose.providers import (
    AIProvider,
    ChatMessage,
    ChatResponse,
    OpenAIChatProvider,
    ProviderError,
)


class ProviderPublicAPITests(unittest.TestCase):
    def test_contract_exports_are_the_core_contracts(self):
        self.assertIs(AIProvider, CoreAIProvider)
        self.assertIs(ChatMessage, CoreChatMessage)
        self.assertIs(ChatResponse, CoreChatResponse)
        self.assertIs(ProviderError, CoreProviderError)

    def test_openai_adapter_is_exported(self):
        self.assertEqual(OpenAIChatProvider.__name__, "OpenAIChatProvider")

    def test_public_contracts_can_be_used_together(self):
        message = ChatMessage("user", "Hello")
        response = ChatResponse("Hi")
        self.assertEqual(message.role, "user")
        self.assertEqual(response.content, "Hi")
        self.assertTrue(issubclass(ProviderError, RuntimeError))


if __name__ == "__main__":
    unittest.main()
