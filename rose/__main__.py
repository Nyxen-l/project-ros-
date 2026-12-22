"""Bootstrap and terminal chat command for Project ROSE."""
import argparse
import asyncio
import sys
from collections.abc import Callable, Sequence

from rose import __version__
from rose.core.assistant import AssistantSession
from rose.core.providers import ProviderError
import os
from rose.providers.factory import create_provider
from rose.ui.launcher import load_launcher_settings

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
    modes.add_argument("--connectors-check", action="store_true", help="connect to enabled MCP servers and list discovered tools")
    modes.add_argument("--ollama-check", action="store_true", help="check the local Ollama service and list installed models")
    args = parser.parse_args(argv)

    if args.launcher:
        try:
            from rose.ui.launcher import launch_launcher
            return launch_launcher()
        except (ImportError, RuntimeError) as error:
            report_error = error_fn or (lambda message: print(message, file=sys.stderr))
            report_error(f"ROSE launcher could not start: {error}")
            return 2
    if args.chat:
        try:
            settings = load_launcher_settings()
            provider_name = os.environ.get("ROSE_PROVIDER", settings["provider"])
            is_ollama = provider_name.strip().lower() == "ollama"
            model = os.environ.get("ROSE_MODEL") or (
                os.environ.get("OLLAMA_MODEL") if is_ollama else None
            ) or settings["model"]
            base_url = os.environ.get("ROSE_BASE_URL") or (
                os.environ.get("OLLAMA_BASE_URL") if is_ollama else None
            ) or settings["base_url"]
            provider = create_provider(provider_name, model=model, base_url=base_url)
        except (ProviderError, TypeError, ValueError) as error:
            report_error = error_fn or (lambda message: print(message, file=sys.stderr))
            report_error(f"ROSE could not start chat: {error}")
            return 2
        return run_chat(AssistantSession(provider, system_prompt=DEFAULT_SYSTEM_PROMPT),
                        input_fn=input_fn, output_fn=output_fn)
    if args.ollama_check:
        try:
            from rose.providers.ollama import OllamaChatProvider
            settings = load_launcher_settings()
            model = os.environ.get("OLLAMA_MODEL") or (
                settings["model"] if settings["provider"] == "ollama" else "qwen2.5:3b"
            )
            base_url = os.environ.get("OLLAMA_BASE_URL") or settings["base_url"]
            provider = OllamaChatProvider(model=model, base_url=base_url)
            models = provider.list_models()
        except (ProviderError, OSError, TypeError, ValueError) as error:
            report_error = error_fn or (lambda message: print(message, file=sys.stderr))
            report_error(f"Ollama check failed: {error}")
            return 1
        if not models:
            output_fn("Ollama is reachable, but no local models are installed.")
            output_fn("Install a model with: ollama pull qwen2.5:3b")
        else:
            output_fn("Installed Ollama models: " + ", ".join(models))
            if provider.model_is_installed():
                output_fn(f"Selected model is ready: {model}")
            else:
                output_fn(f"Selected model is not installed: {model}")
        return 0
    if args.connectors_check:
        try:
            from rose.connectors.config import load_connector_configs
            from rose.connectors.runtime import ConnectorRuntime
            runtime = ConnectorRuntime(load_connector_configs())
        except (OSError, ValueError) as error:
            report_error = error_fn or (lambda message: print(message, file=sys.stderr))
            report_error(f"ROSE connector configuration could not be loaded: {error}")
            return 2

        async def check_connectors() -> tuple[bool, list[str]]:
            statuses = await runtime.start()
            try:
                lines = []
                success = True
                for status in statuses:
                    if status.connected:
                        tools = ", ".join(status.discovered_tools) or "no tools advertised"
                        lines.append(f"Connector {status.name}: connected; discovered: {tools} (not approved)")
                    else:
                        success = False
                        lines.append(f"Connector {status.name}: unavailable ({status.error})")
                return success, lines
            finally:
                await runtime.close()

        try:
            success, lines = asyncio.run(check_connectors())
        except RuntimeError as error:
            report_error = error_fn or (lambda message: print(message, file=sys.stderr))
            report_error(f"ROSE connector check could not run: {error}")
            return 2
        if not lines:
            output_fn("No enabled MCP connectors are configured.")
        else:
            for line in lines:
                output_fn(line)
        return 0 if success else 1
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
