"""Translate real ROSE backend events into character states."""
import time
from threading import RLock
from rose.core.events import AssistantEvent, AssistantEventType, EventBus
from rose.character.animation_manager import AnimationManager
from rose.character.character_states import CharacterState
from rose.character.expressions import expression_for
from rose.character.voice_sync import VoiceSynchronizer

class CharacterController:
    def __init__(self, event_bus: EventBus, *, transition_seconds: float = 0.24,
                 error_timeout_seconds: float = 2.5) -> None:
        self.animations = AnimationManager(transition_seconds)
        self.voice = VoiceSynchronizer()
        self._request_id: str | None = None
        self._error_timeout_seconds = max(0.0, float(error_timeout_seconds))
        self._error_until: float | None = None
        self._lock = RLock()
        self._unsubscribe = event_bus.subscribe(self.handle_event)

    @property
    def state(self) -> CharacterState:
        with self._lock:
            if (self.animations.current_state is CharacterState.ERROR and self._error_until is not None
                    and time.monotonic() >= self._error_until):
                self._error_until = None
                self.animations.transition_to(CharacterState.IDLE)
            return self.animations.current_state

    @property
    def expression(self) -> str:
        return expression_for(self.state)

    def close(self) -> None:
        self._unsubscribe()
        self.voice.stop()

    def _transition(self, state: CharacterState) -> None:
        with self._lock:
            self.animations.transition_to(state)
            self._error_until = (time.monotonic() + self._error_timeout_seconds
                                 if state is CharacterState.ERROR else None)
            if state is not CharacterState.SPEAKING:
                self.voice.stop()

    def _matches_request(self, event: AssistantEvent) -> bool:
        return event.request_id is None or self._request_id is None or event.request_id == self._request_id

    def handle_event(self, event: AssistantEvent) -> None:
        kind = event.type
        if kind is AssistantEventType.REQUEST_RECEIVED:
            self._request_id = event.request_id
            self._transition(CharacterState.THINKING)
        elif kind is AssistantEventType.THINKING and self._matches_request(event):
            self._transition(CharacterState.THINKING)
        elif kind is AssistantEventType.RESPONSE_READY and self._matches_request(event):
            self._transition(CharacterState.IDLE)
        elif kind is AssistantEventType.REQUEST_FAILED and self._matches_request(event):
            self._transition(CharacterState.ERROR)
        elif kind is AssistantEventType.MICROPHONE_STARTED:
            self._transition(CharacterState.LISTENING)
        elif kind is AssistantEventType.MICROPHONE_STOPPED:
            self._transition(CharacterState.IDLE)
        elif kind is AssistantEventType.TTS_STARTED:
            self._transition(CharacterState.SPEAKING)
            self.voice.start()
        elif kind is AssistantEventType.TTS_AUDIO_LEVEL and self.state is CharacterState.SPEAKING and event.level is not None:
            self.voice.update_amplitude(event.level)
        elif kind in (AssistantEventType.TTS_FINISHED, AssistantEventType.USER_INTERRUPTED):
            self._transition(CharacterState.IDLE)
        elif kind is AssistantEventType.ACTION_COMPLETED:
            self._transition(CharacterState.HAPPY)
        elif kind is AssistantEventType.CHARACTER_CONFUSED:
            self._transition(CharacterState.CONFUSED)
        elif kind is AssistantEventType.SLEEP_REQUESTED:
            self._transition(CharacterState.SLEEPING)
        elif kind is AssistantEventType.WAKE_REQUESTED:
            self._transition(CharacterState.IDLE)
        elif kind is AssistantEventType.APP_STARTED:
            self._transition(CharacterState.GREETING)
        elif kind is AssistantEventType.APP_STOPPING:
            self._transition(CharacterState.FAREWELL)
