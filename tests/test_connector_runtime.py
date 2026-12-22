"""Tests for explicit MCP runtime connection lifecycle."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from rose.connectors.runtime import ConnectorRuntime


class FakeSession:
    async def list_tools(self):
        return SimpleNamespace(tools=[SimpleNamespace(name="read_status")])

    async def call_tool(self, name, arguments):
        return {"ok": True}


class FakeContext:
    def __init__(self, session):
        self.session = session
        self.closed = False

    async def __aenter__(self):
        return self.session

    async def __aexit__(self, *args):
        self.closed = True


class ConnectorRuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_connects_enabled_server_and_discovers_without_approving(self):
        context = FakeContext(FakeSession())
        configs = [{"name": "remote", "transport": "http", "url": "https://example.test/mcp"}]
        runtime = ConnectorRuntime(configs)
        with patch("rose.connectors.runtime.connect_mcp_http", return_value=context):
            statuses = await runtime.start()
        self.assertEqual(statuses[0].name, "remote")
        self.assertTrue(statuses[0].connected)
        self.assertEqual(statuses[0].discovered_tools, ("read_status",))
        self.assertEqual(runtime.manager.approved_tools(), ())
        await runtime.close()
        self.assertTrue(context.closed)
        self.assertEqual(runtime.manager.servers, ())

    async def test_remote_auth_headers_are_resolved_from_environment(self):
        context = FakeContext(FakeSession())
        configs = [{
            "name": "private",
            "transport": "http",
            "url": "https://example.test/mcp",
            "headers_env": {"Authorization": "ROSE_TEST_TOKEN"},
        }]
        runtime = ConnectorRuntime(configs)
        with patch.dict("os.environ", {"ROSE_TEST_TOKEN": "Bearer test-secret"}), \
             patch("rose.connectors.runtime.connect_mcp_http", return_value=context) as connect:
            await runtime.start()
        config = connect.call_args.args[0]
        self.assertEqual(config.headers["Authorization"], "Bearer test-secret")
        self.assertNotIn("test-secret", str(runtime.configs))
        await runtime.close()

    async def test_missing_remote_auth_environment_variable_fails_safely(self):
        runtime = ConnectorRuntime([{
            "name": "private",
            "transport": "http",
            "url": "https://example.test/mcp",
            "headers_env": {"Authorization": "ROSE_MISSING_TOKEN"},
        }])
        with patch.dict("os.environ", {}, clear=True), \
             patch("rose.connectors.runtime.connect_mcp_http") as connect:
            statuses = await runtime.start()
        connect.assert_not_called()
        self.assertFalse(statuses[0].connected)
        self.assertEqual(statuses[0].error, "ValueError")
        await runtime.close()

    async def test_disabled_server_is_not_started(self):
        runtime = ConnectorRuntime([
            {"name": "disabled", "transport": "http", "url": "https://example.test/mcp", "enabled": False}
        ])
        with patch("rose.connectors.runtime.connect_mcp_http") as connect:
            statuses = await runtime.start()
        connect.assert_not_called()
        self.assertEqual(statuses, ())
        await runtime.close()

    async def test_duplicate_names_are_rejected_before_connecting(self):
        configs = [
            {"name": "same", "transport": "http", "url": "https://one.example/mcp"},
            {"name": "SAME", "transport": "http", "url": "https://two.example/mcp"},
        ]
        with self.assertRaisesRegex(ValueError, "unique"):
            ConnectorRuntime(configs)

    async def test_invalid_connector_config_is_rejected_before_connecting(self):
        with self.assertRaises(ValueError):
            ConnectorRuntime([{"name": "bad", "transport": "http", "url": "http://unsafe.example/mcp"}])

    async def test_connection_failure_is_reported_without_secret_text(self):
        configs = [{"name": "remote", "transport": "http", "url": "https://example.test/mcp"}]
        runtime = ConnectorRuntime(configs)
        class BrokenContext:
            async def __aenter__(self):
                raise RuntimeError("secret header and local path")
            async def __aexit__(self, *args):
                return None
        with patch("rose.connectors.runtime.connect_mcp_http", return_value=BrokenContext()):
            statuses = await runtime.start()
        self.assertFalse(statuses[0].connected)
        self.assertEqual(statuses[0].error, "RuntimeError")
        self.assertNotIn("secret", str(statuses))
        await runtime.close()

    async def test_close_preserves_sessions_owned_by_another_manager_user(self):
        from rose.connectors.manager import ConnectorManager
        manager = ConnectorManager()
        existing = FakeSession()
        manager.attach("existing", existing)
        context = FakeContext(FakeSession())
        runtime = ConnectorRuntime(
            [{"name": "remote", "transport": "http", "url": "https://example.test/mcp"}],
            manager=manager,
        )
        with patch("rose.connectors.runtime.connect_mcp_http", return_value=context):
            await runtime.start()
        await runtime.close()
        self.assertEqual(manager.servers, ("existing",))
        self.assertTrue(context.closed)


if __name__ == "__main__":
    unittest.main()
