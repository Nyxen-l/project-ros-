"""Canonical character states."""
from enum import StrEnum

class CharacterState(StrEnum):
    IDLE = "idle"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"
    HAPPY = "happy"
    CONFUSED = "confused"
    ERROR = "error"
    SLEEPING = "sleeping"
    GREETING = "greeting"
    FAREWELL = "farewell"
