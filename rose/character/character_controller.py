"""Translate real ROSE backend events into character states."""
from collections.abc import Callable
from rose.core.events import AssistantEvent, AssistantEventType, EventBus
from rose.character.animation_manager import AnimationManager
from rose.character.character_states import CharacterState
from rose.character.expressions import expression_for
from rose.character.voice_sync import VoiceSynchronizer

class CharacterController:
    def __init__(
        self,
        event_bus: EventBus,
        *,
        transition_seconds: float = 0.24,
        event_dispatcher: Callable[[AssistantEvent], None] | None = None,
    ) -> None:
        self.animations = AnimationManager(transition_seconds)
        self.voice = VoiceSynchronizer()
        self._request_id: str | None = None
        if event_dispatcher is not None and not callable(event_dispatcher):
            raise TypeError("event_dispatcher must be callable or None.")
        # GUI integrations can enqueue events onto their UI thread before the
        # controller mutates animation and voice state. The default remains
        # synchronous for the toolkit-neutral engine and its tests.
        dispatcher = self.handle_event if event_dispatcher is None else event_dispatcher
        self._unsubscribe = event_bus.subscribe(dispatcher)

    @property
    def state(self) -> CharacterState:
        return self.animations.current_state

    @property
    def expression(self) -> str:
        return expression_for(self.state)

    def close(self) -> None:
        self._unsubscribe()
        self.voice.stop()

    def _transition(self, state: CharacterState) -> None:
        self.animations.transition_to(state)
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
