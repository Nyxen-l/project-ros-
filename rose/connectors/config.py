"""Persistent, non-secret connector definitions for the ROSE launcher."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import Any
from urllib.parse import urlsplit


MAX_CONFIG_BYTES = 262_144
MAX_CONNECTORS = 64
MAX_ARGUMENTS = 64


def default_config_path() -> Path:
    from rose.ui.launcher import project_root
    return project_root() / "connectors.json"


def _validate_remote_url(url: Any) -> str:
    """Accept only credential-free HTTPS MCP URLs safe to persist in plain text."""
    if not isinstance(url, str):
        raise ValueError("Remote MCP connectors require an HTTPS URL.")
    url = url.strip()
    if not url or len(url) > 4096 or any(ord(char) < 32 or ord(char) == 127 for char in url):
        raise ValueError("Remote MCP URL must be a valid HTTPS URL.")
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Remote MCP URL must be a valid HTTPS URL.") from exc
    if (
        parsed.scheme.lower() != "https"
        or not parsed.hostname
        or (port is not None and not 1 <= port <= 65535)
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
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        raise ValueError("Connector name must contain 1 to 100 characters.")
    if any(ord(char) < 32 or ord(char) == 127 for char in name):
        raise ValueError("Connector name cannot contain control characters.")
    if not isinstance(enabled, bool):
        raise ValueError("Connector enabled flag must be boolean.")
    if transport == "stdio":
        command = item.get("command")
        args = item.get("args", [])
        if not isinstance(command, str) or not command.strip() or len(command) > 2048:
            raise ValueError("Local MCP connectors need a valid executable command.")
        if any(ord(char) < 32 or ord(char) == 127 for char in command):
            raise ValueError("Local MCP command cannot contain control characters.")
        if not isinstance(args, list) or len(args) > MAX_ARGUMENTS or not all(isinstance(x, str) for x in args):
            raise ValueError("Local MCP arguments must be a list of at most 64 strings.")
        if any(len(arg) > 4096 or any(ord(char) < 32 and char != "\t" for char in arg) for arg in args):
            raise ValueError("Local MCP arguments contain unsupported values.")
        return {"name": name.strip(), "transport": "stdio", "command": command.strip(),
                "args": args, "enabled": enabled}
    if transport == "http":
        url = _validate_remote_url(item.get("url"))
        headers_env = item.get("headers_env", {})
        if not isinstance(headers_env, dict) or len(headers_env) > 16:
            raise ValueError("Remote MCP auth mapping must be an object with at most 16 headers.")
        for header, variable in headers_env.items():
            if (
                not isinstance(header, str) or not header.strip()
                or any(char in header for char in "\\r\\n")
                or not isinstance(variable, str)
                or not variable.strip()
                or not variable.replace("_", "a").isalnum()
                or variable[0].isdigit()
            ):
                raise ValueError("Remote MCP auth must map safe HTTP header names to environment variable names.")
        result = {"name": name.strip(), "transport": "http", "url": url, "enabled": enabled}
        if headers_env:
            result["headers_env"] = headers_env
        return result
    raise ValueError("Connector transport must be stdio or http.")


def _validate_collection(items: Any) -> list[dict[str, Any]]:
    if not isinstance(items, list) or len(items) > MAX_CONNECTORS:
        raise ValueError("Connector configuration must be a list of at most 64 entries.")
    validated = [validate_connector(item) for item in items]
    names = [item["name"].casefold() for item in validated]
    if len(names) != len(set(names)):
        raise ValueError("Connector names must be unique.")
    return validated


def load_connector_configs(path: str | Path | None = None) -> list[dict[str, Any]]:
    config_path = Path(path) if path else default_config_path()
    try:
        if not config_path.exists():
            return []
        if config_path.stat().st_size > MAX_CONFIG_BYTES:
            raise ValueError("Connector configuration exceeds the 256 KiB limit.")
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        return _validate_collection(raw)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("Connector configuration could not be read.") from error


def save_connector_configs(items: list[dict[str, Any]], path: str | Path | None = None) -> None:
    validated = _validate_collection(items)
    config_path = Path(path) if path else default_config_path()
    encoded = json.dumps(validated, indent=2, ensure_ascii=False) + "\n"
    if len(encoded.encode("utf-8")) > MAX_CONFIG_BYTES:
        raise ValueError("Connector configuration exceeds the 256 KiB limit.")
    temporary_path = None
    try:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=config_path.parent,
            prefix=f".{config_path.name}.", suffix=".tmp", delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        if os.name != "nt":
            os.chmod(temporary_path, 0o600)
        os.replace(temporary_path, config_path)
    except OSError as error:
        raise ValueError("Connector configuration could not be saved.") from error
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
