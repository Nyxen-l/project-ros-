"""Read installed model identifiers from an Ollama-compatible local server."""
import json
import math
from urllib.error import HTTPError, URLError
from urllib.request import Request

from rose.core.providers import ProviderError
from rose.providers.local_http import urlopen
from rose.providers.ollama import OllamaChatProvider


MAX_RESPONSE_BYTES = 1024 * 1024


def list_ollama_models(
    base_url: str = "http://127.0.0.1:11434",
    *,
    timeout: float = 3.0,
) -> tuple[str, ...]:
    """Return model IDs reported by the configured Ollama server.

    This is a read-only request to the server's OpenAI-compatible model-list
    endpoint. It never downloads, starts, or deletes a model.
    """
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise TypeError("The request timeout must be a positive finite number.")
    try:
        normalized_timeout = float(timeout)
    except OverflowError:
        raise ValueError("The request timeout must be a positive finite number.") from None
    if not math.isfinite(normalized_timeout) or normalized_timeout <= 0:
        raise ValueError("The request timeout must be a positive finite number.")

    # Reuse the chat adapter's URL validation without making a network request.
    validated = OllamaChatProvider(
        model="model-discovery-validation",
        base_url=base_url,
        timeout=normalized_timeout,
    )
    server_url = validated.endpoint.removesuffix("/api/chat")
    request = Request(
        f"{server_url}/v1/models",
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=normalized_timeout) as response:
            raw_response = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as error:
        raise ProviderError(
            f"Ollama model discovery failed with HTTP {error.code}."
        ) from None
    except (URLError, TimeoutError, OSError):
        raise ProviderError(
            "Could not connect to the configured Ollama service. "
            "Check that it is running and try again."
        ) from None

    if len(raw_response) > MAX_RESPONSE_BYTES:
        raise ProviderError("Ollama model list exceeded the 1 MiB response limit.")
    try:
        payload = json.loads(raw_response)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("Ollama returned an invalid model-list response.") from None

    if not isinstance(payload, dict) or payload.get("object") != "list":
        raise ProviderError("Ollama returned an unsupported model-list response.")
    models = payload.get("data")
    if not isinstance(models, list):
        raise ProviderError("Ollama model-list response did not contain a model list.")

    names: list[str] = []
    seen: set[str] = set()
    for item in models:
        if not isinstance(item, dict):
            raise ProviderError("Ollama returned an invalid model entry.")
        name = item.get("id")
        if not isinstance(name, str) or not name.strip():
            raise ProviderError("Ollama returned a model without a valid identifier.")
        clean_name = name.strip()
        if clean_name not in seen:
            seen.add(clean_name)
            names.append(clean_name)
    return tuple(names)
