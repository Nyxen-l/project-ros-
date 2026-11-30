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
        max_history_turns: int | None = 20,
    ) -> None:
        if not isinstance(provider, AIProvider):
            raise TypeError("provider must implement the AIProvider contract.")
        if system_prompt is not None and not isinstance(system_prompt, str):
            raise TypeError("The system prompt must be a string or None.")
        if max_history_turns is not None:
            if (
                isinstance(max_history_turns, bool)
                or not isinstance(max_history_turns, int)
            ):
                raise TypeError(
                    "The history limit must be a positive integer or None."
                )
            if max_history_turns < 1:
                raise ValueError("The history limit must be at least one turn.")

        self._provider = provider
        self._system_message = (
            ChatMessage("system", system_prompt)
            if system_prompt is not None
            else None
        )
        self._max_history_turns = max_history_turns
        self._history: list[ChatMessage] = []

    @property
    def history(self) -> tuple[ChatMessage, ...]:
        """Return an immutable snapshot of retained successful conversation turns."""
        return tuple(self._history)

    def send(self, content: str) -> ChatResponse:
        """Send a user message and record the turn only after provider success.

        The configured history limit retains the newest successful exchanges.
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
        if self._max_history_turns is not None:
            max_messages = self._max_history_turns * 2
            del self._history[:-max_messages]
        return response

    def reset(self) -> None:
        """Clear conversation turns while retaining the configured system prompt."""
        self._history.clear()
