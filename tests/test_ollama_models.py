"""Tests for read-only Ollama model discovery; all HTTP calls are mocked."""
from io import BytesIO
import json
import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from rose.core.providers import ProviderError
from rose.providers.ollama_models import list_ollama_models


class OllamaModelDiscoveryTests(unittest.TestCase):
    @patch("rose.providers.ollama_models.urlopen")
    def test_returns_model_ids_from_openai_compatible_list(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(json.dumps({
            "object": "list",
            "data": [
                {"id": "qwen2.5:7b", "object": "model"},
                {"id": "llama3.2:3b", "object": "model"},
            ],
        }).encode())
        self.assertEqual(
            list_ollama_models(),
            ("qwen2.5:7b", "llama3.2:3b"),
        )
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/v1/models")
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(mock_urlopen.call_args.kwargs["timeout"], 3.0)

    @patch("rose.providers.ollama_models.urlopen")
    def test_empty_model_list_returns_empty_tuple(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(b'{"object":"list","data":[]}')
        self.assertEqual(list_ollama_models(), ())

    @patch("rose.providers.ollama_models.urlopen")
    def test_duplicate_model_ids_are_removed_without_reordering(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(json.dumps({
            "object": "list",
            "data": [
                {"id": "qwen2.5:7b"},
                {"id": "llama3.2:3b"},
                {"id": "qwen2.5:7b"},
                {"id": " llama3.2:3b "},
            ],
        }).encode())
        self.assertEqual(
            list_ollama_models(),
            ("qwen2.5:7b", "llama3.2:3b"),
        )

    @patch("rose.providers.ollama_models.urlopen")
    def test_custom_endpoint_is_used(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(b'{"object":"list","data":[]}')
        self.assertEqual(
            list_ollama_models("http://localhost:12000/proxy", timeout=5),
            (),
        )
        self.assertEqual(
            mock_urlopen.call_args.args[0].full_url,
            "http://localhost:12000/proxy/v1/models",
        )

    @patch("rose.providers.ollama_models.urlopen")
    def test_network_error_is_sanitized(self, mock_urlopen):
        mock_urlopen.side_effect = URLError("private connection detail")
        with self.assertRaisesRegex(ProviderError, "configured Ollama service"):
            list_ollama_models()

    @patch("rose.providers.ollama_models.urlopen")
    def test_http_error_does_not_expose_server_body(self, mock_urlopen):
        private_body = b"private proxy detail: internal host and credentials"
        mock_urlopen.side_effect = HTTPError(
            "http://127.0.0.1:11434/v1/models",
            401,
            "Unauthorized",
            {},
            BytesIO(private_body),
        )
        with self.assertRaises(ProviderError) as caught:
            list_ollama_models()

        self.assertEqual(
            str(caught.exception),
            "Ollama model discovery failed with HTTP 401.",
        )
        self.assertNotIn("private", str(caught.exception))
        self.assertNotIn("credentials", str(caught.exception))

    @patch("rose.providers.ollama_models.urlopen")
    def test_non_object_model_entry_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(json.dumps({
            "object": "list",
            "data": [{"id": "qwen2.5:7b"}, "unexpected-entry"],
        }).encode())
        with self.assertRaisesRegex(ProviderError, "invalid model entry"):
            list_ollama_models()

    @patch("rose.providers.ollama_models.urlopen")
    def test_malformed_or_unsupported_payload_is_rejected(self, mock_urlopen):
        for body in (b"not-json", b'{"data":[]}', b'{"object":"list","data":[{}]}'):
            with self.subTest(body=body):
                mock_urlopen.return_value = BytesIO(body)
                with self.assertRaises(ProviderError):
                    list_ollama_models()

    @patch("rose.providers.ollama_models.urlopen")
    def test_oversized_response_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(
            b" " * (1024 * 1024 + 1)
        )
        with self.assertRaisesRegex(ProviderError, "1 MiB"):
            list_ollama_models()

    @patch("rose.providers.ollama_models.urlopen")
    def test_invalid_url_is_rejected_before_network(self, mock_urlopen):
        with self.assertRaises(ValueError):
            list_ollama_models("http:///broken")
        mock_urlopen.assert_not_called()

    @patch("rose.providers.ollama_models.urlopen")
    def test_invalid_timeout_is_rejected_before_network(self, mock_urlopen):
        with self.assertRaises(ValueError):
            list_ollama_models(timeout=float("inf"))
        mock_urlopen.assert_not_called()

    @patch("rose.providers.ollama_models.urlopen")
    def test_boolean_and_overflowing_timeouts_are_rejected_before_network(self, mock_urlopen):
        for timeout in (True, False, 10 ** 10000):
            with self.subTest(timeout_type=type(timeout).__name__):
                with self.assertRaises((TypeError, ValueError)):
                    list_ollama_models(timeout=timeout)
        mock_urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
