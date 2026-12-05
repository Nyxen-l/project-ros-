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
            with self.assertRaises(json.JSONDecodeError):
                load_connector_configs(path)


if __name__ == "__main__":
    unittest.main()
