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
python -m pip install -e ".[desktop]"
python -m rose --launcher
```

The launcher is the recommended entry point. Saving valid settings now returns success to the launch flow, so **Launch ROSE** proceeds to start the desktop HUD after saving. If `launcher_settings.toml` cannot be read, contains malformed TOML, has a non-table `[ai]` value, or names an unsupported/non-string provider, the launcher exits with a concise configuration error rather than silently switching to OpenAI; correct the file and retry. It provides:
- **Launch ROSE** to start the animated chat HUD in a separate process.
- **General & AI** to select OpenAI or Ollama, configure the model and local endpoint, and optionally enter an OpenAI API key for one launch.
- **Character** to enable/disable the character and adjust animation quality, scale, position, voice-sync preference, and animation intensity.
- **Save settings** to persist preferences.
- **Open config folder** to open the project folder containing the settings files.

Direct modes remain available: `python -m rose --desktop` for the HUD and `python -m rose --chat` for terminal chat. Terminal chat uses the saved provider, model, and endpoint settings, with `ROSE_PROVIDER`, `ROSE_MODEL`, and `ROSE_BASE_URL` environment variables taking precedence when set. If launcher settings contain malformed TOML or cannot be read, terminal chat exits with a concise settings error rather than starting with guessed defaults; check or repair `launcher_settings.toml` and retry.

## 3. Settings and credentials

The launcher stores non-secret preferences in:
- `launcher_settings.toml` — provider (`openai` or `ollama`), model, and local endpoint.
- `character_config.toml` — character visibility and animation settings.

The API key field is masked. A key entered there is passed to the launched ROSE desktop process through its environment and is cleared from the field after launch. It is never saved to disk. Alternatively, set `OPENAI_API_KEY` in the environment before starting the launcher. The launcher does not read or write a `.env` file.

The selected provider, model, and endpoint are passed to the desktop process as `ROSE_PROVIDER`, `ROSE_MODEL`, and `ROSE_BASE_URL`. The desktop startup path constructs the selected adapter through the shared provider factory and passes it to `AssistantSession`. Existing model-only settings default to OpenAI for backward compatibility. The provider reads environment settings from a mapping; malformed configuration is rejected with a sanitized provider error. `OPENAI_TIMEOUT_SECONDS` defaults to 30 seconds and must be a positive finite number. Check the provider's current pricing and usage limits before sending requests; API usage may incur charges.

## 4. Provider development interface

Provider-neutral contracts and a small provider factory are available from the public `rose.providers` package. The factory selects an adapter without making a network request:

```python
from rose.providers import AIProvider, ChatMessage, ChatResponse, ProviderError
from rose.providers.factory import create_provider

provider = create_provider("ollama", model="your-local-model")
# Or: create_provider("openai", environ={"OPENAI_API_KEY": "..."})
```

A hosted, local, or third-party adapter should implement `AIProvider.complete(messages)`, accept a sequence of `ChatMessage` values, and return a `ChatResponse`. Provider adapters should raise `ProviderError` for sanitized request/configuration failures. The built-in adapters include OpenAI and Ollama endpoint configuration accepts valid HTTP(S) base URLs only; embedded credentials, query strings, and URL fragments are rejected before connecting. Keep authentication material out of the endpoint field.

Ollama connects to a locally hosted service (default: `http://127.0.0.1:11434`) and requires a model already available to that service. Construct it with `OllamaChatProvider(model="your-model")` or provide a custom `base_url` and timeout. Responses are capped at 4 MiB to bound memory use. It makes no cloud request and requires no API key. For read-only installed-model discovery, call `list_ollama_models(base_url)` from `rose.providers.ollama_models`; it uses `GET /v1/models`, returns a tuple of unique model IDs in first-seen server order (or an empty tuple when none are installed), applies a 3-second default timeout, and caps the response at 1 MiB. Discovery does not download or start models. The launcher model dropdown is not connected to discovery yet.

For privacy, requests to loopback Ollama endpoints (`localhost`, `127.0.0.0/8`, and `::1`) bypass configured HTTP proxies and connect directly. This prevents local chat prompts and model-discovery requests from being sent to a proxy. Custom non-loopback endpoints continue to use the normal proxy settings, if configured.

## 5. Tests

Run the test suite:

```powershell
python -m unittest discover -v
```

Tests use mocked providers and do not make live API requests. The loopback proxy regression tests start temporary HTTP servers on the local machine to verify that local requests bypass proxies while remote requests continue to use them.

## 6. Conversation display

Desktop chat messages show a compact local-time (24-hour) timestamp beside the speaker label. Provider and request failures use a distinct ERROR label and error-colored bubble. Timestamps are presentation-only and are not sent to the AI provider or stored in conversation history.

## 7. Action safety policy

The current action policy is a permission-checking foundation only; it does not execute computer actions. Callers must classify proposals with an `ActionRisk` enum value. Raw strings such as `"read_only"` are rejected rather than interpreted as permission classifications. Read-only actions are permitted, reversible actions require an explicit boolean confirmation, and destructive or unknown actions remain blocked.

## 8. Current limitations

Microphone capture, speech recognition, TTS playback, persistent chat storage, and computer-action execution are not implemented. The launcher and desktop startup support selecting the Ollama adapter, but automatic local-service discovery, installed-model listing, and an in-launcher connection test are not implemented. The character's mouth remains still unless a real TTS playback component publishes amplitude events. The launcher starts the current desktop HUD; it does not install Python or package the app as a standalone Windows executable.

## 9. Safety

Keep API keys private. Do not commit credentials, webhook URLs, or personal information. ROSE does not execute computer actions in the current release.
