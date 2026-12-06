# Project ROSE — Instruction Manual

## 1. Requirements

- Windows 10/11 (other desktop platforms may work)
- Python 3.11 or newer
- PyQt6 desktop extra
- Internet access for package/model downloads; hosted AI requests need internet, while an already-downloaded local model can chat offline

## 2. Install and launch

From the repository folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,mcp]"
python -m rose --launcher
```

The launcher is the recommended entry point. Saving valid settings now returns success to the launch flow, so **Launch ROSE** proceeds to start the desktop HUD after saving. It provides:
- **Launch ROSE** to start the animated chat HUD in a separate process.
- **General & AI** to select the OpenAI model and optionally enter an API key.
- **Character** to enable/disable the character and adjust animation quality, scale, position, voice-sync preference, and animation intensity.
- **Save settings** to persist preferences.
- **Open config folder** to open the project folder containing the settings files.

Direct modes remain available: `python -m rose --desktop` for the HUD and `python -m rose --chat` for terminal chat.

## 3. Settings and credentials

The launcher stores non-secret preferences in:
- `launcher_settings.toml` — selected brain provider (API or local), API model, local model, and local Ollama URL.
- `character_config.toml` — character visibility and animation settings.

The API key field is masked. A key entered there is passed to the launched ROSE desktop process through its environment and is cleared from the field after launch. It is never saved to disk. Alternatively, set `OPENAI_API_KEY` in the environment before starting the launcher. The launcher does not read or write a `.env` file.

The selected API model is passed as `OPENAI_MODEL`; the local model and URL are passed as `OLLAMA_MODEL` and `OLLAMA_BASE_URL`. Check the provider's current pricing and usage limits before sending hosted API requests; API usage may incur charges. For Local AI, follow the Windows Ollama walkthrough below.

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


## Set up Local AI with Ollama (Windows)

This walkthrough connects a model running on your own PC to ROSE. You do not need an OpenAI API key for this mode. ROSE's Local AI provider currently talks to Ollama's local HTTP API at `http://127.0.0.1:11434`; it does not connect to remote Ollama servers.

### Step 1 — Install Ollama

1. Open the official [Ollama for Windows download page](https://ollama.com/download/windows).
2. Download and run the Windows installer.
3. Finish installation and open Ollama. Keep it running in the background.

Open a new PowerShell window and check that the command is available:

```powershell
ollama --version
```

If PowerShell says the command is not recognized, finish/restart the Ollama installation and open a new PowerShell window.

### Step 2 — Download a model

For a modest first test, ROSE's default model is `qwen2.5:3b`. Download it once:

```powershell
ollama pull qwen2.5:3b
```

This downloads several gigabytes, so the first download can take a while. Model storage and runtime memory are local to your PC. If your PC struggles with this model, choose a smaller Ollama model and enter its exact name in ROSE's **Local model (Ollama)** field.

Check that the model is installed:

```powershell
ollama list
```

### Step 3 — Test Ollama before connecting ROSE

Run a short test:

```powershell
ollama run qwen2.5:3b
```

Type a simple question and confirm that the model replies. To leave the model chat, type `/bye`.

Ollama normally starts its local service when the Windows app is running. If ROSE later says it cannot reach Ollama, open the Ollama app first. If the service is not running, open a separate PowerShell window and run:

```powershell
ollama serve
```

Keep that window open while using ROSE. If Ollama reports that the port is already in use, its service is probably already running; do not start a second copy.

### Step 4 — Install and open ROSE

In PowerShell, move into your ROSE repository folder. Replace the example path with the folder where you cloned ROSE:

```powershell
cd "$HOME\Projects\project-ros-"
```

Create and activate the Python environment (skip the first two commands if you already created and activated this project's `.venv`):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[desktop]"
```

If PowerShell blocks activation, use this command for the current PowerShell window, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Start the launcher:

```powershell
python -m rose --launcher
```

### Step 5 — Connect Local AI to ROSE

1. In the launcher, open **General & AI**.
2. Set **Brain provider** to **Local AI — Ollama**.
3. Set **Local model (Ollama)** to the exact model name shown by `ollama list`, for example `qwen2.5:3b`.
4. Leave **Local Ollama URL** as `http://127.0.0.1:11434` unless you changed Ollama's local port.
5. Press **Save settings**, then **LAUNCH ROSE**.
6. Send a short message in the ROSE chat HUD to test the connection.

ROSE saves the provider choice, model name, and local URL in `launcher_settings.toml`. It does not save an API key there. When Local AI is selected, the launcher removes `OPENAI_API_KEY` from the ROSE process environment. The local provider accepts only localhost/loopback URLs, so it will reject remote addresses rather than send your chat to another machine.

### Troubleshooting

| What you see | What to check |
|---|---|
| `ollama` is not recognized | Reopen PowerShell after installing Ollama; confirm the Windows app installed correctly. |
| ROSE cannot reach local Ollama | Start the Ollama app. If needed, run `ollama serve` in a separate PowerShell window. |
| Model not found | Run `ollama list`; then use the exact model name in ROSE, or download it with `ollama pull MODEL_NAME`. |
| Ollama responds in its terminal but ROSE does not | Confirm the ROSE URL is `http://127.0.0.1:11434`, save settings, and restart ROSE. |
| Responses are very slow or the PC runs out of memory | Try a smaller model. Local model speed depends on available RAM, CPU, and GPU. |
| You selected Local AI but ROSE asks for an API key | Save the settings with **Local AI — Ollama** selected, then launch from that same launcher. |

**Important:** Local AI avoids sending prompts to the OpenAI API, but the model still runs on your PC and uses its memory and processing power. Downloading a model requires an internet connection once; chatting with an already downloaded model can work offline while Ollama is running.
