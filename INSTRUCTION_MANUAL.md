# Project ROSE — Instruction Manual

## 1. Requirements

- Windows 10/11 (other desktop platforms may work)
- Python 3.11 or newer
- PyQt6 desktop extra
- Internet access for package installation and hosted AI requests

## 2. Install and launch

For a one-command Windows setup, run `Set-ExecutionPolicy -Scope Process Bypass` if PowerShell blocks local scripts, then run `.\\install.ps1`. Use `.\\install.ps1 -WithMcp` to install optional MCP support, or `.\\install.ps1 -NoLaunch` to install without opening the launcher.

Manual setup from the repository folder in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,mcp]"
python -m rose --launcher
```

The launcher is the recommended entry point. Saving valid settings now returns success to the launch flow, so **Launch ROSE** proceeds to start the desktop HUD after saving. It provides:
- **Launch ROSE** to start the animated chat HUD in a separate process.
- **General & AI** to select OpenAI or Ollama, configure the model and local endpoint, optionally enter an OpenAI API key for one launch, and test the local Ollama service.
- **Character** to enable/disable the character and adjust animation quality, scale, position, voice-sync preference, and animation intensity.
- **Connectors** to manage local stdio and remote HTTPS MCP server definitions.
- **Save settings** to persist preferences.
- **Open config folder** to open the project folder containing the settings files.

Direct modes remain available: `python -m rose --desktop` for the HUD, `python -m rose --chat` for terminal chat, and `python -m rose --ollama-check` to list installed local models. Terminal chat now uses the configured OpenAI or Ollama provider and the saved launcher preferences when provider environment variables are not set.

## 3. Settings and credentials

The launcher stores non-secret preferences in:
- `launcher_settings.toml` — provider (`openai` or `ollama`), model, and local endpoint.
- `character_config.local.toml` — user-specific character visibility and animation settings.
- `connectors.json` — enabled local stdio and remote HTTPS MCP server definitions (no credentials).

The API key field is masked. A key entered there is passed to the launched ROSE desktop process through its environment and is cleared from the field after launch. It is never saved to disk. Alternatively, set `OPENAI_API_KEY` in the environment before starting the launcher. The launcher does not read or write a `.env` file.

The selected provider, model, and endpoint are passed to the desktop process as `ROSE_PROVIDER`, `ROSE_MODEL`, and `ROSE_BASE_URL`. For Ollama, `OLLAMA_MODEL` and `OLLAMA_BASE_URL` are also supported when the corresponding `ROSE_` override is not set. If Ollama is selected, the launcher removes any inherited OpenAI API key from the child process environment. The desktop startup path constructs the selected adapter through the shared provider factory and passes it to `AssistantSession`. Existing model-only settings default to OpenAI for backward compatibility. The provider reads environment settings from a mapping; malformed configuration is rejected with a sanitized provider error. `OPENAI_TIMEOUT_SECONDS` defaults to 30 seconds and must be a positive finite number. Check the provider's current pricing and usage limits before sending requests; API usage may incur charges.

## 4. Provider development interface

Provider-neutral contracts and a small provider factory are available from the public `rose.providers` package. The factory selects an adapter without making a network request:

```python
from rose.providers import AIProvider, ChatMessage, ChatResponse, ProviderError
from rose.providers.factory import create_provider

provider = create_provider("ollama", model="your-local-model")
# Or: create_provider("openai", environ={"OPENAI_API_KEY": "..."})
```

A hosted, local, or third-party adapter should implement `AIProvider.complete(messages)`, accept a sequence of `ChatMessage` values, and return a `ChatResponse`. Provider adapters should raise `ProviderError` for sanitized request/configuration failures. The built-in adapters include OpenAI and Ollama endpoint configuration accepts valid HTTP(S) base URLs only; embedded credentials, query strings, and URL fragments are rejected before connecting. Keep authentication material out of the endpoint field.

Ollama. The launcher and terminal chat both use the selected Ollama adapter. Ollama connects to a locally hosted service (default: http://127.0.0.1:11434) and requires a model already available to that service. Start Ollama, run `ollama pull qwen2.5:3b` to install the example model, then click **Test Ollama** in the launcher or run `python -m rose --ollama-check` to verify the service and list installed models. Construct it with OllamaChatProvider(model="your-model") or provide a custom base_url and timeout. Responses are capped at 4 MiB to bound memory use. It makes no cloud request and requires no API key. The desktop launcher now exposes OpenAI and Ollama selection and passes the saved configuration into the desktop session. OpenAI credentials remain environment-only and are never saved.

## 5. MCP connectors

The launchers Connectors tab stores local stdio and remote HTTPS MCP server definitions in connectors.json. Install optional MCP support with:

```powershell
python -m pip install -e ".[mcp]"
```

You can click **Test enabled connectors** in the launcher's Connectors tab, or run the command below from PowerShell. The check is explicit; it does not start connectors just because they are saved.

Run an explicit connectivity and discovery check:

```powershell
python -m rose --connectors-check
```

The check starts only connectors marked enabled, connects to them, lists discovered tool names, and then closes the sessions. It does not approve or execute tools. Discovery alone never grants permission; the connector manager requires a discovered tool to be explicitly allowlisted with a risk classification. Read-only tools can be permitted, reversible tools require explicit confirmation, and destructive or unknown-risk tools remain blocked. Only configure MCP servers you trust: enabled local stdio connectors start their configured executable during the check.

The desktop chat does not yet route model requests into MCP tools. Connector setup and connectivity/discovery are available, while conversational tool calling and an in-app per-tool approval screen remain future work.

## 6. Tests

Run the test suite:

```powershell
python -m unittest discover -v
```

Tests use mocked providers and do not make live API requests.

## 7. Conversation history and display

The desktop saves the most recent 40 user/assistant messages as UTF-8 JSON in the current user's application-data folder: `%LOCALAPPDATA%\\ProjectROSE\\conversation.json` on Windows, `~/Library/Application Support/ProjectROSE/conversation.json` on macOS, or `$XDG_DATA_HOME/project-rose/conversation.json` on Linux (default `~/.local/share/project-rose/conversation.json`). The previous conversation is restored when the desktop starts. **New conversation** clears the saved transcript.

The file is local plaintext, not encrypted. Do not put passwords, API keys, or other secrets in chat. System prompts and provider credentials are not saved. The store validates its format, caps the file at 1 MiB and the transcript at 40 messages, writes via atomic replacement, and restricts file permissions on POSIX systems.

### Conversation display

Desktop chat messages show a compact local-time (24-hour) timestamp beside the speaker label. Provider and request failures use a distinct ERROR label and error-colored bubble. Timestamps are presentation-only and are not sent to the AI provider or stored in conversation history.

## 8. Action safety policy

The current action policy is a permission-checking foundation only; it does not execute computer actions. Callers must classify proposals with an `ActionRisk` enum value. Raw strings such as `"read_only"` are rejected rather than interpreted as permission classifications. Read-only actions are permitted, reversible actions require an explicit boolean confirmation, and destructive or unknown actions remain blocked.

## 9. Current limitations

Microphone capture, speech recognition, TTS playback, conversational routing to MCP tools, an in-app per-tool approval screen, and computer-action execution are not implemented. The launcher can test Ollama and list installed models, and can explicitly test enabled MCP connector connectivity and discovery. The character's mouth remains still unless a real TTS playback component publishes amplitude events. The launcher starts the current desktop HUD; it does not install Python or package the app as a standalone Windows executable.

## 10. Safety

Keep API keys private. Do not commit credentials, webhook URLs, or personal information. ROSE does not execute computer actions in the current release.
