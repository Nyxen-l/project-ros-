"""Permission-first registry for tools exposed by external connectors."""

from dataclasses import dataclass
from typing import Any, Protocol

from rose.core.safety import ActionRisk, evaluate_action


class ToolSession(Protocol):
    async def list_tools(self) -> Any: ...
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any: ...


class ToolNotAllowedError(PermissionError):
    """Raised when a connector tool is not explicitly approved by policy."""


@dataclass(frozen=True)
class ConnectorTool:
    """A tool explicitly approved for discovery and use by ROSE."""

    server: str
    name: str
    risk: ActionRisk
    description: str = ""


class ConnectorManager:
    """Manage live connector sessions and explicit per-tool permissions.

    Registering a server never grants its tools permission to execute. Each
    tool must be discovered and explicitly allowlisted with a risk
    classification. Unknown and destructive tools remain blocked.
    """

    def __init__(self) -> None:
        self._sessions: dict[str, ToolSession] = {}
        self._tools: dict[tuple[str, str], ConnectorTool] = {}
        self._discovered: dict[str, set[str]] = {}

    @property
    def servers(self) -> tuple[str, ...]:
        return tuple(sorted(self._sessions))

    def attach(self, server: str, session: ToolSession) -> None:
        self._validate_server_name(server)
        if server in self._sessions:
            raise ValueError(f"Connector server {server!r} is already attached.")
        self._sessions[server] = session
        self._discovered[server] = set()

    def detach(self, server: str) -> None:
        self._sessions.pop(server, None)
        self._discovered.pop(server, None)
        for key in tuple(self._tools):
            if key[0] == server:
                del self._tools[key]

    def approve_tool(
        self, server: str, name: str, *, risk: ActionRisk, description: str = ""
    ) -> ConnectorTool:
        if server not in self._sessions:
            raise KeyError(f"Connector server {server!r} is not attached.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Tool name must be a non-empty string.")
        if name not in self._discovered.get(server, set()):
            raise ValueError("A tool must be discovered before it can be approved.")
        if not isinstance(risk, ActionRisk):
            raise TypeError("risk must be an ActionRisk value.")
        if risk is ActionRisk.UNKNOWN:
            raise ValueError("Unknown-risk tools cannot be allowlisted.")
        if not isinstance(description, str):
            raise TypeError("Tool description must be a string.")
        tool = ConnectorTool(server, name, risk, description)
        self._tools[(server, name)] = tool
        return tool

    def approved_tools(self) -> tuple[ConnectorTool, ...]:
        return tuple(self._tools[key] for key in sorted(self._tools))

    async def discover_tools(self, server: str) -> tuple[Any, ...]:
        """Return server tool metadata; discovery does not grant execution."""
        session = self._require_session(server)
        result = await session.list_tools()
        tools = tuple(getattr(result, "tools", ()))
        # Tool inventories can change between sessions; require fresh approval
        # after every discovery refresh rather than retaining stale permissions.
        for key in tuple(self._tools):
            if key[0] == server:
                del self._tools[key]
        self._discovered[server] = {
            tool.name for tool in tools
            if isinstance(getattr(tool, "name", None), str) and tool.name
        }
        return tools

    async def call_tool(
        self,
        server: str,
        name: str,
        arguments: dict[str, Any] | None = None,
        *,
        confirmed: bool = False,
    ) -> Any:
        session = self._require_session(server)
        tool = self._tools.get((server, name))
        if tool is None:
            raise ToolNotAllowedError(
                f"Tool {server}.{name} has not been explicitly approved."
            )
        decision = evaluate_action(tool.risk, confirmed=confirmed)
        if not decision.allowed:
            raise ToolNotAllowedError(decision.reason)
        if arguments is not None and not isinstance(arguments, dict):
            raise TypeError("Tool arguments must be a dictionary.")
        return await session.call_tool(name, arguments or {})

    def _require_session(self, server: str) -> ToolSession:
        try:
            return self._sessions[server]
        except KeyError as exc:
            raise KeyError(f"Connector server {server!r} is not attached.") from exc

    @staticmethod
    def _validate_server_name(server: str) -> None:
        if not isinstance(server, str) or not server.strip():
            raise ValueError("Connector server name must be a non-empty string.")
