"""Provider-neutral conversation orchestration for Project ROSE."""

from collections.abc import Sequence

from rose.core.providers import AIProvider, ChatMessage, ChatResponse, ProviderError


class AssistantSession:
    """Manage one in-memory conversation through any compatible AI provider."""

    def __init__(
        self,
        provider: AIProvider,
        *,
        system_prompt: str | None = None,
    ) -> None:
        if not isinstance(provider, AIProvider):
            raise TypeError("provider must implement the AIProvider contract.")
        if system_prompt is not None and not isinstance(system_prompt, str):
            raise TypeError("The system prompt must be a string or None.")

        self._provider = provider
        self._system_message = (
            ChatMessage("system", system_prompt)
            if system_prompt is not None
            else None
        )
        self._history: list[ChatMessage] = []

    @property
    def history(self) -> tuple[ChatMessage, ...]:
        """Return an immutable snapshot of successful conversation turns."""
        return tuple(self._history)

    def send(self, content: str) -> ChatResponse:
        """Send a user message and record the turn only after provider success.

        If the provider raises an exception or returns an invalid value, the
        existing conversation history is left unchanged.
        """
        user_message = ChatMessage("user", content)
        request_messages: Sequence[ChatMessage] = (
            ((self._system_message,) if self._system_message is not None else ())
            + tuple(self._history)
            + (user_message,)
        )

        response = self._provider.complete(request_messages)
        if not isinstance(response, ChatResponse):
            raise ProviderError("AI provider returned an invalid response.")

        assistant_message = ChatMessage("assistant", response.content)
        self._history.extend((user_message, assistant_message))
        return response

    def reset(self) -> None:
        """Clear conversation turns while retaining the configured system prompt."""
        self._history.clear()
