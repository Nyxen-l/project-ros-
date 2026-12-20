"""Tests for persisted character settings."""
import tempfile
import unittest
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

if __name__ == "__main__":
    unittest.main()
