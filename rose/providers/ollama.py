"""Local Ollama chat provider for Project ROSE.

Requests are restricted to loopback addresses so local mode never silently
sends conversation data to a remote host.
"""
from collections.abc import Mapping, Sequence
import ipaddress
import json
import math
import os
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from rose.core.providers import ChatMessage, ChatResponse, ProviderError


class OllamaChatProvider:
    """Chat with a model served by a local Ollama instance."""

    def __init__(
        self,
        *,
        model: str = "qwen2.5:3b",
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 120.0,
    ) -> None:
        if not isinstance(model, str) or not model.strip():
            raise ValueError("The local model name must not be empty.")
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("The local Ollama URL must not be empty.")
        parsed = urlsplit(base_url.strip())
        if parsed.scheme != "http" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Local AI must use an HTTP URL without credentials.")
        if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
            raise ValueError("Enter the Ollama server base URL, not an API path.")
        hostname = parsed.hostname.lower()
        try:
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            is_loopback = hostname == "localhost"
        if not is_loopback:
            raise ValueError("Local AI only connects to localhost or a loopback IP.")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise TypeError("The request timeout must be a positive finite number.")
        try:
            normalized_timeout = float(timeout)
        except OverflowError:
            raise ValueError("The request timeout must be a positive finite number.") from None
        if not math.isfinite(normalized_timeout) or normalized_timeout <= 0:
            raise ValueError("The request timeout must be a positive finite number.")
        self.model = model.strip()
        self.base_url = base_url.strip().rstrip("/")
        self.timeout = normalized_timeout

    @classmethod
    def from_env(cls, *, environ: Mapping[str, str] | None = None) -> "OllamaChatProvider":
        values = os.environ if environ is None else environ
        try:
            timeout = float(values.get("OLLAMA_TIMEOUT_SECONDS", "120"))
            return cls(
                model=values.get("OLLAMA_MODEL", "qwen2.5:3b"),
                base_url=values.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
                timeout=timeout,
            )
        except (TypeError, ValueError, OverflowError):
            raise ProviderError("Local AI configuration is invalid.") from None

    def complete(self, messages: Sequence[ChatMessage]) -> ChatResponse:
        if isinstance(messages, (str, bytes)) or not isinstance(messages, Sequence):
            raise TypeError("Messages must be a sequence of ChatMessage objects.")
        if not messages:
            raise ValueError("At least one chat message is required.")
        payload_messages = []
        for message in messages:
            if not isinstance(message, ChatMessage):
                raise TypeError("Every message must be a ChatMessage.")
            payload_messages.append({"role": message.role, "content": message.content})
        body = json.dumps({
            "model": self.model,
            "messages": payload_messages,
            "stream": False,
        }).encode("utf-8")
        request = Request(
            self.base_url + "/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
        except HTTPError as error:
            raise ProviderError(
                f"Local AI request failed with HTTP {error.code}. "
                "Check that Ollama is running and the model is available."
            ) from None
        except (URLError, TimeoutError, OSError, HTTPException):
            raise ProviderError(
                "Could not reach local Ollama. Start Ollama and check its local address."
            ) from None
        try:
            data = json.loads(raw)
            content = data["message"]["content"]
        except (UnicodeDecodeError, json.JSONDecodeError, TypeError, KeyError):
            raise ProviderError("Ollama returned an invalid chat response.") from None
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("Ollama returned an empty chat response.")
        return ChatResponse(content=content, model=self.model)
