"""Tests for the ROSE bootstrap and terminal chat command."""

import unittest
from contextlib import redirect_stdout
import io
from unittest.mock import patch

from rose import __version__
from rose.core.assistant import AssistantSession
from rose.core.providers import ChatMessage, ChatResponse, ProviderError
from rose.__main__ import main, run_chat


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
        self.assertIn("desktop HUD is not implemented yet", output[0])

    def test_version_flag_prints_package_version(self):
        output = io.StringIO()
        with redirect_stdout(output):
            with self.assertRaises(SystemExit) as raised:
                main(["--version"])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn(__version__, output.getvalue())

    def test_chat_uses_configured_provider_and_conversation_session(self):
        provider = FakeProvider()
        output = []
        prompts = iter(["  Hello ROSE  ", "/quit"])
        with patch(
            "rose.__main__.OpenAIChatProvider.from_env",
            return_value=provider,
        ):
            result = main(
                ["--chat"],
                input_fn=lambda prompt: next(prompts),
                output_fn=output.append,
                error_fn=output.append,
            )

        self.assertEqual(result, 0)
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(
            provider.calls[0][-1],
            ChatMessage("user", "Hello ROSE"),
        )
        self.assertIn("ROSE: Hello from the test provider.", output)
        self.assertEqual(provider.calls[0][0].role, "system")

    def test_missing_provider_configuration_fails_without_entering_chat(self):
        errors = []
        with patch(
            "rose.__main__.OpenAIChatProvider.from_env",
            side_effect=ProviderError("OPENAI_API_KEY is not configured."),
        ):
            result = main(["--chat"], error_fn=errors.append)

        self.assertEqual(result, 2)
        self.assertIn("OPENAI_API_KEY is not configured", errors[0])

    def test_provider_failure_is_safe_and_chat_can_continue(self):
        session = AssistantSession(FailingOnceProvider())
        output = []
        prompts = iter(["First", "Second", "/exit"])

        self.assertEqual(
            run_chat(
                session,
                input_fn=lambda prompt: next(prompts),
                output_fn=output.append,
            ),
            0,
        )
        self.assertTrue(any("couldn't get a response" in line for line in output))
        self.assertIn("ROSE: Recovered.", output)
        self.assertFalse(
            any("private provider detail" in line for line in output)
        )

    def test_empty_input_is_ignored_and_eof_closes_cleanly(self):
        session = AssistantSession(FakeProvider())
        output = []
        prompts = iter(["   ", ""])

        def input_fn(prompt):
            try:
                return next(prompts)
            except StopIteration:
                raise EOFError

        self.assertEqual(
            run_chat(session, input_fn=input_fn, output_fn=output.append),
            0,
        )
        self.assertEqual(session.history, ())
        self.assertTrue(any("ROSE: Chat closed." in line for line in output))


if __name__ == "__main__":
    unittest.main()
