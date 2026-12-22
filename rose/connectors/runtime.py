"""Lifecycle manager for explicitly enabled MCP connector sessions."""

from __future__ import annotations

from contextlib import AsyncExitStack
import os
from dataclasses import dataclass
from typing import Any, Mapping

from rose.connectors.config import validate_connector
from rose.connectors.manager import ConnectorManager
from rose.connectors.mcp import MCPServerConfig, connect_mcp_http, connect_mcp_stdio


@dataclass(frozen=True)
class ConnectorStatus:
    name: str
    connected: bool
    discovered_tools: tuple[str, ...] = ()
    error: str | None = None


class ConnectorRuntime:
    """Connect configured MCP servers without granting tool execution rights.

    Call start only after an explicit user action. Discovery is read-only;
    every discovered tool remains blocked until an application explicitly
    approves it through ConnectorManager.approve_tool.
    """

    def __init__(self, configs: list[Mapping[str, Any]], manager: ConnectorManager | None = None):
        validated = [validate_connector(dict(item)) for item in configs]
        names = [item["name"].casefold() for item in validated]
        if len(names) != len(set(names)):
            raise ValueError("Connector names must be unique.")
        self.configs = tuple(validated)
        self.manager = manager or ConnectorManager()
        self._stack: AsyncExitStack | None = None
        self._statuses: tuple[ConnectorStatus, ...] = ()
        self._attached_servers: set[str] = set()

    @property
    def statuses(self) -> tuple[ConnectorStatus, ...]:
        return self._statuses

    async def start(self) -> tuple[ConnectorStatus, ...]:
        if self._stack is not None:
            return self._statuses
        stack = AsyncExitStack()
        await stack.__aenter__()
        statuses: list[ConnectorStatus] = []
        try:
            for item in self.configs:
                if not item.get("enabled", True):
                    continue
                name = str(item.get("name", "")).strip()
                attached = False
                try:
                    if item.get("transport") == "stdio":
                        config = MCPServerConfig(
                            name=name,
                            transport="stdio",
                            command=item.get("command"),
                            args=tuple(item.get("args", ())),
                        )
                        session = await stack.enter_async_context(connect_mcp_stdio(config))
                    elif item.get("transport") == "http":
                        headers = {}
                        for header, variable in item.get("headers_env", {}).items():
                            value = os.environ.get(variable)
                            if not value:
                                raise ValueError("A required connector auth environment variable is not set.")
                            headers[header] = value
                        config = MCPServerConfig(
                            name=name,
                            transport="http",
                            url=item.get("url"),
                            headers=headers,
                        )
                        session = await stack.enter_async_context(connect_mcp_http(config))
                    else:
                        raise ValueError("unsupported transport")
                    self.manager.attach(name, session)
                    attached = True
                    self._attached_servers.add(name)
                    tools = await self.manager.discover_tools(name)
                    names = tuple(
                        str(getattr(tool, "name", ""))
                        for tool in tools
                        if isinstance(getattr(tool, "name", None), str)
                    )
                    statuses.append(ConnectorStatus(name, True, names))
                except Exception as error:
                    if attached:
                        self.manager.detach(name)
                        self._attached_servers.discard(name)
                    statuses.append(ConnectorStatus(name, False, error=type(error).__name__))
            self._stack = stack
            self._statuses = tuple(statuses)
            return self._statuses
        except BaseException:
            await stack.aclose()
            raise

    async def close(self) -> None:
        if self._stack is None:
            return
        for server in tuple(self._attached_servers):
            self.manager.detach(server)
        self._attached_servers.clear()
        stack, self._stack = self._stack, None
        self._statuses = ()
        await stack.aclose()
