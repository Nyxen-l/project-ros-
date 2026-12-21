"""OpenAI Chat Completions adapter using only the Python standard library."""

from collections.abc import Mapping, Sequence
import json
import math
import os
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from rose.core.providers import ChatMessage, ChatResponse, ProviderError


class OpenAIChatProvider:
    """Send provider-neutral messages to OpenAI's Chat Completions endpoint.

    The API key is supplied explicitly or read from ``OPENAI_API_KEY``.
    This adapter never prints or includes credentials in raised errors.
    """

    endpoint = "https://api.openai.com/v1/chat/completions"
    MAX_RESPONSE_BYTES = 4 * 1024 * 1024

    def __init__(
        self,
        api_key: str,
        *,
        model: str = "gpt-4o-mini",
        timeout: float = 30.0,
    ) -> None:
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("An OpenAI API key is required.")
        if not isinstance(model, str) or not model.strip():
            raise ValueError("The OpenAI model name must not be empty.")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise TypeError("The request timeout must be a positive finite number.")
        try:
            normalized_timeout = float(timeout)
        except OverflowError:
            raise ValueError(
                "The request timeout must be a positive finite number."
            ) from None
        if not math.isfinite(normalized_timeout) or normalized_timeout <= 0:
            raise ValueError("The request timeout must be a positive finite number.")

        self._api_key = api_key.strip()
        self.model = model.strip()
        self.timeout = normalized_timeout

    @classmethod
    def from_env(
        cls,
        *,
        environ: Mapping[str, str] | None = None,
    ) -> "OpenAIChatProvider":
        """Build a provider from process environment variables.

        ``OPENAI_MODEL`` is optional and defaults to ``gpt-4o-mini``.
        A local .env file is not loaded automatically.
        """
        values = os.environ if environ is None else environ
        if not isinstance(values, Mapping):
            raise ProviderError("OpenAI provider configuration is invalid.")

        api_key = values.get("OPENAI_API_KEY", "")
        model = values.get("OPENAI_MODEL", "gpt-4o-mini")
        raw_timeout = values.get("OPENAI_TIMEOUT_SECONDS", "30")
        if not isinstance(api_key, str) or not api_key.strip():
            raise ProviderError("OPENAI_API_KEY is not configured.")
        if not isinstance(raw_timeout, str):
            raise ProviderError("OpenAI provider configuration is invalid.")

        try:
            timeout = float(raw_timeout)
            return cls(api_key, model=model, timeout=timeout)
        except (TypeError, ValueError, OverflowError):
            raise ProviderError("OpenAI provider configuration is invalid.") from None

    def complete(self, messages: Sequence[ChatMessage]) -> ChatResponse:
        """Request one assistant reply and normalize it to ``ChatResponse``."""
        if isinstance(messages, (str, bytes)) or not isinstance(messages, Sequence):
            raise TypeError("Messages must be a sequence of ChatMessage objects.")
        if not messages:
            raise ValueError("At least one chat message is required.")

        payload_messages: list[dict[str, str]] = []
        for message in messages:
            if not isinstance(message, ChatMessage):
                raise TypeError("Every message must be a ChatMessage.")
            payload_messages.append(
                {"role": message.role, "content": message.content}
            )

        request_body = json.dumps(
            {"model": self.model, "messages": payload_messages}
        ).encode("utf-8")
        request = Request(
            self.endpoint,
            data=request_body,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw_response = response.read(self.MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            raise ProviderError(
                f"OpenAI request failed with HTTP {error.code}."
            ) from None
        except (URLError, TimeoutError, OSError, HTTPException):
            raise ProviderError(
                "Could not connect to OpenAI. Check the network and try again."
            ) from None

        if len(raw_response) > self.MAX_RESPONSE_BYTES:
            raise ProviderError("OpenAI response exceeded the 4 MiB size limit.")
        try:
            data = json.loads(raw_response)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ProviderError("OpenAI returned an invalid JSON response.") from None

        try:
            content = data["choices"][0]["message"]["content"]
        except (TypeError, KeyError, IndexError):
            raise ProviderError(
                "OpenAI response did not contain a chat message."
            ) from None

        if not isinstance(content, str) or not content.strip():
            raise ProviderError(
                "OpenAI response contained empty or unsupported content."
            )

        response_model = data.get("model", self.model)
        if not isinstance(response_model, str) or not response_model.strip():
            response_model = self.model

        return ChatResponse(content=content, model=response_model)
