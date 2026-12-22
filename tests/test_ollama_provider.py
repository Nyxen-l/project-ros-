"""Tests for the Ollama adapter; all network calls are mocked."""
from io import BytesIO
import json
import unittest
from urllib.error import URLError
from unittest.mock import patch

from rose.core.providers import AIProvider, ChatMessage, ProviderError
from rose.providers.ollama import OllamaChatProvider


class OllamaChatProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = OllamaChatProvider(model="qwen2.5:7b")
        self.messages = [ChatMessage("user", "Hello")]

    @patch("rose.providers.ollama.urlopen")
    def test_sends_non_streaming_chat_request(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(json.dumps({
            "model": "qwen2.5:7b",
            "message": {"role": "assistant", "content": "Hello"},
        }).encode())
        result = self.provider.complete(self.messages)
        self.assertEqual(result.content, "Hello")
        self.assertEqual(result.model, "qwen2.5:7b")
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        self.assertEqual(json.loads(request.data), {
            "model": "qwen2.5:7b",
            "messages": [{"role": "user", "content": "Hello"}],
            "stream": False,
        })
        self.assertIsInstance(self.provider, AIProvider)

    @patch("rose.providers.ollama.urlopen")
    def test_model_without_tag_matches_latest_installed_tag(self, mock_urlopen):
        provider = OllamaChatProvider(model="llama3")
        mock_urlopen.return_value = BytesIO(json.dumps({
            "models": [{"name": "llama3:latest"}]
        }).encode())
        self.assertTrue(provider.model_is_installed())

    def test_custom_endpoint_and_timeout(self):
        provider = OllamaChatProvider(
            model="local-model", base_url="http://localhost:12000/", timeout=8
        )
        self.assertEqual(provider.endpoint, "http://localhost:12000/api/chat")
        self.assertEqual(provider.timeout, 8.0)

    @patch("rose.providers.ollama.urlopen")
    def test_lists_installed_models(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(json.dumps({
            "models": [{"name": "qwen2.5:7b"}, {"name": "llama3.2:3b"}, {}],
        }).encode())
        self.assertEqual(
            self.provider.list_models(),
            ("qwen2.5:7b", "llama3.2:3b"),
        )
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/tags")
        self.assertEqual(request.get_method(), "GET")

    @patch("rose.providers.ollama.urlopen")
    def test_model_is_installed_uses_discovered_model_names(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(json.dumps({
            "models": [{"name": "qwen2.5:7b"}],
        }).encode())
        self.assertTrue(self.provider.model_is_installed())

    @patch("rose.providers.ollama.urlopen")
    def test_invalid_model_list_response_is_reported(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(b"not-json")
        with self.assertRaisesRegex(ProviderError, "invalid model-list"):
            self.provider.list_models()

    @patch("rose.providers.ollama.urlopen")
    def test_oversized_model_list_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(b" " * (self.provider.MAX_RESPONSE_BYTES + 1))
        with self.assertRaisesRegex(ProviderError, "4 MiB size limit"):
            self.provider.list_models()

    def test_invalid_configuration_is_rejected(self):
        for kwargs in (
            {"model": ""},
            {"model": "x", "base_url": "localhost:11434"},
            {"model": "x", "timeout": 0},
            {"model": "x", "timeout": float("inf")},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises((TypeError, ValueError)):
                    OllamaChatProvider(**kwargs)

    def test_invalid_base_urls_are_rejected(self):
        invalid_urls = (
            "localhost:11434",
            "http:///api",
            "http://",
            "http://user:password@localhost:11434",
            "http://localhost:11434?token=secret",
            "http://localhost:11434#fragment",
            "http://localhost:99999",
            "http://[::1",
        )
        for base_url in invalid_urls:
            with self.subTest(base_url=base_url):
                with self.assertRaises(ValueError):
                    OllamaChatProvider(model="local-model", base_url=base_url)

    def test_valid_http_and_https_base_urls_are_accepted(self):
        for base_url in (
            "http://127.0.0.1:11434",
            "https://ollama.example.test:443/proxy",
        ):
            with self.subTest(base_url=base_url):
                provider = OllamaChatProvider(model="local-model", base_url=base_url)
                self.assertEqual(provider.endpoint, f"{base_url}/api/chat")

    def test_invalid_messages_are_rejected_before_network(self):
        with patch("rose.providers.ollama.urlopen") as mock_urlopen:
            with self.assertRaises(ValueError):
                self.provider.complete([])
            with self.assertRaises(TypeError):
                self.provider.complete(["bad"])
            mock_urlopen.assert_not_called()

    @patch("rose.providers.ollama.urlopen")
    def test_network_error_is_sanitized(self, mock_urlopen):
        mock_urlopen.side_effect = URLError("connection refused")
        with self.assertRaisesRegex(ProviderError, "local Ollama service"):
            self.provider.complete(self.messages)

    @patch("rose.providers.ollama.urlopen")
    def test_bad_http_protocol_is_sanitized(self, mock_urlopen):
        from http.client import BadStatusLine
        mock_urlopen.side_effect = BadStatusLine("bad response")
        with self.assertRaisesRegex(ProviderError, "local Ollama service"):
            self.provider.complete(self.messages)

    @patch("rose.providers.ollama.urlopen")
    def test_invalid_response_is_reported(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(b"not-json")
        with self.assertRaisesRegex(ProviderError, "invalid JSON"):
            self.provider.complete(self.messages)

    @patch("rose.providers.ollama.urlopen")
    def test_oversized_response_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(
            b" " * (self.provider.MAX_RESPONSE_BYTES + 1)
        )
        with self.assertRaisesRegex(ProviderError, "4 MiB size limit"):
            self.provider.complete(self.messages)


if __name__ == "__main__":
    unittest.main()
