# Project ROSE

*A personal desktop AI assistant I'm building for Windows.*

ROSE combines AI conversation with an original animated desktop character and a dedicated launcher for startup and preferences.

## Features

- **Launcher and settings** — open a control center with one-click launch, model selection, and character preferences.
- **AI conversation** — connect through the OpenAI provider adapter.
- **Animated desktop HUD** — original vector character with event-driven expressions and a crimson/electric-blue theme.
- **Configurable character** — visibility, quality, scale, screen anchor, voice-sync toggle, and animation intensity.
- **Credential privacy** — an optional masked API-key field passes the key to the launched process only; the key is never written to a settings file.
- **Connector foundation** — optional MCP client support for local stdio and remote HTTPS Streamable HTTP servers, plus configured direct REST API connectors. All tools use explicit per-tool approval and risk-based execution controls.

## Quick start

From the repository folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,mcp]"
python -m rose --launcher
```

The launcher has **Launch ROSE**, **General & AI**, and **Character** sections. Settings are saved in `launcher_settings.toml` and `character_config.toml` in the project folder. API keys are not stored in either file.

MCP support is optional. Install it with `python -m pip install -e ".[mcp]"` if you only need the connector runtime.

You can also start components directly:

```powershell
python -m rose --desktop
python -m rose --chat
python -m unittest discover -v
```

The desktop opens without an API key, but chat requests need `OPENAI_API_KEY`. You may set it in the environment before starting the launcher, or enter it in the launcher's masked field for a single launch.

## Connector scope

The connector package provides MCP stdio and HTTPS Streamable HTTP transports, configured direct REST endpoints, tool discovery, and an explicit permission manager. The launcher now includes a Connectors tab for saving, enabling, disabling, and removing non-secret MCP server definitions in `connectors.json`. The launcher does not automatically start configured servers; runtime connection and tool execution remain explicit Python API operations. Prebuilt Gmail/Discord/GitHub adapters, OAuth setup, and automatic AI tool calling are not included yet. See [INSTRUCTION_MANUAL.md](INSTRUCTION_MANUAL.md) for details.

## Current limitations

Microphone capture, speech recognition, TTS playback, persistent chat history, and computer-action execution are not implemented. Character mouth movement responds only to actual TTS amplitude events.
