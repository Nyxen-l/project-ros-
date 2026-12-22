"""Optional MCP client transports for ROSE.

Install the MCP extra to enable these transports:
    python -m pip install -e ".[mcp]"
"""

from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import AsyncIterator, Mapping
from urllib.parse import urlsplit


@dataclass(frozen=True)
class MCPServerConfig:
    """Connection settings for one explicitly configured MCP server."""

    name: str
    transport: str
    command: str | None = None
    args: tuple[str, ...] = ()
    env: Mapping[str, str] = field(default_factory=dict)
    url: str | None = None
    headers: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("MCP server name cannot be empty.")
        if not isinstance(self.args, tuple) or len(self.args) > 64 or not all(isinstance(x, str) for x in self.args):
            raise TypeError("MCP arguments must be a tuple of at most 64 strings.")
        if not isinstance(self.env, Mapping) or not isinstance(self.headers, Mapping):
            raise TypeError("MCP environment and headers must be mappings.")
        if not isinstance(self.transport, str) or self.transport not in {"stdio", "http"}:
            raise ValueError("MCP transport must be 'stdio' or 'http'.")
        if self.transport == "stdio":
            if not isinstance(self.command, str) or not self.command.strip():
                raise ValueError("stdio MCP servers require an executable command.")
            if any(ord(char) < 32 or ord(char) == 127 for char in self.command):
                raise ValueError("MCP command cannot contain control characters.")
        if self.transport == "http":
            if not isinstance(self.url, str) or len(self.url) > 4096:
                raise ValueError("HTTP MCP servers require a valid HTTPS URL.")
            try:
                parsed = urlsplit(self.url)
                port = parsed.port
            except ValueError as exc:
                raise ValueError("Remote MCP URL is invalid.") from exc
            if (
                parsed.scheme.lower() != "https"
                or not parsed.hostname
                or (port is not None and not 1 <= port <= 65535)
                or parsed.username is not None
                or parsed.password is not None
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("Remote MCP servers require credential-free HTTPS URLs without query or fragment.")
        for key, value in self.env.items():
            if not isinstance(key, str) or not isinstance(value, str):
                raise TypeError("MCP environment values must be strings.")
            if not key or "=" in key or any(ord(char) < 32 or ord(char) == 127 for char in key):
                raise ValueError("MCP environment variable names are invalid.")
        for key, value in self.headers.items():
            if not isinstance(key, str) or not isinstance(value, str):
                raise TypeError("MCP HTTP headers must be strings.")
            if not key or any(char in key + value for char in "\r\n"):
                raise ValueError("MCP HTTP headers cannot contain line breaks.")


def _load_mcp():
    try:
        from mcp import ClientSession
        from mcp.client.stdio import StdioServerParameters, stdio_client
        from mcp.client.streamable_http import streamablehttp_client
    except ImportError as exc:
        raise RuntimeError(
            "MCP support is optional. Install it with: "
            'python -m pip install -e ".[mcp]"'
        ) from exc
    return ClientSession, StdioServerParameters, stdio_client, streamablehttp_client


@asynccontextmanager
async def connect_mcp_stdio(config: MCPServerConfig) -> AsyncIterator[object]:
    """Start and manage a configured local MCP server over stdio."""
    if config.transport != "stdio":
        raise ValueError("connect_mcp_stdio requires a stdio configuration.")
    ClientSession, StdioServerParameters, stdio_client, _ = _load_mcp()
    parameters = StdioServerParameters(
        command=config.command,
        args=list(config.args),
        env=dict(config.env) or None,
    )
    async with stdio_client(parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            yield session


@asynccontextmanager
async def connect_mcp_http(config: MCPServerConfig) -> AsyncIterator[object]:
    """Connect to a remote MCP server using Streamable HTTP over HTTPS."""
    if config.transport != "http":
        raise ValueError("connect_mcp_http requires an HTTP configuration.")
    ClientSession, _, _, streamablehttp_client = _load_mcp()
    async with streamablehttp_client(
        config.url, headers=dict(config.headers) or None
    ) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            yield session
