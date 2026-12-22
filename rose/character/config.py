"""Validated character-engine settings and TOML loading."""
from dataclasses import dataclass
from pathlib import Path
import logging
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
    """Load settings safely; invalid files fall back to defaults."""
    if path is None:
        project_root = Path(__file__).resolve().parents[2]
        candidates = (
            Path.cwd() / "character_config.local.toml",
            Path.cwd() / "character_config.toml",
            project_root / "character_config.local.toml",
            project_root / "character_config.toml",
        )
        config_path = next((candidate for candidate in candidates if candidate.exists()), candidates[-1])
    else:
        config_path = Path(path)
    if not config_path.exists():
        return CharacterConfig()
    try:
        data = tomllib.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("configuration root must be a table")
        return CharacterConfig(**data)
    except (OSError, UnicodeError, tomllib.TOMLDecodeError, TypeError, ValueError) as error:
        logging.getLogger(__name__).warning("Ignoring invalid character settings at %s: %s", config_path, error)
        return CharacterConfig()
