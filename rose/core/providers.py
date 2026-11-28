"""Provider-agnostic chat contracts for Project ROSE."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable


MessageRole = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class ChatMessage:
    """One message in a provider-neutral conversation."""

    role: MessageRole
    content: str

    def __post_init__(self) -> None:
        if self.role not in ("system", "user", "assistant"):
            raise ValueError(f"Unsupported chat message role: {self.role!r}")
        if not isinstance(self.content, str):
            raise TypeError("Chat message content must be a string.")
        if not self.content.strip():
            raise ValueError("Chat message content must not be empty.")


@dataclass(frozen=True, slots=True)
class ChatResponse:
    """A completed assistant response returned by an AI provider."""

    content: str
    model: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.content, str):
            raise TypeError("Chat response content must be a string.")
        if not self.content.strip():
            raise ValueError("Chat response content must not be empty.")
        if self.model is not None:
            if not isinstance(self.model, str):
                raise TypeError("Chat response model must be a string or None.")
            if not self.model.strip():
                raise ValueError("Chat response model must not be empty when provided.")


@runtime_checkable
class AIProvider(Protocol):
    """Common interface implemented by remote or local AI providers.

    Implementations should raise ``ProviderError`` when a request cannot be
    completed. This protocol does not perform network requests or load secrets.
    """

    def complete(self, messages: Sequence[ChatMessage]) -> ChatResponse:
        """Return one assistant response for the supplied conversation."""
        ...


class ProviderError(RuntimeError):
    """Base exception for failures reported by an AI provider adapter."""
