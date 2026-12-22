"""Tests for the OpenAI provider adapter; all network calls are mocked."""

from io import BytesIO
import json
import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from rose.core.providers import AIProvider, ChatMessage, ProviderError
from rose.providers.openai import OpenAIChatProvider


def response_bytes(payload):
    return BytesIO(json.dumps(payload).encode("utf-8"))


class OpenAIChatProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = OpenAIChatProvider("test-secret", model="test-model")
        self.messages = [ChatMessage("user", "Hello")]

    @patch("rose.providers.openai.urlopen")
    def test_sends_chat_request_and_normalizes_response(self, mock_urlopen):
        mock_urlopen.return_value = response_bytes(
            {
                "model": "test-model-response",
                "choices": [{"message": {"content": "Hello from OpenAI."}}],
            }
        )

        result = self.provider.complete(self.messages)

        self.assertEqual(result.content, "Hello from OpenAI.")
        self.assertEqual(result.model, "test-model-response")
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, self.provider.endpoint)
        self.assertEqual(
            request.get_header("Authorization"), "Bearer test-secret"
        )
        self.assertEqual(
            json.loads(request.data.decode("utf-8")),
            {
                "model": "test-model",
                "messages": [{"role": "user", "content": "Hello"}],
            },
        )
        mock_urlopen.assert_called_once_with(request, timeout=30.0)

    def test_provider_satisfies_common_protocol(self):
        self.assertIsInstance(self.provider, AIProvider)

    def test_from_env_reads_key_and_model(self):
        provider = OpenAIChatProvider.from_env(
            environ={
                "OPENAI_API_KEY": "environment-secret",
                "OPENAI_MODEL": "configured-model",
            }
        )
        self.assertEqual(provider.model, "configured-model")

    def test_from_env_uses_default_model_and_timeout(self):
        provider = OpenAIChatProvider.from_env(
            environ={"OPENAI_API_KEY": "environment-secret"}
        )
        self.assertEqual(provider.model, "gpt-4o-mini")
        self.assertEqual(provider.timeout, 30.0)

    def test_from_env_reads_custom_timeout(self):
        provider = OpenAIChatProvider.from_env(
            environ={
                "OPENAI_API_KEY": "environment-secret",
                "OPENAI_TIMEOUT_SECONDS": "12.5",
            }
        )
        self.assertEqual(provider.timeout, 12.5)

    def test_from_env_rejects_non_mapping_environment(self):
        for environ in ([], "not-an-environment", 42):
            with self.subTest(environ_type=type(environ).__name__):
                with self.assertRaisesRegex(
                    ProviderError, "configuration is invalid"
                ):
                    OpenAIChatProvider.from_env(environ=environ)

    def test_from_env_rejects_invalid_timeout(self):
        with self.assertRaisesRegex(ProviderError, "configuration is invalid"):
            OpenAIChatProvider.from_env(
                environ={
                    "OPENAI_API_KEY": "environment-secret",
                    "OPENAI_TIMEOUT_SECONDS": "not-a-number",
                }
            )

    def test_from_env_rejects_non_positive_timeout(self):
        with self.assertRaisesRegex(ProviderError, "configuration is invalid"):
            OpenAIChatProvider.from_env(
                environ={
                    "OPENAI_API_KEY": "environment-secret",
                    "OPENAI_TIMEOUT_SECONDS": "0",
                }
            )

    def test_from_env_rejects_non_finite_timeout(self):
        for value in ("nan", "inf", "-inf"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(
                    ProviderError, "configuration is invalid"
                ):
                    OpenAIChatProvider.from_env(
                        environ={
                            "OPENAI_API_KEY": "environment-secret",
                            "OPENAI_TIMEOUT_SECONDS": value,
                        }
                    )

    def test_direct_constructor_rejects_non_finite_timeout(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    OpenAIChatProvider("test-secret", timeout=value)

    def test_direct_constructor_rejects_unrepresentably_large_timeout(self):
        with self.assertRaisesRegex(ValueError, "positive finite number"):
            OpenAIChatProvider("test-secret", timeout=10**10000)

    def test_empty_messages_are_rejected_before_network(self):
        with patch("rose.providers.openai.urlopen") as mock_urlopen:
            with self.assertRaises(ValueError):
                self.provider.complete([])
            mock_urlopen.assert_not_called()

    def test_non_chat_message_is_rejected_before_network(self):
        with patch("rose.providers.openai.urlopen") as mock_urlopen:
            with self.assertRaises(TypeError):
                self.provider.complete(["not a message"])
            mock_urlopen.assert_not_called()

    @patch("rose.providers.openai.urlopen")
    def test_http_error_is_sanitized(self, mock_urlopen):
        mock_urlopen.side_effect = HTTPError(
            self.provider.endpoint, 401, "Unauthorized", {}, None
        )
        with self.assertRaises(ProviderError) as raised:
            self.provider.complete(self.messages)
        self.assertIn("401", str(raised.exception))
        self.assertNotIn("test-secret", str(raised.exception))

    @patch("rose.providers.openai.urlopen")
    def test_network_error_is_sanitized(self, mock_urlopen):
        mock_urlopen.side_effect = URLError("offline")
        with self.assertRaises(ProviderError) as raised:
            self.provider.complete(self.messages)
        self.assertNotIn("test-secret", str(raised.exception))

    @patch("rose.providers.openai.urlopen")
    def test_oversized_response_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(b" " * (self.provider.MAX_RESPONSE_BYTES + 1))
        with self.assertRaisesRegex(ProviderError, "4 MiB size limit"):
            self.provider.complete(self.messages)

    @patch("rose.providers.openai.urlopen")
    def test_invalid_json_is_reported(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(b"not-json")
        with self.assertRaisesRegex(ProviderError, "invalid JSON"):
            self.provider.complete(self.messages)

    @patch("rose.providers.openai.urlopen")
    def test_missing_message_is_reported(self, mock_urlopen):
        mock_urlopen.return_value = response_bytes({"choices": []})
        with self.assertRaisesRegex(ProviderError, "did not contain"):
            self.provider.complete(self.messages)

    @patch("rose.providers.openai.urlopen")
    def test_non_text_content_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = response_bytes(
            {"choices": [{"message": {"content": [{"type": "text"}]}}]}
        )
        with self.assertRaisesRegex(ProviderError, "unsupported content"):
            self.provider.complete(self.messages)

    def test_invalid_timeout_is_rejected(self):
        with self.assertRaises(ValueError):
            OpenAIChatProvider("test-secret", timeout=0)


if __name__ == "__main__":
    unittest.main()
