"""Tests for persistent connector definitions."""
import json
import tempfile
import unittest
from pathlib import Path

from rose.connectors.config import load_connector_configs, save_connector_configs, validate_connector


class ConnectorConfigTests(unittest.TestCase):
    def test_round_trip_local_and_remote(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "connectors.json"
            expected = [
                {"name": "Local Files", "transport": "stdio", "command": "python",
                 "args": ["-m", "server"], "enabled": True},
                {"name": "Remote Docs", "transport": "http",
                 "url": "https://mcp.example.com/mcp", "enabled": False},
            ]
            save_connector_configs(expected, path)
            self.assertEqual(load_connector_configs(path), expected)

    def test_rejects_http_remote_url(self):
        with self.assertRaises(ValueError):
            validate_connector({"name": "unsafe", "transport": "http",
                                "url": "http://example.com"})

    def test_remote_auth_uses_environment_variable_names_only(self):
        item = validate_connector({
            "name": "Private Docs",
            "transport": "http",
            "url": "https://mcp.example.com/mcp",
            "headers_env": {"Authorization": "ROSE_DOCS_TOKEN"},
        })
        self.assertEqual(item["headers_env"], {"Authorization": "ROSE_DOCS_TOKEN"})
        self.assertNotIn("token-value", json.dumps(item))

    def test_rejects_unsafe_remote_auth_mapping(self):
        for mapping in (
            {"Authorization": "bad variable"},
            {"Bad\\r\\nHeader": "TOKEN"},
            {"Authorization": ""},
        ):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                validate_connector({
                    "name": "Private Docs", "transport": "http",
                    "url": "https://mcp.example.com/mcp", "headers_env": mapping,
                })

    def test_rejects_credential_bearing_remote_url(self):
        unsafe_urls = (
            "https://user:password@mcp.example.com/mcp",
            "https://user@mcp.example.com/mcp",
            "https://:password@mcp.example.com/mcp",
        )
        for url in unsafe_urls:
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, "credentials"):
                validate_connector({"name": "unsafe", "transport": "http", "url": url})

    def test_rejects_query_and_fragment_that_could_leak_secrets(self):
        for url in (
            "https://mcp.example.com/mcp?token=secret",
            "https://mcp.example.com/mcp#access-token",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_connector({"name": "unsafe", "transport": "http", "url": url})

    def test_rejects_malformed_https_urls(self):
        for url in ("https://", "https:///missing-host", "https://host:99999/mcp",
                    "https://mcp.example.com/\nheader: value"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_connector({"name": "unsafe", "transport": "http", "url": url})

    def test_rejects_duplicate_names_case_insensitively(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "connectors.json"
            with self.assertRaises(ValueError):
                save_connector_configs([
                    {"name": "Docs", "transport": "http", "url": "https://a.example"},
                    {"name": "docs", "transport": "http", "url": "https://b.example"},
                ], path)

    def test_does_not_persist_credentials_or_unknown_fields(self):
        item = validate_connector({
            "name": "Local", "transport": "stdio", "command": "python",
            "args": [], "api_key": "must-not-be-saved",
        })
        self.assertNotIn("api_key", item)

    def test_invalid_json_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "connectors.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "could not be read"):
                load_connector_configs(path)


if __name__ == "__main__":
    unittest.main()
