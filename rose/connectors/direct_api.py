"""Explicitly configured direct REST API connector for ROSE."""
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.parse import urljoin, urlparse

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
        if not self.name.strip():
            raise ValueError("API operation name cannot be empty.")
        if self.method.upper() not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
            raise ValueError("Unsupported API method.")
        if not self.path.startswith("/") or self.path.startswith("//"):
            raise ValueError("API paths must be absolute paths on the configured host.")
        if ".." in self.path.split("/"):
            raise ValueError("API paths cannot traverse parent directories.")
        if not isinstance(self.risk, ActionRisk):
            raise TypeError("risk must be an ActionRisk value.")


class DirectAPIConnector:
    """A small REST adapter whose host and operations are fixed by configuration.

    Credentials are supplied as runtime headers and should be loaded from the
    user's environment or OS credential store. The connector never persists
    them. Permission checks remain the responsibility of ConnectorManager.
    """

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
        parsed = urlparse(base_url)
        if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
            raise ValueError("Direct API connectors require an HTTPS URL without embedded credentials.")
        if parsed.query or parsed.fragment:
            raise ValueError("Base URL cannot contain a query or fragment.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Connector name cannot be empty.")
        if timeout <= 0:
            raise ValueError("Timeout must be positive.")
        self.name = name
        self.base_url = base_url.rstrip("/") + "/"
        self.endpoints = {endpoint.name: endpoint for endpoint in endpoints}
        if len(self.endpoints) != len(endpoints):
            raise ValueError("API operation names must be unique.")
        self.headers = dict(headers or {})
        if any(not isinstance(k, str) or not isinstance(v, str)
               for k, v in self.headers.items()):
            raise TypeError("API headers must be strings.")
        self.timeout = timeout

    async def list_tools(self) -> Any:
        """Return operation metadata in an MCP-like shape for shared tooling."""
        from types import SimpleNamespace
        return SimpleNamespace(tools=[
            SimpleNamespace(
                name=endpoint.name,
                description=endpoint.description,
                risk=endpoint.risk.value,
            )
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
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.request(
                endpoint.method.upper(),
                url,
                headers=self.headers,
                params=arguments if endpoint.method.upper() == "GET" else None,
                json=arguments if endpoint.method.upper() != "GET" else None,
            )
            response.raise_for_status()
            if not response.content:
                return {"status_code": response.status_code}
            try:
                return response.json()
            except ValueError:
                return {"status_code": response.status_code, "text": response.text}
