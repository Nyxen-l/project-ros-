# Project ROSE

*A personal desktop AI assistant I'm building for Windows.*

ROSE combines AI conversation with an original animated desktop character and a dedicated launcher for startup and preferences.

## Features

- **Launcher and settings** — open a control center with one-click launch, model selection, and character preferences.
- **AI conversation** — connect through the OpenAI provider or the Ollama local-model adapter, with local-time labels, safely escaped message bubbles, and local conversation restore.
- **Animated desktop HUD** — original vector character with event-driven expressions and a crimson/electric-blue theme.
- **Configurable character** — visibility, quality, scale, screen anchor, voice-sync toggle, and animation intensity.
- **Credential privacy** — an optional masked API-key field passes the key to the launched process only; the key is never written to a settings file.

## Quick start

For a one-command Windows setup, run `Set-ExecutionPolicy -Scope Process Bypass` if PowerShell blocks local scripts, then run `.\\install.ps1`. Use `.\\install.ps1 -WithMcp` to include MCP connector support, or `.\\install.ps1 -NoLaunch` to install without opening the launcher.

Manual setup from the repository folder in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,mcp]"
python -m rose --launcher
```

The launcher has **Launch ROSE**, **General & AI**, **Character**, and **Connectors** sections. General & AI lets you choose OpenAI or Ollama, configure the model and local endpoint, and test the local Ollama service. The lightweight `qwen2.5:3b` model is the default local option. Settings are saved in `launcher_settings.toml`, `character_config.local.toml`, and `connectors.json` in the project folder. Existing `character_config.toml` preferences are preserved during migration. API keys are not stored in these files.

You can also start components directly:

```powershell
python -m rose --desktop
python -m rose --chat
python -m rose --ollama-check
python -m rose --connectors-check
python -m unittest discover -v
```

The desktop opens without an API key, but chat requests need `OPENAI_API_KEY`. You may set it in the environment before starting the launcher, or enter it in the launcher's masked field for a single launch.

## MCP connectors

The Connectors tab stores local stdio and remote HTTPS MCP server definitions in `connectors.json`. Install optional MCP support with `python -m pip install -e ".[mcp]"`, then run `python -m rose --connectors-check` to connect to enabled servers and list discovered tool names. The check does not approve or execute tools. Only configure servers you trust; enabled local stdio connectors start their configured executable during the check.

## Current limitations

ROSE is in development. Microphone capture, speech recognition, TTS playback, conversational MCP tool calling, and computer-action execution are not implemented. Conversation history is stored locally. Character mouth movement responds only to actual TTS amplitude events.

## Documentation

See [INSTRUCTION_MANUAL.md](INSTRUCTION_MANUAL.md) for setup, configuration, and troubleshooting.
