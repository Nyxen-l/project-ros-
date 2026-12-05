"""Thread-safe in-process events shared by ROSE subsystems."""
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from threading import RLock

class AssistantEventType(StrEnum):
    REQUEST_RECEIVED = "request_received"
    THINKING = "thinking"
    RESPONSE_READY = "response_ready"
    REQUEST_FAILED = "request_failed"
    MICROPHONE_STARTED = "microphone_started"
    MICROPHONE_STOPPED = "microphone_stopped"
    TTS_STARTED = "tts_started"
    TTS_AUDIO_LEVEL = "tts_audio_level"
    TTS_FINISHED = "tts_finished"
    USER_INTERRUPTED = "user_interrupted"
    ACTION_COMPLETED = "action_completed"
    CHARACTER_CONFUSED = "character_confused"
    SLEEP_REQUESTED = "sleep_requested"
    WAKE_REQUESTED = "wake_requested"
    APP_STARTED = "app_started"
    APP_STOPPING = "app_stopping"

@dataclass(frozen=True, slots=True)
class AssistantEvent:
    type: AssistantEventType
    request_id: str | None = None
    level: float | None = None

EventHandler = Callable[[AssistantEvent], None]

class EventBus:
    def __init__(self) -> None:
        self._handlers: list[EventHandler] = []
        self._lock = RLock()

    def subscribe(self, handler: EventHandler) -> Callable[[], None]:
        if not callable(handler):
            raise TypeError("Event handler must be callable.")
        with self._lock:
            self._handlers.append(handler)
        def unsubscribe() -> None:
            with self._lock:
                if handler in self._handlers:
                    self._handlers.remove(handler)
        return unsubscribe

    def publish(self, event: AssistantEvent) -> None:
        if not isinstance(event, AssistantEvent):
            raise TypeError("Expected an AssistantEvent.")
        with self._lock:
            handlers = tuple(self._handlers)
        for handler in handlers:
            try:
                handler(event)
            except Exception:
                # Observers must not break the AI request pipeline.
                continue
