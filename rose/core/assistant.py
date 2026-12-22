"""Provider-neutral conversation orchestration for Project ROSE."""
from collections.abc import Sequence
from uuid import uuid4

from rose.core.events import AssistantEvent, AssistantEventType, EventBus
from rose.core.providers import AIProvider, ChatMessage, ChatResponse, ProviderError


class AssistantSession:
    """Manage one in-memory conversation through any compatible AI provider."""

    def __init__(
        self,
        provider: AIProvider,
        *,
        system_prompt: str | None = None,
        max_history_turns: int | None = 20,
        event_bus: EventBus | None = None,
    ) -> None:
        if not isinstance(provider, AIProvider):
            raise TypeError("provider must implement the AIProvider contract.")
        if system_prompt is not None and not isinstance(system_prompt, str):
            raise TypeError("The system prompt must be a string or None.")
        if max_history_turns is not None:
            if isinstance(max_history_turns, bool) or not isinstance(max_history_turns, int):
                raise TypeError("The history limit must be a positive integer or None.")
            if max_history_turns < 1:
                raise ValueError("The history limit must be at least one turn.")
        if event_bus is not None and not isinstance(event_bus, EventBus):
            raise TypeError("event_bus must be an EventBus or None.")

        self._provider = provider
        self._event_bus = event_bus
        self._system_message = ChatMessage("system", system_prompt) if system_prompt is not None else None
        self._max_history_turns = max_history_turns
        self._history: list[ChatMessage] = []

    @property
    def history(self) -> tuple[ChatMessage, ...]:
        return tuple(self._history)

    def restore_history(self, messages: Sequence[ChatMessage]) -> None:
        """Replace the in-memory transcript with validated user/assistant turns."""
        if isinstance(messages, (str, bytes)) or not isinstance(messages, Sequence):
            raise TypeError("messages must be a sequence of ChatMessage values.")
        restored = []
        for message in messages:
            if not isinstance(message, ChatMessage):
                raise TypeError("messages must contain only ChatMessage values.")
            if message.role not in ("user", "assistant"):
                raise ValueError("Conversation history cannot contain system messages.")
            restored.append(message)
        if self._max_history_turns is not None:
            restored = restored[-(self._max_history_turns * 2):]
        self._history = restored

    def _publish(self, event_type: AssistantEventType, request_id: str) -> None:
        if self._event_bus is not None:
            self._event_bus.publish(AssistantEvent(event_type, request_id=request_id))

    def send(self, content: str) -> ChatResponse:
        user_message = ChatMessage("user", content)
        request_messages: Sequence[ChatMessage] = (
            ((self._system_message,) if self._system_message is not None else ())
            + tuple(self._history)
            + (user_message,)
        )
        request_id = uuid4().hex
        self._publish(AssistantEventType.REQUEST_RECEIVED, request_id)
        self._publish(AssistantEventType.THINKING, request_id)
        try:
            response = self._provider.complete(request_messages)
            if not isinstance(response, ChatResponse):
                raise ProviderError("AI provider returned an invalid response.")
            assistant_message = ChatMessage("assistant", response.content)
        except Exception:
            self._publish(AssistantEventType.REQUEST_FAILED, request_id)
            raise

        self._history.extend((user_message, assistant_message))
        if self._max_history_turns is not None:
            max_messages = self._max_history_turns * 2
            del self._history[:-max_messages]
        self._publish(AssistantEventType.RESPONSE_READY, request_id)
        return response

    def reset(self) -> None:
        self._history.clear()
