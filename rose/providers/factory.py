"""Factory for the AI brain selected in ROSE settings."""
from collections.abc import Mapping
import os

from rose.core.providers import AIProvider, ProviderError
from rose.providers.ollama import OllamaChatProvider
from rose.providers.openai import OpenAIChatProvider


def create_provider_from_env(
    *, environ: Mapping[str, str] | None = None
) -> AIProvider:
    """Create the configured API or local AI provider."""
    values = os.environ if environ is None else environ
    choice = values.get("ROSE_BRAIN_PROVIDER", "api").strip().lower()
    if choice == "api":
        return OpenAIChatProvider.from_env(environ=values)
    if choice == "local":
        return OllamaChatProvider.from_env(environ=values)
    raise ProviderError("ROSE_BRAIN_PROVIDER must be 'api' or 'local'.")
