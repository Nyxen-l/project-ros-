"""Expression identifiers selected deterministically from character states."""
from rose.character.character_states import CharacterState

EXPRESSIONS = {
    CharacterState.IDLE: "calm",
    CharacterState.LISTENING: "attentive",
    CharacterState.THINKING: "thoughtful",
    CharacterState.SPEAKING: "speaking",
    CharacterState.HAPPY: "happy",
    CharacterState.CONFUSED: "puzzled",
    CharacterState.ERROR: "concerned",
    CharacterState.SLEEPING: "relaxed",
    CharacterState.GREETING: "welcoming",
    CharacterState.FAREWELL: "goodbye",
}

def expression_for(state: CharacterState) -> str:
    return EXPRESSIONS[state]
