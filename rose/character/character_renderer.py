"""Toolkit-neutral frame contract for a future PyQt6 HUD renderer."""
from dataclasses import dataclass
from rose.character.character_controller import CharacterController
from rose.character.character_states import CharacterState

@dataclass(frozen=True, slots=True)
class CharacterFrame:
    state: CharacterState
    previous_state: CharacterState
    expression: str
    transition_progress: float
    mouth_open: float

class CharacterRenderer:
    def __init__(self, controller: CharacterController) -> None:
        self.controller = controller

    def render(self, *, now: float | None = None) -> CharacterFrame:
        transition = self.controller.animations.snapshot(now=now)
        return CharacterFrame(
            state=transition.current,
            previous_state=transition.previous,
            expression=self.controller.expression,
            transition_progress=transition.progress,
            mouth_open=self.controller.voice.mouth_open,
        )
