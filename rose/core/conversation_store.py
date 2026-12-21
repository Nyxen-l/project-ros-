"""Local, bounded persistence for the active ROSE conversation."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from collections.abc import Sequence

from rose.core.providers import ChatMessage


class ConversationStoreError(RuntimeError):
    """Raised when saved conversation data cannot be read or written."""


def default_conversation_path() -> Path:
    """Return a per-user data path without placing chat data in the repo."""
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return root / "ProjectROSE" / "conversation.json"
    if sys_platform() == "darwin":
        return Path.home() / "Library" / "Application Support" / "ProjectROSE" / "conversation.json"
    root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return root / "project-rose" / "conversation.json"


def sys_platform() -> str:
    """Keep platform selection easy to test without importing platform globally."""
    import sys
    return sys.platform


class ConversationStore:
    """Store only user/assistant messages as bounded UTF-8 JSON on this device."""

    VERSION = 1
    MAX_FILE_BYTES = 1_048_576
    MAX_MESSAGES = 40

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else default_conversation_path()

    def load(self) -> tuple[ChatMessage, ...]:
        if not self.path.exists():
            return ()
        try:
            if self.path.stat().st_size > self.MAX_FILE_BYTES:
                raise ConversationStoreError("Saved conversation exceeds the 1 MiB limit.")
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or payload.get("version") != self.VERSION:
                raise ConversationStoreError("Saved conversation format is not supported.")
            rows = payload.get("messages")
            if not isinstance(rows, list) or len(rows) > self.MAX_MESSAGES:
                raise ConversationStoreError("Saved conversation data is invalid.")
            messages = []
            for row in rows:
                if not isinstance(row, dict) or set(row) != {"role", "content"}:
                    raise ConversationStoreError("Saved conversation data is invalid.")
                message = ChatMessage(row["role"], row["content"])
                if message.role not in ("user", "assistant"):
                    raise ConversationStoreError("Saved conversation contains an unsupported role.")
                messages.append(message)
            return tuple(messages)
        except ConversationStoreError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as error:
            raise ConversationStoreError("Saved conversation could not be read.") from error

    def save(self, messages: Sequence[ChatMessage]) -> None:
        if isinstance(messages, (str, bytes)) or not isinstance(messages, Sequence):
            raise TypeError("messages must be a sequence of ChatMessage values.")
        if len(messages) > self.MAX_MESSAGES:
            messages = messages[-self.MAX_MESSAGES:]
        rows = []
        for message in messages:
            if not isinstance(message, ChatMessage):
                raise TypeError("messages must contain only ChatMessage values.")
            if message.role not in ("user", "assistant"):
                raise ValueError("Only user and assistant messages can be saved.")
            rows.append({"role": message.role, "content": message.content})
        encoded = json.dumps(
            {"version": self.VERSION, "messages": rows},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        if len(encoded.encode("utf-8")) > self.MAX_FILE_BYTES:
            raise ConversationStoreError("Conversation is too large to save.")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", dir=self.path.parent,
                    prefix=f".{self.path.name}.", suffix=".tmp", delete=False,
                ) as handle:
                    temporary_path = Path(handle.name)
                    handle.write(encoded)
                    handle.flush()
                    os.fsync(handle.fileno())
                if os.name != "nt":
                    os.chmod(temporary_path, 0o600)
                os.replace(temporary_path, self.path)
            finally:
                if temporary_path is not None:
                    temporary_path.unlink(missing_ok=True)
        except OSError as error:
            raise ConversationStoreError("Conversation could not be saved locally.") from error

    def clear(self) -> None:
        try:
            self.path.unlink(missing_ok=True)
        except OSError as error:
            raise ConversationStoreError("Saved conversation could not be cleared.") from error
