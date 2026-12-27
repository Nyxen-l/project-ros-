"""Bootstrap and terminal chat command for Project ROSE."""
import argparse
import sys
from collections.abc import Callable, Sequence

from rose import __version__
from rose.core.assistant import AssistantSession
from rose.core.providers import ProviderError
from rose.providers.factory import create_provider
from rose.ui.launcher import load_launcher_settings
import os

DEFAULT_SYSTEM_PROMPT = (
    "You are ROSE, a helpful and careful desktop assistant. "
    "You can answer questions, but you cannot execute computer actions."
)


def run_chat(session: AssistantSession, *, input_fn: Callable[[str], str] = input,
             output_fn: Callable[[str], object] = print) -> int:
    """Run a text-only terminal conversation until the user exits."""
    output_fn("ROSE terminal chat. Type /exit or /quit to leave.")
    while True:
        try:
            content = input_fn("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            output_fn("\nROSE: Chat closed.")
            return 0
        if content.lower() in {"/exit", "/quit"}:
            output_fn("ROSE: Chat closed.")
            return 0
        if not content:
            continue
        try:
            response = session.send(content)
        except ProviderError:
            output_fn("ROSE: I couldn't get a response from the AI provider. Check the connection and try again.")
            continue
        output_fn(f"ROSE: {response.content}")


def main(argv: Sequence[str] | None = None, *, input_fn: Callable[[str], str] = input,
         output_fn: Callable[[str], object] = print,
         error_fn: Callable[[str], object] | None = None) -> int:
    """Run the launcher, desktop HUD, terminal chat, or bootstrap check."""
    parser = argparse.ArgumentParser(prog="rose", description="Project ROSE desktop assistant.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--launcher", action="store_true", help="open the ROSE launcher and settings")
    modes.add_argument("--chat", action="store_true", help="start text-only terminal chat")
    modes.add_argument("--desktop", action="store_true", help="launch the PyQt6 desktop HUD")
    args = parser.parse_args(argv)

    if args.launcher:
        try:
            from rose.ui.launcher import launch_launcher
            return launch_launcher()
        except (ImportError, RuntimeError, ValueError) as error:
            report_error = error_fn or (lambda message: print(message, file=sys.stderr))
            report_error(f"ROSE launcher could not start: {error}")
            return 2
    if args.chat:
        report_error = error_fn or (lambda message: print(message, file=sys.stderr))
        try:
            settings = load_launcher_settings()
        except (OSError, ValueError):
            report_error(
                "ROSE could not load launcher settings. Check launcher_settings.toml and try again."
            )
            return 2
        provider_name = os.environ.get("ROSE_PROVIDER", settings["provider"])
        model = os.environ.get("ROSE_MODEL", settings["model"])
        base_url = os.environ.get("ROSE_BASE_URL", settings["base_url"])
        try:
            provider = create_provider(
                provider_name, model=model, base_url=base_url
            )
        except ProviderError as error:
            report_error(f"ROSE could not start chat: {error}")
            return 2
        return run_chat(AssistantSession(provider, system_prompt=DEFAULT_SYSTEM_PROMPT),
                        input_fn=input_fn, output_fn=output_fn)
    if args.desktop:
        try:
            from rose.ui.desktop import launch_desktop
            return launch_desktop()
        except (ImportError, RuntimeError) as error:
            report_error = error_fn or (lambda message: print(message, file=sys.stderr))
            report_error(f"ROSE desktop could not start: {error}")
            return 2
    output_fn("Project ROSE is installed. Run with --launcher to open the control center.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
