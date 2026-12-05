"""Validated character-engine settings and TOML loading."""
from dataclasses import dataclass
from pathlib import Path
import tomllib

@dataclass(frozen=True, slots=True)
class CharacterConfig:
    enabled: bool = True
    quality: str = "low"
    size: float = 1.0
    position: str = "bottom-right"
    voice_sync: bool = True
    animation_intensity: float = 1.0

    def __post_init__(self) -> None:
        if not isinstance(self.enabled, bool) or not isinstance(self.voice_sync, bool):
            raise TypeError("enabled and voice_sync must be booleans.")
        if self.quality not in {"low", "medium", "high"}:
            raise ValueError("quality must be low, medium, or high.")
        if self.position not in {"bottom-right", "bottom-left", "top-right", "top-left"}:
            raise ValueError("Unsupported HUD anchor.")
        if isinstance(self.size, bool) or not isinstance(self.size, (int, float)) or not 0.25 <= self.size <= 3.0:
            raise ValueError("size must be between 0.25 and 3.0.")
        if isinstance(self.animation_intensity, bool) or not isinstance(self.animation_intensity, (int, float)) or not 0.0 <= self.animation_intensity <= 2.0:
            raise ValueError("animation_intensity must be between 0 and 2.")

def load_character_config(path: str | Path | None = None) -> CharacterConfig:
    """Load validated character settings from the working or project directory."""
    if path is None:
        working_copy = Path.cwd() / "character_config.toml"
        project_copy = Path(__file__).resolve().parents[2] / "character_config.toml"
        config_path = working_copy if working_copy.exists() else project_copy
    else:
        config_path = Path(path)
    if not config_path.exists():
        return CharacterConfig()
    return CharacterConfig(**tomllib.loads(config_path.read_text(encoding="utf-8")))
