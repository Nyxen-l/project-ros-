"""Tests for persisted character settings."""
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from rose.character.config import CharacterConfig, load_character_config

class CharacterConfigTests(unittest.TestCase):
    def test_missing_file_uses_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            config = load_character_config(Path(directory) / "missing.toml")
        self.assertEqual(config, CharacterConfig())

    def test_loads_valid_toml(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "character.toml"
            path.write_text(
                'enabled = true\nquality = "medium"\nsize = 1.25\n'
                'position = "top-left"\nvoice_sync = false\nanimation_intensity = 0.7\n',
                encoding="utf-8",
            )
            config = load_character_config(path)
        self.assertEqual(config.quality, "medium")
        self.assertEqual(config.size, 1.25)
        self.assertEqual(config.position, "top-left")
        self.assertFalse(config.voice_sync)

    def test_invalid_toml_settings_fall_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "character.toml"
            path.write_text('quality = "ultra"\n', encoding="utf-8")
            self.assertEqual(load_character_config(path), CharacterConfig())

    def test_corrupt_toml_falls_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "character.toml"
            path.write_text('enabled = [', encoding="utf-8")
            self.assertEqual(load_character_config(path), CharacterConfig())

    def test_user_local_settings_take_precedence_over_starter_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "character_config.local.toml").write_text('quality = "high"\n', encoding="utf-8")
            (root / "character_config.toml").write_text('quality = "low"\n', encoding="utf-8")
            with patch("pathlib.Path.cwd", return_value=root):
                config = load_character_config()
        self.assertEqual(config.quality, "high")

    def test_starter_settings_are_used_when_no_local_override_exists(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "character_config.toml").write_text('quality = "medium"\n', encoding="utf-8")
            with patch("pathlib.Path.cwd", return_value=root):
                config = load_character_config()
        self.assertEqual(config.quality, "medium")

if __name__ == "__main__":
    unittest.main()
