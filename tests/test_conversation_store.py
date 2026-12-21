"""Tests for bounded, atomic local conversation storage."""

import json
import tempfile
import unittest
from pathlib import Path

from rose.core.conversation_store import (
    ConversationStore,
    ConversationStoreError,
    default_conversation_path,
)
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

    def test_round_trip_preserves_user_and_assistant_messages(self):
        messages = (
            ChatMessage("user", "Hello ROSE"),
            ChatMessage("assistant", "Hello!"),
        )
        self.store.save(messages)
        self.assertEqual(self.store.load(), messages)

    def test_saved_file_is_utf8_json_and_contains_no_system_prompt(self):
        self.store.save((ChatMessage("user", "こんにちは"),))
        raw = self.path.read_text(encoding="utf-8")
        self.assertIn("こんにちは", raw)
        self.assertNotIn("system", raw)
        self.assertEqual(json.loads(raw)["version"], ConversationStore.VERSION)

    def test_clear_removes_saved_conversation(self):
        self.store.save((ChatMessage("user", "Hello"),))
        self.store.clear()
        self.assertEqual(self.store.load(), ())

    def test_corrupt_json_is_reported_without_crashing_the_app(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(ConversationStoreError):
            self.store.load()

    def test_unknown_version_is_rejected(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text('{"version":99,"messages":[]}', encoding="utf-8")
        with self.assertRaises(ConversationStoreError):
            self.store.load()

    def test_invalid_message_roles_are_rejected(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text(
            '{"version":1,"messages":[{"role":"system","content":"secret prompt"}]}',
            encoding="utf-8",
        )
        with self.assertRaises(ConversationStoreError):
            self.store.load()

    def test_oversized_file_is_rejected_before_json_parsing(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b" " * (ConversationStore.MAX_FILE_BYTES + 1))
        with self.assertRaisesRegex(ConversationStoreError, "1 MiB"):
            self.store.load()

    def test_save_rejects_non_message_values(self):
        with self.assertRaises(TypeError):
            self.store.save(("not a message",))

    def test_save_keeps_only_the_newest_bounded_messages(self):
        messages = tuple(
            ChatMessage("user" if index % 2 == 0 else "assistant", f"message {index}")
            for index in range(ConversationStore.MAX_MESSAGES + 4)
        )
        self.store.save(messages)
        restored = self.store.load()
        self.assertEqual(len(restored), ConversationStore.MAX_MESSAGES)
        self.assertEqual(restored[0], messages[4])
        self.assertEqual(restored[-1], messages[-1])

    def test_save_rejects_system_messages(self):
        with self.assertRaises(ValueError):
            self.store.save((ChatMessage("system", "private prompt"),))

    def test_default_path_is_outside_the_project_repository(self):
        self.assertNotEqual(default_conversation_path().name, "launcher_settings.toml")
        self.assertEqual(default_conversation_path().name, "conversation.json")


if __name__ == "__main__":
    unittest.main()
