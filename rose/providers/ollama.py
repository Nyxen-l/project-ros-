"""Ollama chat adapter for a locally hosted model."""
from collections.abc import Sequence
import json
import math
from urllib.parse import urlsplit
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from rose.core.providers import ChatMessage, ChatResponse, ProviderError


class OllamaChatProvider:
    """Send provider-neutral messages to an Ollama /api/chat endpoint."""

    MAX_RESPONSE_BYTES = 4 * 1024 * 1024

    def __init__(
        self,
        *,
        model: str,
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 30.0,
    ) -> None:
        if not isinstance(model, str) or not model.strip():
            raise ValueError("The Ollama model name must not be empty.")
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("The Ollama base URL must not be empty.")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise TypeError("The request timeout must be a positive finite number.")
        try:
            normalized_timeout = float(timeout)
        except OverflowError:
            raise ValueError("The request timeout must be a positive finite number.") from None
        if not math.isfinite(normalized_timeout) or normalized_timeout <= 0:
            raise ValueError("The request timeout must be a positive finite number.")
        normalized_url = base_url.strip().rstrip("/")
        try:
            parsed_url = urlsplit(normalized_url)
            valid_port = parsed_url.port is None or 1 <= parsed_url.port <= 65535
        except ValueError:
            valid_port = False
            parsed_url = None
        if (
            parsed_url is None
            or parsed_url.scheme not in {"http", "https"}
            or not parsed_url.hostname
            or not valid_port
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise ValueError(
                "The Ollama base URL must be a valid HTTP(S) URL without credentials, query, or fragment."
            )
        self.model = model.strip()
        self.base_url = normalized_url
        self.endpoint = f"{normalized_url}/api/chat"
        self.timeout = normalized_timeout

    def list_models(self) -> tuple[str, ...]:
        """Return installed model names from the local Ollama service."""
        request = Request(f"{self.base_url}/api/tags", method="GET")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw_response = response.read(self.MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            raise ProviderError(f"Ollama model listing failed with HTTP {error.code}.") from None
        except (URLError, TimeoutError, OSError, HTTPException):
            raise ProviderError(
                "Could not connect to the local Ollama service. "
                "Check that Ollama is running and try again."
            ) from None
        if len(raw_response) > self.MAX_RESPONSE_BYTES:
            raise ProviderError("Ollama model listing exceeded the 4 MiB size limit.")
        try:
            data = json.loads(raw_response)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ProviderError("Ollama returned an invalid model-list response.") from None
        if not isinstance(data, dict) or not isinstance(data.get("models"), list):
            raise ProviderError("Ollama model-list response had an unsupported format.")
        names = []
        for item in data["models"]:
            if isinstance(item, dict):
                name = item.get("name")
                if isinstance(name, str) and name.strip():
                    names.append(name.strip())
        return tuple(names)

    def model_is_installed(self) -> bool:
        """Check whether the configured model appears in the local model list."""
        models = self.list_models()
        configured = self.model if ":" in self.model else f"{self.model}:latest"
        installed = {name if ":" in name else f"{name}:latest" for name in models}
        return configured in installed

    def complete(self, messages: Sequence[ChatMessage]) -> ChatResponse:
        """Return one assistant response, rejecting oversized service replies."""
        if isinstance(messages, (str, bytes)) or not isinstance(messages, Sequence):
            raise TypeError("Messages must be a sequence of ChatMessage objects.")
        if not messages:
            raise ValueError("At least one chat message is required.")
        payload_messages = []
        for message in messages:
            if not isinstance(message, ChatMessage):
                raise TypeError("Every message must be a ChatMessage.")
            payload_messages.append({"role": message.role, "content": message.content})
        body = json.dumps(
            {"model": self.model, "messages": payload_messages, "stream": False}
        ).encode("utf-8")
        request = Request(
            self.endpoint,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw_response = response.read(self.MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            raise ProviderError(f"Ollama request failed with HTTP {error.code}.") from None
        except (URLError, TimeoutError, OSError, HTTPException):
            raise ProviderError(
                "Could not connect to the local Ollama service. "
                "Check that Ollama is running and try again."
            ) from None
        if len(raw_response) > self.MAX_RESPONSE_BYTES:
            raise ProviderError("Ollama response exceeded the 4 MiB size limit.")
        try:
            data = json.loads(raw_response)
            content = data["message"]["content"]
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ProviderError("Ollama returned an invalid JSON response.") from None
        except (TypeError, KeyError):
            raise ProviderError("Ollama response did not contain a chat message.") from None
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("Ollama response contained empty or unsupported content.")
        response_model = data.get("model", self.model)
        if not isinstance(response_model, str) or not response_model.strip():
            response_model = self.model
        return ChatResponse(content=content, model=response_model)
