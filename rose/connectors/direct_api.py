"""Explicitly configured direct REST API connector for ROSE."""

from dataclasses import dataclass
import math
from typing import Any, Mapping
from urllib.parse import unquote, urljoin, urlsplit

from rose.core.safety import ActionRisk


@dataclass(frozen=True)
class DirectAPIEndpoint:
    """One fixed API operation exposed as a named connector tool."""

    name: str
    method: str
    path: str
    risk: ActionRisk
    description: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("API operation name cannot be empty.")
        if not isinstance(self.method, str) or self.method.upper() not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
            raise ValueError("Unsupported API method.")
        if not isinstance(self.path, str) or not self.path.startswith("/") or self.path.startswith("//"):
            raise ValueError("API paths must be absolute paths on the configured host.")
        parsed = urlsplit(self.path)
        decoded_segments = [unquote(part) for part in parsed.path.split("/")]
        if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment:
            raise ValueError("API paths cannot contain a host, query, or fragment.")
        if any(part in {".", ".."} for part in decoded_segments) or "\\" in self.path:
            raise ValueError("API paths cannot traverse parent directories.")
        if any(ord(char) < 32 or ord(char) == 127 for char in self.path):
            raise ValueError("API paths cannot contain control characters.")
        if not isinstance(self.risk, ActionRisk):
            raise TypeError("risk must be an ActionRisk value.")
        if not isinstance(self.description, str):
            raise TypeError("API operation description must be a string.")
        object.__setattr__(self, "method", self.method.upper())


class DirectAPIConnector:
    """A REST adapter whose host and operations are fixed by configuration.

    Credentials are supplied as runtime headers and should be loaded from the
    user's environment or OS credential store. They are never persisted here.
    Permission checks remain the responsibility of ConnectorManager.
    """

    MAX_RESPONSE_BYTES = 1_048_576

    def __init__(
        self,
        *,
        name: str,
        base_url: str,
        endpoints: tuple[DirectAPIEndpoint, ...],
        headers: Mapping[str, str] | None = None,
        timeout: float = 15.0,
    ) -> None:
        if not isinstance(base_url, str):
            raise TypeError("Direct API base URL must be a string.")
        try:
            parsed = urlsplit(base_url)
            port = parsed.port
        except ValueError as exc:
            raise ValueError("Direct API base URL is invalid.") from exc
        if (
            parsed.scheme.lower() != "https"
            or not parsed.hostname
            or (port is not None and not 1 <= port <= 65535)
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Direct API connectors require an HTTPS URL without embedded credentials.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Connector name cannot be empty.")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise TypeError("Timeout must be a positive finite number.")
        try:
            normalized_timeout = float(timeout)
        except OverflowError:
            raise ValueError("Timeout must be a positive finite number.") from None
        if not math.isfinite(normalized_timeout) or normalized_timeout <= 0:
            raise ValueError("Timeout must be a positive finite number.")
        if not isinstance(endpoints, tuple) or not all(isinstance(x, DirectAPIEndpoint) for x in endpoints):
            raise TypeError("endpoints must be a tuple of DirectAPIEndpoint values.")
        self.name = name.strip()
        self.base_url = base_url.rstrip("/") + "/"
        self.endpoints = {endpoint.name: endpoint for endpoint in endpoints}
        if len(self.endpoints) != len(endpoints):
            raise ValueError("API operation names must be unique.")
        self.headers = dict(headers or {})
        if any(
            not isinstance(k, str) or not isinstance(v, str)
            or not k or any(char in k + v for char in "\r\n")
            for k, v in self.headers.items()
        ):
            raise TypeError("API headers must be safe strings.")
        self.timeout = normalized_timeout

    async def list_tools(self) -> Any:
        """Return operation metadata in an MCP-like shape for shared tooling."""
        from types import SimpleNamespace
        return SimpleNamespace(tools=[
            SimpleNamespace(name=endpoint.name, description=endpoint.description, risk=endpoint.risk.value)
            for endpoint in self.endpoints.values()
        ])

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        """Call one configured endpoint; callers must pass through policy first."""
        try:
            import httpx
        except ImportError as exc:
            raise RuntimeError(
                'Direct REST support is optional. Install with: pip install -e ".[connectors]"'
            ) from exc
        try:
            endpoint = self.endpoints[name]
        except KeyError as exc:
            raise KeyError(f"API operation {name!r} is not configured.") from exc
        if not isinstance(arguments, dict):
            raise TypeError("API operation arguments must be a dictionary.")
        url = urljoin(self.base_url, endpoint.path.lstrip("/"))
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=False) as client:
            async with client.stream(
                endpoint.method,
                url,
                headers=self.headers,
                params=arguments if endpoint.method == "GET" else None,
                json=arguments if endpoint.method != "GET" else None,
            ) as response:
                response.raise_for_status()
                chunks = []
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > self.MAX_RESPONSE_BYTES:
                        raise RuntimeError("Direct API response exceeded the 1 MiB limit.")
                    chunks.append(chunk)
                raw = b"".join(chunks)
                if not raw:
                    return {"status_code": response.status_code}
                try:
                    import json
                    return json.loads(raw)
                except (ValueError, UnicodeDecodeError):
                    return {"status_code": response.status_code, "text": raw.decode("utf-8", errors="replace")}
