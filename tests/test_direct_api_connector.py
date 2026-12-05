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


if __name__ == "__main__":
    unittest.main()
