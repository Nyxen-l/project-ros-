# Project ROSE — Instruction Manual

## 1. Requirements

- Windows 10/11 (other desktop platforms may work)
- Python 3.11 or newer
- PyQt6 desktop extra
- Internet access for package installation and hosted AI requests

## 2. Install and launch

From the repository folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,mcp]"
python -m rose --launcher
```

The launcher is the recommended entry point. It provides:
- **Launch ROSE** to start the animated chat HUD in a separate process.
- **General & AI** to select the OpenAI model and optionally enter an API key.
- **Character** to enable/disable the character and adjust animation quality, scale, position, voice-sync preference, and animation intensity.
- **Save settings** to persist preferences.
- **Open config folder** to open the project folder containing the settings files.

Direct modes remain available: `python -m rose --desktop` for the HUD and `python -m rose --chat` for terminal chat.

## 3. Settings and credentials

The launcher stores non-secret preferences in:
- `launcher_settings.toml` — selected AI model.
- `character_config.toml` — character visibility and animation settings.

The API key field is masked. A key entered there is passed to the launched ROSE desktop process through its environment and is cleared from the field after launch. It is never saved to disk. Alternatively, set `OPENAI_API_KEY` in the environment before starting the launcher. The launcher does not read or write a `.env` file.

The selected model is passed as `OPENAI_MODEL` to the desktop process. Check the provider's current pricing and usage limits before sending requests; API usage may incur charges.

## 4. Connectors (new)

ROSE now has an optional connector foundation. MCP (Model Context Protocol) support is provided through the official Python MCP SDK and is installed separately:

```powershell
python -m pip install -e ".[mcp,connectors]"
```

The connector layer supports:
- **Local MCP servers over stdio** — configured with an explicit executable and argument list.
- **Remote MCP servers over Streamable HTTP** — HTTPS is required.
- **Tool discovery** — ROSE can inspect the tools a server offers without granting permission to run them.
- **Explicit tool approval** — each tool must be allowlisted with a risk classification before it can execute.
- **Safety policy** — read-only tools may run; reversible tools require explicit confirmation; destructive and unknown-risk tools are blocked.

The Python API is available from `rose.connectors`. Use `MCPServerConfig` to describe an MCP server, enter its connection context with `connect_mcp_stdio` or `connect_mcp_http`, then attach the yielded MCP session to a `ConnectorManager`. For direct REST APIs, configure fixed `DirectAPIEndpoint` entries and wrap a `DirectAPIConnector` with the same manager. The optional `connectors` extra installs HTTPX. Keep server commands, URLs, credentials, and headers under the user's control. Never put access tokens in source control.

The launcher includes a **Connectors** tab to add/remove local stdio and remote HTTPS MCP server definitions and enable/disable them. Definitions are saved in `connectors.json`; only command/arguments or URL and enabled state are stored. Credentials are not collected or persisted by this screen. Adding a server does not start it. The MCP runtime, configured direct REST adapter, and permission layer are available through `rose.connectors`, but this release does not yet automatically connect configured servers to the AI conversation or expose tool approval/execution inside the HUD. Prebuilt Gmail/Discord/GitHub adapters and OAuth setup are also not included.

## 5. Tests

Run the test suite:

```powershell
python -m unittest discover -v
```

Tests use mocked providers and connector sessions; they do not make live API requests.

## 6. Current limitations

Microphone capture, speech recognition, TTS playback, persistent chat storage, and computer-action execution are not implemented. The character's mouth remains still unless a real TTS playback component publishes amplitude events. The launcher starts the current desktop HUD; it does not install Python or package the app as a standalone Windows executable.

## 7. Safety

Keep API keys private. Do not commit credentials, webhook URLs, or personal information. ROSE does not execute computer actions in the current release.


## Choosing ROSE's AI brain

Open the launcher and select one of the two choices under **General & AI**:

- **API Brain — OpenAI:** enter an OpenAI API key in the masked field for one launch, or provide `OPENAI_API_KEY` in the environment. The model is configurable separately.
- **Local AI — Ollama:** install Ollama, download a model such as `qwen2.5:3b` with `ollama pull qwen2.5:3b`, and make sure Ollama is running. Set the local model and local server URL in the launcher. The default is `qwen2.5:3b` at `http://127.0.0.1:11434`.

The selected provider is saved as a non-secret preference. API keys are never written to the settings file. Local AI requests are sent only to localhost/loopback addresses; a remote host is rejected. Local models use your computer's CPU/GPU and memory, so speed and model quality depend on your hardware. If the chosen local model is not installed or Ollama is not running, ROSE will show a connection error rather than silently switching to the online API.
