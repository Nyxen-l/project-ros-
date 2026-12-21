"""Optional MCP client transports for ROSE.

Install the MCP extra to enable these transports:
    python -m pip install -e ".[mcp]"
"""
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import AsyncIterator, Mapping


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
        if not isinstance(self.args, tuple) or not all(isinstance(x, str) for x in self.args):
            raise TypeError("MCP arguments must be a tuple of strings.")
        if not isinstance(self.env, Mapping) or not isinstance(self.headers, Mapping):
            raise TypeError("MCP environment and headers must be mappings.")
        if self.transport not in {"stdio", "http"}:
            raise ValueError("MCP transport must be 'stdio' or 'http'.")
        if self.transport == "stdio" and not self.command:
            raise ValueError("stdio MCP servers require an executable command.")
        if self.transport == "http" and not self.url:
            raise ValueError("HTTP MCP servers require a URL.")
        if self.transport == "http":
            from urllib.parse import urlparse
            parsed = urlparse(self.url)
            if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
                raise ValueError("Remote MCP servers must use HTTPS without embedded credentials.")
            if parsed.fragment:
                raise ValueError("Remote MCP URLs cannot contain fragments.")
        if any(not isinstance(key, str) or not isinstance(value, str)
               for key, value in self.env.items()):
            raise TypeError("MCP environment values must be strings.")
        if any(not isinstance(key, str) or not isinstance(value, str)
               for key, value in self.headers.items()):
            raise TypeError("MCP HTTP headers must be strings.")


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
async def connect_mcp_stdio(
    config: MCPServerConfig,
) -> AsyncIterator[object]:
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
async def connect_mcp_http(
    config: MCPServerConfig,
) -> AsyncIterator[object]:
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
