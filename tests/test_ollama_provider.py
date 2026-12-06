"""Tests for the local Ollama provider; all network calls are mocked."""
from io import BytesIO
import json
import unittest
from urllib.error import URLError
from unittest.mock import patch

from rose.core.providers import AIProvider, ChatMessage, ProviderError
from rose.providers.ollama import OllamaChatProvider
from rose.providers.factory import create_provider_from_env


class OllamaProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = OllamaChatProvider(model="qwen2.5:3b")
        self.messages = [ChatMessage("user", "Hello locally")]

    @patch("rose.providers.ollama.urlopen")
    def test_posts_chat_to_local_ollama_and_normalizes_response(self, mocked):
        mocked.return_value = BytesIO(json.dumps({
            "message": {"content": "Hello from local AI"}
        }).encode())
        result = self.provider.complete(self.messages)
        self.assertEqual(result.content, "Hello from local AI")
        self.assertEqual(result.model, "qwen2.5:3b")
        request = mocked.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        self.assertIsNone(request.get_header("Authorization"))
        self.assertEqual(json.loads(request.data)["stream"], False)

    def test_provider_satisfies_common_protocol(self):
        self.assertIsInstance(self.provider, AIProvider)

    def test_remote_hosts_are_rejected(self):
        for url in ("https://example.com", "http://192.168.1.5:11434",
                    "http://user:pass@localhost:11434"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    OllamaChatProvider(base_url=url)

    @patch("rose.providers.ollama.urlopen", side_effect=URLError("offline"))
    def test_unavailable_local_server_has_safe_error(self, mocked):
        with self.assertRaisesRegex(ProviderError, "Could not reach local Ollama"):
            self.provider.complete(self.messages)

    def test_empty_messages_are_rejected(self):
        with self.assertRaises(ValueError):
            self.provider.complete([])

    def test_factory_selects_local_provider(self):
        provider = create_provider_from_env(environ={
            "ROSE_BRAIN_PROVIDER": "local",
            "OLLAMA_MODEL": "tiny-test",
        })
        self.assertIsInstance(provider, OllamaChatProvider)
        self.assertEqual(provider.model, "tiny-test")

    def test_factory_selects_api_provider(self):
        from rose.providers.openai import OpenAIChatProvider
        provider = create_provider_from_env(environ={
            "ROSE_BRAIN_PROVIDER": "api",
            "OPENAI_API_KEY": "test-key",
        })
        self.assertIsInstance(provider, OpenAIChatProvider)

    def test_factory_rejects_unknown_provider(self):
        with self.assertRaisesRegex(ProviderError, "must be 'api' or 'local'"):
            create_provider_from_env(environ={"ROSE_BRAIN_PROVIDER": "other"})


if __name__ == "__main__":
    unittest.main()
