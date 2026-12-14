"""Public provider adapters and provider-neutral contracts for Project ROSE."""

from rose.core.providers import AIProvider, ChatMessage, ChatResponse, ProviderError
from rose.providers.openai import OpenAIChatProvider

__all__ = [
    "AIProvider",
    "ChatMessage",
    "ChatResponse",
    "OpenAIChatProvider",
    "ProviderError",
]
