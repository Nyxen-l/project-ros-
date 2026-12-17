"""Tests for provider selection without live network requests."""

import unittest

from rose.core.providers import ProviderError
from rose.providers import OllamaChatProvider, OpenAIChatProvider
from rose.providers.factory import create_provider


class ProviderFactoryTests(unittest.TestCase):
    def test_creates_ollama_without_api_key(self):
        provider = create_provider("ollama", model="qwen2.5:7b")
        self.assertIsInstance(provider, OllamaChatProvider)
        self.assertEqual(provider.model, "qwen2.5:7b")

    def test_ollama_accepts_custom_endpoint(self):
        provider = create_provider(
            "ollama", model="local-model", base_url="http://localhost:11434"
        )
        self.assertEqual(provider.endpoint, "http://localhost:11434/api/chat")

    def test_creates_openai_from_supplied_environment(self):
        provider = create_provider(
            "openai",
            environ={"OPENAI_API_KEY": "test-only-key"},
        )
        self.assertIsInstance(provider, OpenAIChatProvider)

    def test_model_override_does_not_mutate_supplied_environment(self):
        values = {"OPENAI_API_KEY": "test-only-key", "OPENAI_MODEL": "old"}
        provider = create_provider("openai", model="new", environ=values)
        self.assertEqual(provider.model, "new")
        self.assertEqual(values["OPENAI_MODEL"], "old")

    def test_unknown_provider_is_rejected(self):
        with self.assertRaises(ProviderError):
            create_provider("other")

    def test_openai_missing_key_is_reported(self):
        with self.assertRaises(ProviderError):
            create_provider("openai", environ={})


if __name__ == "__main__":
    unittest.main()
