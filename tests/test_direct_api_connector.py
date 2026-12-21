"""Tests for direct REST connector configuration."""
import unittest

from rose.connectors.direct_api import DirectAPIEndpoint, DirectAPIConnector
from rose.core.safety import ActionRisk


class DirectAPIConnectorTests(unittest.TestCase):
    def test_requires_https(self):
        with self.assertRaises(ValueError):
            DirectAPIConnector(
                name="service", base_url="http://example.com",
                endpoints=(),
            )

    def test_rejects_parent_path_traversal(self):
        with self.assertRaises(ValueError):
            DirectAPIEndpoint(
                name="read", method="GET", path="/../admin",
                risk=ActionRisk.READ_ONLY,
            )

    def test_rejects_unsupported_methods(self):
        with self.assertRaises(ValueError):
            DirectAPIEndpoint(
                name="shell", method="CONNECT", path="/",
                risk=ActionRisk.UNKNOWN,
            )

    def test_configured_endpoint_is_registered(self):
        endpoint = DirectAPIEndpoint(
            name="list_items", method="GET", path="/v1/items",
            risk=ActionRisk.READ_ONLY, description="List items",
        )
        connector = DirectAPIConnector(
            name="example", base_url="https://api.example.com",
            endpoints=(endpoint,),
        )
        self.assertIn("list_items", connector.endpoints)
        self.assertEqual(connector.base_url, "https://api.example.com/")

    def test_rejects_encoded_parent_path_traversal(self):
        with self.assertRaises(ValueError):
            DirectAPIEndpoint(
                name="read", method="GET", path="/v1/%2e%2e/admin",
                risk=ActionRisk.READ_ONLY,
            )

    def test_rejects_query_and_fragment_in_endpoint_path(self):
        for path in ("/v1/items?token=secret", "/v1/items#fragment"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                DirectAPIEndpoint(name="read", method="GET", path=path, risk=ActionRisk.READ_ONLY)

    def test_rejects_credentials_and_invalid_ports_in_base_url(self):
        for url in ("https://user:pass@example.com", "https://example.com:99999"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                DirectAPIConnector(name="example", base_url=url, endpoints=())

    def test_rejects_invalid_timeout(self):
        for timeout in (0, -1, float("inf"), 10**10000):
            with self.subTest(timeout_type=type(timeout).__name__), self.assertRaises(ValueError):
                DirectAPIConnector(name="example", base_url="https://api.example.com", endpoints=(), timeout=timeout)


if __name__ == "__main__":
    unittest.main()
