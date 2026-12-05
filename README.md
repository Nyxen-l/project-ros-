# Project ROSE

*A personal desktop AI assistant I'm building for Windows.*

ROSE is my take on a desktop assistant: something useful, responsive, and comfortable to work with, with a proper desktop interface instead of just another chat window.

I'm building it in stages, focusing on getting the foundations right before adding more advanced features. This repository contains the project documentation and the first pieces of the Python foundation.

## What I want ROSE to do

- **AI conversation** — connect to an AI model through a provider layer that can be changed later.
- **Voice interaction** — support speech input and spoken responses.
- **Desktop HUD** — a clean, futuristic interface with dark red and blue accents.
- **Windows integration** — make ROSE easy to launch and use on my PC.
- **Useful tools** — gradually add practical desktop and developer workflows.

These are project goals. A feature should only be considered complete once it has been implemented and tested.

## Planned technology

- Python 3.11+
- PyQt6 for the desktop interface
- A replaceable AI provider layer
- Environment variables for API credentials
- Separate modules for assistant logic, voice, and interface

The core package uses only the Python standard library at runtime. The optional desktop extra installs PyQt6 for the desktop HUD; the OpenAI adapter uses `urllib`.

## Quick start

From the repository folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m rose --version
python -m unittest discover -v

# Optional desktop HUD (installs PyQt6)
python -m pip install -e ".[desktop]"
python -m rose --desktop
```

For an opt-in text conversation in the terminal, configure `OPENAI_API_KEY` in the same PowerShell session and run `python -m rose --chat`. This sends live API requests and may incur usage charges. Terminal chat does not execute computer actions.

`python -m rose` runs a bootstrap check. `python -m rose --desktop` launches the optional PyQt6 chat HUD and its original animated vector character. The desktop can open without an API key, but sending requests requires `OPENAI_API_KEY`.

## Project status

**In development.** The repository has an installable Python package, a bootstrap entry point, a conservative action-policy helper, provider-neutral chat message/response types, an `AIProvider` contract, an in-memory `AssistantSession` with a configurable history limit (20 completed turns by default), and an OpenAI Chat Completions adapter with mocked unit tests. The opt-in `python -m rose --chat` command wires the OpenAI adapter into `AssistantSession` for text-only terminal conversations; it is not a desktop UI. The optional PyQt6 desktop HUD now includes an original animated vector character driven by the real assistant event bus. Microphone capture, speech recognition, TTS playback, persistent chat storage, and a system-action executor are not implemented yet.

## Documentation

- [Instruction Manual](INSTRUCTION_MANUAL.md) — setup, configuration, troubleshooting, and development workflow.

## Current structure

```text
project-rose/
├── .env.example
├── character_config.toml
├── .gitignore
├── CHANGELOG.md
├── INSTRUCTION_MANUAL.md
├── README.md
├── pyproject.toml
├── rose/
│   ├── __init__.py
│   ├── __main__.py
│   ├── character/
│   │   ├── qt_widget.py
│   │   └── ...
│   ├── ui/
│   │   └── desktop.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── assistant.py
│   │   ├── providers.py
│   │   └── safety.py
│   └── providers/
│       ├── __init__.py
│       └── openai.py
└── tests/
    ├── __init__.py
    ├── test_assistant.py
    ├── test_entrypoint.py
    ├── test_openai_provider.py
    ├── test_providers.py
    └── test_safety.py
```

## Character engine foundation

The first event-driven character-engine foundation lives in `rose/character/`. It includes canonical states, expression identifiers, smooth transition calculations, a toolkit-neutral render-frame model, validated settings, and a TTS-amplitude mouth synchronizer. `AssistantSession` publishes actual request lifecycle events through an optional `EventBus`, allowing the character controller to react to request start, thinking, response-ready, and failure events.

The optional PyQt6 desktop HUD now renders an original animated vector character directly from this controller: idle breathing, natural blinking, listening/thinking expressions, state indicators, and mouth movement when real TTS amplitude events arrive. The reference Reddit post is treated only as visual inspiration; its creator labels the model as for sale/commissions, so its artwork/model files are not copied or bundled. `character_config.toml` is loaded by the HUD. Microphone capture, speech recognition, and a TTS playback source are still follow-up work; without a real TTS source, the mouth correctly stays still.

## Security

- Keep API keys in environment variables or a local secret store.
- Never commit `.env`, tokens, passwords, or private configuration.
- The current OpenAI adapter reads `OPENAI_API_KEY` from the process environment; it does not automatically load a local `.env` file.
- Review actions that modify files, run commands, or affect the system.
- Only connect accounts and services you are authorized to use.

## How I'm approaching development

I'm working on ROSE step by step: establish the core, test it, then build out the interface, voice features, and Windows workflow. I'd rather have a smaller feature that works properly than a long list of unfinished promises.

## License

No license has been selected yet. Until one is added, all rights are reserved by the author.
