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

The current package uses only the Python standard library at runtime. The first OpenAI adapter uses `urllib`; UI and voice dependencies will be added when those components are implemented.

## Quick start

From the repository folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m rose --version
python -m unittest discover -v
```

For an opt-in text conversation in the terminal, configure `OPENAI_API_KEY` in the same PowerShell session and run `python -m rose --chat`. This sends live API requests and may incur usage charges. Terminal chat does not execute computer actions.

The current `python -m rose` command is a bootstrap smoke check. It confirms that the package can start, then reports that the desktop HUD is not implemented yet. It does not launch a finished assistant.

## Project status

**In development.** The repository has an installable Python package, a bootstrap entry point, a conservative action-policy helper, provider-neutral chat message/response types, an `AIProvider` contract, an in-memory `AssistantSession` with a configurable history limit (20 completed turns by default), and an OpenAI Chat Completions adapter with mocked unit tests. The opt-in `python -m rose --chat` command wires the OpenAI adapter into `AssistantSession` for text-only terminal conversations; it is not a desktop UI. No desktop HUD, voice features, persistent chat storage, or system-action executor is implemented yet.

## Documentation

- [Instruction Manual](INSTRUCTION_MANUAL.md) — setup, configuration, troubleshooting, and development workflow.

## Current structure

```text
project-rose/
├── .env.example
├── .gitignore
├── CHANGELOG.md
├── INSTRUCTION_MANUAL.md
├── README.md
├── pyproject.toml
├── rose/
│   ├── __init__.py
│   ├── __main__.py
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

This is the backend foundation only. The repository still has no desktop HUD, microphone capture, TTS playback engine, or character art/animation assets; therefore it does not yet display a moving character or perform live audio synchronization. `character_config.toml` is a starter template and is not yet loaded by a desktop settings UI. No new runtime dependencies were added.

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
