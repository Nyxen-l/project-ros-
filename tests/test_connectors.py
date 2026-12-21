"""Tests for connector registration and permission enforcement."""

import unittest
from types import SimpleNamespace

from rose.connectors.manager import ConnectorManager, ToolNotAllowedError
from rose.connectors.mcp import MCPServerConfig
from rose.core.safety import ActionRisk


class FakeSession:
    def __init__(self):
        self.called = []

    async def list_tools(self):
        return SimpleNamespace(tools=[
            SimpleNamespace(name="read_file"),
            SimpleNamespace(name="write_file"),
            SimpleNamespace(name="delete_everything"),
        ])

    async def call_tool(self, name, arguments):
        self.called.append((name, arguments))
        return {"ok": True}


class ConnectorManagerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.manager = ConnectorManager()
        self.session = FakeSession()
        self.manager.attach("local-tools", self.session)

    async def test_discovery_does_not_approve_tools(self):
        tools = await self.manager.discover_tools("local-tools")
        self.assertEqual(tools[0].name, "read_file")
        with self.assertRaises(ToolNotAllowedError):
            await self.manager.call_tool("local-tools", "read_file")

    async def test_read_only_tool_can_run_without_confirmation(self):
        await self.manager.discover_tools("local-tools")
        self.manager.approve_tool("local-tools", "read_file", risk=ActionRisk.READ_ONLY)
        result = await self.manager.call_tool("local-tools", "read_file", {"path": "notes.txt"})
        self.assertEqual(result, {"ok": True})
        self.assertEqual(len(self.session.called), 1)

    async def test_reversible_tool_requires_confirmation(self):
        await self.manager.discover_tools("local-tools")
        self.manager.approve_tool("local-tools", "write_file", risk=ActionRisk.REVERSIBLE)
        with self.assertRaises(ToolNotAllowedError):
            await self.manager.call_tool("local-tools", "write_file")
        await self.manager.call_tool("local-tools", "write_file", confirmed=True)

    async def test_destructive_tool_stays_blocked(self):
        await self.manager.discover_tools("local-tools")
        self.manager.approve_tool("local-tools", "delete_everything", risk=ActionRisk.DESTRUCTIVE)
        with self.assertRaises(ToolNotAllowedError):
            await self.manager.call_tool("local-tools", "delete_everything", confirmed=True)
        self.assertEqual(self.session.called, [])

    async def test_detach_removes_server_and_permissions(self):
        await self.manager.discover_tools("local-tools")
        self.manager.approve_tool("local-tools", "read_file", risk=ActionRisk.READ_ONLY)
        self.manager.detach("local-tools")
        self.assertEqual(self.manager.servers, ())
        with self.assertRaises(KeyError):
            await self.manager.call_tool("local-tools", "read_file")

    async def test_approval_requires_prior_discovery(self):
        with self.assertRaisesRegex(ValueError, "discovered"):
            self.manager.approve_tool("local-tools", "not-listed", risk=ActionRisk.READ_ONLY)

    async def test_rediscovery_revokes_previous_approvals(self):
        await self.manager.discover_tools("local-tools")
        self.manager.approve_tool("local-tools", "read_file", risk=ActionRisk.READ_ONLY)
        await self.manager.discover_tools("local-tools")
        self.assertEqual(self.manager.approved_tools(), ())
        with self.assertRaises(ToolNotAllowedError):
            await self.manager.call_tool("local-tools", "read_file")


class MCPServerConfigTests(unittest.TestCase):
    def test_stdio_requires_command(self):
        with self.assertRaises(ValueError):
            MCPServerConfig(name="local", transport="stdio")

    def test_remote_server_requires_https(self):
        with self.assertRaises(ValueError):
            MCPServerConfig(name="remote", transport="http", url="http://example.com")

    def test_remote_server_rejects_credentials_and_query(self):
        for url in ("https://user:pass@example.com/mcp", "https://example.com/mcp?token=secret"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                MCPServerConfig(name="remote", transport="http", url=url)

    def test_valid_stdio_config(self):
        config = MCPServerConfig(
            name="filesystem", transport="stdio", command="python",
            args=("-m", "example_server"),
        )
        self.assertEqual(config.command, "python")


if __name__ == "__main__":
    unittest.main()
