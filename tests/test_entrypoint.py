"""Tests for the ROSE bootstrap and launcher preferences."""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from rose import __version__
from rose.core.assistant import AssistantSession
from rose.core.providers import ChatMessage, ChatResponse, ProviderError
from rose.__main__ import main, run_chat
from rose.ui.launcher import load_launcher_settings, save_launcher_settings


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
        with patch("rose.__main__.create_provider", return_value=provider) as create:
            result = main(["--chat"], input_fn=lambda prompt: next(prompts),
                          output_fn=output.append, error_fn=output.append)
        create.assert_called_once_with(
            "openai", model="gpt-4o-mini", base_url="http://127.0.0.1:11434"
        )
        self.assertEqual(result, 0)
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(provider.calls[0][-1], ChatMessage("user", "Hello ROSE"))
        self.assertIn("ROSE: Hello from the test provider.", output)
        self.assertEqual(provider.calls[0][0].role, "system")

    def test_missing_provider_configuration_fails_without_entering_chat(self):
        errors = []
        with patch("rose.__main__.create_provider",
                   side_effect=ProviderError("OPENAI_API_KEY is not configured.")):
            result = main(["--chat"], error_fn=errors.append)
        self.assertEqual(result, 2)
        self.assertIn("OPENAI_API_KEY is not configured", errors[0])

    def test_invalid_launcher_settings_fail_cleanly_before_chat(self):
        errors = []
        input_calls = []
        with patch("rose.__main__.load_launcher_settings",
                   side_effect=ValueError("invalid TOML")):
            result = main(
                ["--chat"],
                input_fn=lambda prompt: input_calls.append(prompt),
                error_fn=errors.append,
            )
        self.assertEqual(result, 2)
        self.assertEqual(input_calls, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("Check launcher_settings.toml", errors[0])
        self.assertNotIn("invalid TOML", errors[0])

    def test_chat_honors_local_provider_environment_overrides(self):
        provider = FakeProvider()
        prompts = iter(["/quit"])
        settings = {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "base_url": "http://127.0.0.1:11434",
        }
        with patch("rose.__main__.load_launcher_settings", return_value=settings), \
             patch.dict("rose.__main__.os.environ", {
                 "ROSE_PROVIDER": "ollama",
                 "ROSE_MODEL": "qwen2.5:7b",
                 "ROSE_BASE_URL": "http://localhost:11434",
             }), \
             patch("rose.__main__.create_provider", return_value=provider) as create:
            result = main(["--chat"], input_fn=lambda prompt: next(prompts),
                          output_fn=lambda message: None)
        self.assertEqual(result, 0)
        create.assert_called_once_with(
            "ollama", model="qwen2.5:7b", base_url="http://localhost:11434"
        )

    def test_provider_failure_is_safe_and_chat_can_continue(self):
        session, output = AssistantSession(FailingOnceProvider()), []
        prompts = iter(["First", "Second", "/exit"])
        self.assertEqual(run_chat(session, input_fn=lambda prompt: next(prompts),
                                  output_fn=output.append), 0)
        self.assertTrue(any("couldn't get a response" in line for line in output))
        self.assertIn("ROSE: Recovered.", output)
        self.assertFalse(any("private provider detail" in line for line in output))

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
    def test_launcher_preferences_round_trip_without_credentials(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "launcher_settings.toml"
            save_launcher_settings(
                "qwen2.5:7b", path, provider="ollama",
                base_url="http://127.0.0.1:11434",
            )
            self.assertEqual(load_launcher_settings(path), {
                "provider": "ollama", "model": "qwen2.5:7b",
                "base_url": "http://127.0.0.1:11434",
            })
            self.assertNotIn("API_KEY", path.read_text(encoding="utf-8"))

    def test_legacy_model_only_settings_default_to_openai(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "launcher_settings.toml"
            path.write_text('[ai]\nmodel = "gpt-4o"\n', encoding="utf-8")
            self.assertEqual(load_launcher_settings(path), {
                "provider": "openai", "model": "gpt-4o",
                "base_url": "http://127.0.0.1:11434",
            })

    def test_malformed_launcher_settings_raise_actionable_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "launcher_settings.toml"
            path.write_text("[ai\nprovider = 'ollama'\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "malformed"):
                load_launcher_settings(path)

    def test_unsupported_or_non_string_saved_provider_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "launcher_settings.toml"
            for provider_value in ('"unknown"', '["ollama"]'):
                with self.subTest(provider_value=provider_value):
                    path.write_text(
                        f"[ai]\\nprovider = {provider_value}\\n", encoding="utf-8"
                    )
                    with self.assertRaisesRegex(ValueError, "provider.*openai.*ollama"):
                        load_launcher_settings(path)

    def test_non_table_ai_settings_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "launcher_settings.toml"
            path.write_text('ai = "ollama"\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"\[ai\] section"):
                load_launcher_settings(path)

    def test_unreadable_launcher_settings_raise_actionable_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "launcher_settings.toml"
            path.mkdir()
            with self.assertRaisesRegex(ValueError, "Could not read"):
                load_launcher_settings(path)

    def test_launcher_reports_settings_errors_without_traceback(self):
        errors = []
        with patch("rose.ui.launcher.launch_launcher", side_effect=ValueError("malformed settings")):
            result = main(["--launcher"], error_fn=errors.append)
        self.assertEqual(result, 2)
        self.assertEqual(errors, ["ROSE launcher could not start: malformed settings"])

    def test_invalid_provider_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                save_launcher_settings("model", Path(folder) / "settings.toml", provider="unknown")

    def test_invalid_model_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                save_launcher_settings("  ", Path(folder) / "settings.toml")

    def test_model_and_endpoint_reject_toml_control_characters(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.toml"
            for value in ("model\tname", "model\x00name", "model\x7fname"):
                with self.subTest(value=repr(value)):
                    with self.assertRaisesRegex(ValueError, "model name"):
                        save_launcher_settings(value, path)
            for value in ("http://localhost/\tpath", "http://localhost/\x00path"):
                with self.subTest(value=repr(value)):
                    with self.assertRaisesRegex(ValueError, "endpoint"):
                        save_launcher_settings("model", path, base_url=value)

    def test_quotes_and_backslashes_round_trip_in_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.toml"
            model = 'local "rose"\\model'
            url = 'http://localhost:11434/api\\v1'
            save_launcher_settings(model, path, provider="ollama", base_url=url)
            self.assertEqual(load_launcher_settings(path), {
                "provider": "ollama", "model": model, "base_url": url,
            })


if __name__ == "__main__":
    unittest.main()
