"""Bootstrap and terminal chat command for Project ROSE."""

import argparse
import sys
from collections.abc import Callable, Sequence

from rose import __version__
from rose.core.assistant import AssistantSession
from rose.core.providers import ProviderError
from rose.providers.openai import OpenAIChatProvider

DEFAULT_SYSTEM_PROMPT = (
    "You are ROSE, a helpful and careful desktop assistant. "
    "You can answer questions, but you cannot execute computer actions."
)


def run_chat(
    session: AssistantSession,
    *,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], object] = print,
) -> int:
    """Run a text-only terminal conversation until the user exits.

    Provider failures are reported without exposing exception details or
    credentials. No system actions or tools are executed in this mode.
    """
    output_fn("ROSE terminal chat. Type /exit or /quit to leave.")
    while True:
        try:
            content = input_fn("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            output_fn("\\nROSE: Chat closed.")
            return 0

        if content.lower() in {"/exit", "/quit"}:
            output_fn("ROSE: Chat closed.")
            return 0
        if not content:
            continue

        try:
            response = session.send(content)
        except ProviderError:
            output_fn(
                "ROSE: I couldn't get a response from the AI provider. "
                "Check the connection and try again."
            )
            continue
        output_fn(f"ROSE: {response.content}")


def main(
    argv: Sequence[str] | None = None,
    *,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], object] = print,
    error_fn: Callable[[str], object] | None = None,
) -> int:
    """Run the bootstrap check or opt-in terminal chat mode."""
    parser = argparse.ArgumentParser(
        prog="rose",
        description="Project ROSE desktop assistant bootstrap.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--chat",
        action="store_true",
        help="start a text-only terminal chat using the configured OpenAI provider",
    )
    args = parser.parse_args(argv)

    if args.chat:
        try:
            provider = OpenAIChatProvider.from_env()
        except ProviderError as error:
            report_error = error_fn or (
                lambda message: print(message, file=sys.stderr)
            )
            report_error(f"ROSE could not start chat: {error}")
            return 2

        session = AssistantSession(
            provider,
            system_prompt=DEFAULT_SYSTEM_PROMPT,
        )
        return run_chat(session, input_fn=input_fn, output_fn=output_fn)

    output_fn("ROSE foundation is installed. The desktop HUD is not implemented yet.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
