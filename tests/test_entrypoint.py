"""Tests for the ROSE bootstrap and launcher preferences."""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from rose import __version__
from rose.core.assistant import AssistantSession
from rose.core.providers import ChatMessage, ChatResponse, ProviderError
from rose.__main__ import main, run_chat
from rose.ui.launcher import (
    load_launcher_settings, save_launcher_settings, start_desktop_process,
)


class FakeProvider:
    def __init__(self):
        self.calls = []

    def complete(self, messages):
        self.calls.append(tuple(messages))
        return ChatResponse("Hello from the test provider.", "fake")


class FailingOnceProvider:
    def __init__(self):
        self.calls = 0

    def complete(self, messages):
        self.calls += 1
        if self.calls == 1:
            raise ProviderError("private provider detail")
        return ChatResponse("Recovered.", "fake")


class EntrypointTests(unittest.TestCase):
    def test_default_command_keeps_bootstrap_status(self):
        output = []
        self.assertEqual(main([], output_fn=output.append), 0)
        self.assertIn("Run with --launcher", output[0])

    def test_version_flag_prints_package_version(self):
        output = io.StringIO()
        with redirect_stdout(output):
            with self.assertRaises(SystemExit) as raised:
                main(["--version"])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn(__version__, output.getvalue())

    def test_chat_uses_configured_provider_and_conversation_session(self):
        provider, output = FakeProvider(), []
        prompts = iter(["  Hello ROSE  ", "/quit"])
        with patch("rose.__main__.OpenAIChatProvider.from_env", return_value=provider):
            result = main(["--chat"], input_fn=lambda prompt: next(prompts),
                          output_fn=output.append, error_fn=output.append)
        self.assertEqual(result, 0)
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(provider.calls[0][-1], ChatMessage("user", "Hello ROSE"))
        self.assertIn("ROSE: Hello from the test provider.", output)
        self.assertEqual(provider.calls[0][0].role, "system")

    def test_missing_provider_configuration_fails_without_entering_chat(self):
        errors = []
        with patch("rose.__main__.OpenAIChatProvider.from_env",
                   side_effect=ProviderError("OPENAI_API_KEY is not configured.")):
            result = main(["--chat"], error_fn=errors.append)
        self.assertEqual(result, 2)
        self.assertIn("OPENAI_API_KEY is not configured", errors[0])

    def test_provider_failure_is_safe_and_chat_can_continue(self):
        session, output = AssistantSession(FailingOnceProvider()), []
        prompts = iter(["First", "Second", "/exit"])
        self.assertEqual(run_chat(session, input_fn=lambda prompt: next(prompts),
                                  output_fn=output.append), 0)
        self.assertTrue(any("couldn't get a response" in line for line in output))
        self.assertIn("ROSE: Recovered.", output)
        self.assertFalse(any("private provider detail" in line for line in output))

    def test_desktop_reads_one_launch_key_from_stdin_not_environment(self):
        with patch.dict(os.environ, {"ROSE_API_KEY_STDIN": "1"}, clear=False):
            with patch("sys.stdin", io.StringIO("pipe-secret\\n")):
                with patch("rose.ui.desktop.launch_desktop", return_value=0) as launch:
                    self.assertEqual(main(["--desktop"]), 0)
        launch.assert_called_once_with(api_key="pipe-secret")
        self.assertNotIn("ROSE_API_KEY_STDIN", os.environ)

    def test_empty_input_is_ignored_and_eof_closes_cleanly(self):
        session, output = AssistantSession(FakeProvider()), []
        prompts = iter(["   ", ""])

        def next_prompt(prompt):
            try:
                return next(prompts)
            except StopIteration:
                raise EOFError

        self.assertEqual(run_chat(session, input_fn=next_prompt, output_fn=output.append), 0)
        self.assertEqual(session.history, ())
        self.assertTrue(any("ROSE: Chat closed." in line for line in output))


class LauncherSettingsTests(unittest.TestCase):
    def test_launcher_sends_entered_key_over_stdin_not_child_environment(self):
        class FakePipe:
            def __init__(self):
                self.value = ""
                self.closed = False
            def write(self, value):
                self.value += value
            def flush(self):
                pass
            def close(self):
                self.closed = True

        class FakeProcess:
            def __init__(self):
                self.stdin = FakePipe()
                self.terminated = False
            def terminate(self):
                self.terminated = True

        process = FakeProcess()
        captured = {}
        def fake_popen(command, **kwargs):
            captured["command"] = command
            captured.update(kwargs)
            return process

        with patch.dict(os.environ, {"OPENAI_API_KEY": "parent-key"}, clear=False):
            result = start_desktop_process(
                ".", "gpt-4o-mini", "typed-secret", popen_factory=fake_popen
            )
        self.assertIs(result, process)
        self.assertEqual(process.stdin.value, "typed-secret\\n")
        self.assertTrue(process.stdin.closed)
        self.assertEqual(captured["stdin"], __import__("subprocess").PIPE)
        self.assertTrue(captured["text"])
        self.assertEqual(captured["env"]["ROSE_API_KEY_STDIN"], "1")
        self.assertNotIn("OPENAI_API_KEY", captured["env"])
        self.assertNotIn("typed-secret", repr(captured["env"]))


    def test_launcher_preferences_round_trip_without_credentials(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "launcher_settings.toml"
            save_launcher_settings("gpt-4o", path)
            self.assertEqual(load_launcher_settings(path), {"model": "gpt-4o"})
            self.assertNotIn("API_KEY", path.read_text(encoding="utf-8"))

    def test_invalid_model_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                save_launcher_settings("  ", Path(folder) / "settings.toml")


if __name__ == "__main__":
    unittest.main()
