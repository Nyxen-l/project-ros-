"""Small factory for selecting a configured ROSE AI provider."""

from collections.abc import Mapping
import os

from rose.core.providers import AIProvider, ProviderError
from rose.providers.ollama import OllamaChatProvider
from rose.providers.openai import OpenAIChatProvider


def create_provider(
    provider_name: str,
    *,
    model: str | None = None,
    base_url: str = "http://127.0.0.1:11434",
    environ: Mapping[str, str] | None = None,
) -> AIProvider:
    """Create an OpenAI or Ollama adapter without persisting credentials.

    OpenAI credentials are read only from the supplied mapping or process
    environment. The Ollama adapter requires no API key.
    """
    if not isinstance(provider_name, str):
        raise TypeError("Provider name must be a string.")
    name = provider_name.strip().lower()
    if name == "ollama":
        if model is None:
            raise ProviderError("A local Ollama model must be selected.")
        return OllamaChatProvider(model=model, base_url=base_url)
    if name == "openai":
        values = os.environ if environ is None else environ
        if not isinstance(values, Mapping):
            raise ProviderError("OpenAI provider configuration is invalid.")
        configured = dict(values)
        if model is not None:
            configured["OPENAI_MODEL"] = model
        return OpenAIChatProvider.from_env(environ=configured)
    raise ProviderError("Unknown AI provider. Choose 'openai' or 'ollama'.")
