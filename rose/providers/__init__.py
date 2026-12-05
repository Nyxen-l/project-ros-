"""Concrete AI provider adapters for Project ROSE."""

from rose.providers.ollama import OllamaChatProvider
from rose.providers.openai import OpenAIChatProvider

__all__ = ["OllamaChatProvider", "OpenAIChatProvider"]
