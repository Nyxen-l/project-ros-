"""Toolkit-neutral timing for smooth state transitions."""
from dataclasses import dataclass
import time
from rose.character.character_states import CharacterState

@dataclass(frozen=True, slots=True)
class AnimationTransition:
    previous: CharacterState
    current: CharacterState
    progress: float

class AnimationManager:
    def __init__(self, transition_seconds: float = 0.24) -> None:
        if transition_seconds < 0:
            raise ValueError("transition_seconds cannot be negative.")
        self.transition_seconds = transition_seconds
        self._previous = CharacterState.IDLE
        self._current = CharacterState.IDLE
        self._started_at = time.monotonic()

    @property
    def current_state(self) -> CharacterState:
        return self._current

    def transition_to(self, state: CharacterState, *, now: float | None = None) -> None:
        if not isinstance(state, CharacterState):
            raise TypeError("state must be a CharacterState.")
        if state is self._current:
            return
        self._previous, self._current = self._current, state
        self._started_at = time.monotonic() if now is None else now

    def snapshot(self, *, now: float | None = None) -> AnimationTransition:
        current_time = time.monotonic() if now is None else now
        progress = 1.0 if self.transition_seconds == 0 else min(
            1.0, max(0.0, (current_time - self._started_at) / self.transition_seconds)
        )
        return AnimationTransition(self._previous, self._current, progress)
