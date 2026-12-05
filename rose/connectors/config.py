"""Persistent, non-secret connector definitions for the ROSE launcher."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


def default_config_path() -> Path:
    from rose.ui.launcher import project_root
    return project_root() / "connectors.json"


def _validate_remote_url(url: Any) -> str:
    """Accept only credential-free HTTPS MCP URLs safe to persist in plain text."""
    if not isinstance(url, str):
        raise ValueError("Remote MCP connectors require an HTTPS URL.")
    url = url.strip()
    if not url or any(ord(char) < 32 or ord(char) == 127 for char in url):
        raise ValueError("Remote MCP URL must be a valid HTTPS URL.")
    try:
        parsed = urlsplit(url)
        # Accessing .port also validates malformed/out-of-range port values.
        _ = parsed.port
    except ValueError as exc:
        raise ValueError("Remote MCP URL must be a valid HTTPS URL.") from exc
    if (
        parsed.scheme.lower() != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "Remote MCP URL must use HTTPS and must not contain credentials, "
            "query parameters, or fragments. Configure authentication separately."
        )
    return url


def validate_connector(item: dict[str, Any]) -> dict[str, Any]:
    """Validate a connector definition; credentials are intentionally unsupported."""
    if not isinstance(item, dict):
        raise ValueError("Each connector must be an object.")
    name = item.get("name")
    transport = item.get("transport")
    enabled = item.get("enabled", True)
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Connector name must not be empty.")
    if not isinstance(enabled, bool):
        raise ValueError("Connector enabled flag must be boolean.")
    if transport == "stdio":
        command = item.get("command")
        args = item.get("args", [])
        if not isinstance(command, str) or not command.strip():
            raise ValueError("Local MCP connectors need an executable command.")
        if not isinstance(args, list) or not all(isinstance(x, str) for x in args):
            raise ValueError("Local MCP arguments must be a list of strings.")
        return {"name": name.strip(), "transport": "stdio", "command": command.strip(),
                "args": args, "enabled": enabled}
    if transport == "http":
        url = _validate_remote_url(item.get("url"))
        return {"name": name.strip(), "transport": "http", "url": url,
                "enabled": enabled}
    raise ValueError("Connector transport must be stdio or http.")


def load_connector_configs(path: str | Path | None = None) -> list[dict[str, Any]]:
    config_path = Path(path) if path else default_config_path()
    if not config_path.exists():
        return []
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Connector configuration must contain a list.")
    validated = [validate_connector(item) for item in raw]
    names = [item["name"].casefold() for item in validated]
    if len(names) != len(set(names)):
        raise ValueError("Connector names must be unique.")
    return validated


def save_connector_configs(items: list[dict[str, Any]],
                           path: str | Path | None = None) -> None:
    if not isinstance(items, list):
        raise ValueError("Connector configuration must be a list.")
    validated = [validate_connector(item) for item in items]
    names = [item["name"].casefold() for item in validated]
    if len(names) != len(set(names)):
        raise ValueError("Connector names must be unique.")
    config_path = Path(path) if path else default_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(validated, indent=2) + "\n", encoding="utf-8")
