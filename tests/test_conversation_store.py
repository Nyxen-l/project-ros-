"""Tests for bounded, atomic local conversation storage."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rose.core.conversation_store import ConversationStore, ConversationStoreError
from rose.core.providers import ChatMessage


class ConversationStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "nested" / "conversation.json"
        self.store = ConversationStore(self.path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_missing_file_loads_as_empty_conversation(self):
        self.assertEqual(self.store.load(), ())

    def test_empty_xdg_data_home_uses_per_user_fallback(self):
        from rose.core.conversation_store import default_conversation_path
        with patch.dict("os.environ", {"XDG_DATA_HOME": ""}):
            path = default_conversation_path()
        self.assertEqual(path, Path.home() / ".local" / "share" / "project-rose" / "conversation.json")

    def test_round_trip_preserves_user_and_assistant_messages(self):
        messages = (ChatMessage("user", "Hello ROSE"), ChatMessage("assistant", "Hello!"))
        self.store.save(messages)
        self.assertEqual(self.store.load(), messages)

    def test_saved_file_is_utf8_json_and_excludes_system_prompt(self):
        self.store.save((ChatMessage("user", "こんにちは"),))
        raw = self.path.read_text(encoding="utf-8")
        self.assertIn("こんにちは", raw)
        self.assertNotIn('"role":"system"', raw)
        self.assertEqual(json.loads(raw)["version"], ConversationStore.VERSION)

    def test_clear_removes_saved_conversation(self):
        self.store.save((ChatMessage("user", "Hello"),))
        self.store.clear()
        self.assertEqual(self.store.load(), ())

    def test_corrupt_json_is_reported(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(ConversationStoreError):
            self.store.load()

    def test_unknown_version_is_rejected(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text('{"version":99,"messages":[]}', encoding="utf-8")
        with self.assertRaises(ConversationStoreError):
            self.store.load()

    def test_invalid_role_is_rejected(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text(
            '{"version":1,"messages":[{"role":"system","content":"secret"}]}',
            encoding="utf-8",
        )
        with self.assertRaises(ConversationStoreError):
            self.store.load()

    def test_oversized_file_is_rejected(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b" " * (ConversationStore.MAX_FILE_BYTES + 1))
        with self.assertRaises(ConversationStoreError):
            self.store.load()

    def test_message_limit_keeps_most_recent_messages(self):
        messages = tuple(ChatMessage("user", str(i)) for i in range(ConversationStore.MAX_MESSAGES + 5))
        self.store.save(messages)
        restored = self.store.load()
        self.assertEqual(len(restored), ConversationStore.MAX_MESSAGES)
        self.assertEqual(restored[0].content, "5")

    def test_save_rejects_system_messages(self):
        with self.assertRaises(ValueError):
            self.store.save((ChatMessage("system", "private prompt"),))

    def test_save_rejects_non_message_values(self):
        with self.assertRaises(TypeError):
            self.store.save(("not a ChatMessage",))

    def test_oversized_save_preserves_previous_conversation(self):
        previous = (ChatMessage("user", "keep this"),)
        self.store.save(previous)
        with self.assertRaises(ConversationStoreError):
            self.store.save((ChatMessage("user", "x" * ConversationStore.MAX_FILE_BYTES),))
        self.assertEqual(self.store.load(), previous)


if __name__ == "__main__":
    unittest.main()
