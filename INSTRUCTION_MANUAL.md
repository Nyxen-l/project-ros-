# Project ROSE — Instruction Manual

This is the setup and development guide for my Project ROSE desktop assistant. ROSE is still under development, so this manual distinguishes working foundation pieces from planned features.

# Project ROSE — Instruction Manual

This is the setup and development guide for my Project ROSE desktop assistant. ROSE is still under development, so this manual distinguishes working foundation pieces from planned features.

## OpenAI request timeout

The OpenAI adapter accepts a finite, positive request timeout in seconds. It defaults to 30 seconds and can be changed with `OPENAI_TIMEOUT_SECONDS`. Values such as `nan`, `inf`, zero, and negative numbers are rejected as invalid configuration before a network request is attempted.

## 1. About ROSE

Project ROSE is my personal Windows desktop AI assistant project. My goal is to bring AI conversation, voice interaction, and a desktop HUD together in one application.

The visual direction is a dark interface with red and blue accents. I want the assistant to be useful and conversational, but also careful with actions that could affect files, settings, or the computer.

## 2. Requirements

The current baseline is:

- Windows 10 or Windows 11
- Python 3.11 or newer (64-bit recommended)
- Internet access when installing the build backend or using the OpenAI provider

PyQt6 is required for the optional desktop HUD. Install it through the desktop extra below. Microphone and speaker support are not implemented yet.

## 3. First-time setup

From the repository folder in PowerShell:

1. Install Python 3.11 or newer.
2. Clone or download this repository.
3. Open PowerShell in the project folder.
4. Create a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   ```

5. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

6. Install the local package in editable mode:

   ```powershell
   python -m pip install -e .

   For the desktop HUD, install the optional PyQt6 extra:

   ```powershell
   python -m pip install -e ".[desktop]"
   ```
   ```

   The build backend is declared in `pyproject.toml`. If it is not already installed, pip may need internet access to download it.

7. Check the package version:

   ```powershell
   python -m rose --version
   ```

8. Run the current bootstrap smoke check:

   ```powershell
   python -m rose
   ```

   It prints a status message and exits. To launch the desktop HUD, use `python -m rose --desktop` after installing the desktop extra.

9. (Optional) Start the text-only terminal chat after configuring `OPENAI_API_KEY` in this same PowerShell session:

   ```powershell
   python -m rose --chat
   ```

   This makes live provider requests and may incur usage charges. Type `/exit` or `/quit` to leave. It does not execute computer actions or launch the desktop HUD.

10. Run the test suite:

   ```powershell
   python -m unittest discover -v
   ```

If PowerShell blocks activation, this command changes the execution policy only for the current PowerShell process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then try activating the environment again.

## 4. AI provider and API keys

ROSE has provider-neutral contracts in `rose/core/providers.py`:

- `ChatMessage` represents a system, user, or assistant message.
- `ChatResponse` represents the assistant's reply and may include the model name.
- `AIProvider` defines the `complete(messages)` method that provider adapters implement.
- `ProviderError` is the common base exception for provider request failures.

The first concrete adapter is `OpenAIChatProvider` in `rose/providers/openai.py`:

- It sends chat messages to OpenAI's Chat Completions endpoint using Python's standard library.
- `OpenAIChatProvider.from_env()` reads `OPENAI_API_KEY` from the process environment.
- `OPENAI_MODEL` selects the model and defaults to `gpt-4o-mini`.
- `OPENAI_TIMEOUT_SECONDS` sets the request timeout in seconds and defaults to `30`; it must be a positive, finite number representable as a Python float; excessively large values are rejected.
- It returns the common `ChatResponse` type and raises sanitized `ProviderError` messages for HTTP, network, and malformed-response failures.
- It does not print the API key or include it in its error messages.
- It does not automatically load a local `.env` file. The `.env.example` file is a template only.

The initial conversation orchestrator is `AssistantSession` in `rose/core/assistant.py`. It accepts any object implementing `AIProvider`, optionally sends a system prompt, includes successful previous turns in follow-up requests, and exposes a read-only history snapshot. A turn is added to history only after the provider returns a valid `ChatResponse`; a provider failure or invalid response leaves the previous history unchanged. Calling `reset()` clears the conversation while keeping the configured system prompt.

Example usage after configuring the process environment:

```python
from rose.core.assistant import AssistantSession
from rose.providers import OpenAIChatProvider

provider = OpenAIChatProvider.from_env()
assistant = AssistantSession(
    provider,
    system_prompt="You are ROSE, a helpful desktop assistant.",
    max_history_turns=12,
)
reply = assistant.send("Hello, ROSE.")
print(reply.content)
```

This example makes a real API request and may incur usage charges. Check the provider's current pricing and account limits before using it. The automated tests mock the network; they do not verify a live API key, account, model availability, or network connection.

The assistant session keeps conversation history in memory only. By default it retains the latest 20 successful exchanges; set `max_history_turns` to another positive integer to change that limit, or to `None` to keep unlimited history. The limit is applied after a successful provider response, so a failed request does not discard existing context. The configured system prompt is sent on every request and is not counted as a conversation turn. This is a turn-count limit, not a token budget: unusually long messages can still exceed a provider's context limit. The session does not persist chats, stream responses, retry requests, or execute tools. It is available through the opt-in `python -m rose --chat` terminal command, but it is not yet connected to a desktop conversation interface.

The `.env.example` file is a template only. When configuring credentials:

- Create API keys through the provider's official dashboard.
- Make `OPENAI_API_KEY` available as an environment variable to the process that launches ROSE.
- Set `OPENAI_MODEL` if you want a model other than the default.
- Set `OPENAI_TIMEOUT_SECONDS` to a positive number if you need a different network timeout (for example, `60` for slower connections).
- Keep real keys out of source code, screenshots, chat messages, and Git commits.
- If a key is accidentally exposed, revoke it and generate a replacement.
- Check provider pricing and usage limits before making requests.

## 5. Running and testing

The current runnable commands include a bootstrap check, an opt-in terminal chat, and the optional desktop HUD:

- `python -m rose --version` prints the package version.
- `python -m rose` confirms that the package entry point runs and clearly reports that the HUD is not implemented.
- `python -m rose --chat` starts an opt-in text-only terminal conversation using `OPENAI_API_KEY`, `OpenAIChatProvider`, and `AssistantSession`. Enter `/exit` or `/quit` to close it. Provider failures are reported without displaying raw exception details. This mode does not execute system actions.
- `python -m rose --desktop` launches the PyQt6 chat HUD and animated ROSE character. Install the optional dependency first with `python -m pip install -e ".[desktop]"`. If no API key is configured, the HUD still opens but AI requests show a safe setup message.
- `python -m unittest discover -v` runs the standard-library unit tests, including mocked provider, assistant-session, and terminal-entrypoint tests.

The `AssistantSession` can be used from Python code to coordinate text conversations through a configured provider, but there is not yet a chat window, voice pipeline, assistant tool executor, or Windows desktop launcher. Do not treat the bootstrap message or the provider/session foundation alone as a completed application.

When reporting a bug, include the OS, Python version, steps to reproduce, and the relevant error message. Remove API keys and personal information from logs first.

## Character engine foundation

The first character-engine layer is implemented in `rose/character/` and uses only the Python standard library. Create one shared `EventBus`, pass it to `AssistantSession(event_bus=...)`, and construct `CharacterController(event_bus)`. The controller subscribes to backend events and maintains the canonical character state. Call `controller.close()` when the owning application component shuts down.

Example wiring:

```python
from rose.core.events import AssistantEvent, AssistantEventType, EventBus
from rose.core.assistant import AssistantSession
from rose.character import CharacterController
from rose.character.character_renderer import CharacterRenderer
from rose.providers import OpenAIChatProvider

bus = EventBus()
character = CharacterController(bus)
renderer = CharacterRenderer(character)
session = AssistantSession(OpenAIChatProvider.from_env(), event_bus=bus)
reply = session.send("Hello ROSE")

# Future microphone/TTS components publish actual device/playback events:
bus.publish(AssistantEvent(AssistantEventType.TTS_STARTED))
bus.publish(AssistantEvent(AssistantEventType.TTS_AUDIO_LEVEL, level=0.6))
bus.publish(AssistantEvent(AssistantEventType.TTS_FINISHED))
frame = renderer.render()  # consumed later by the HUD on its UI thread
character.close()
```

The amplitude event must come from the actual TTS playback pipeline. The synchronizer does not capture a microphone, play audio, or invent speech activity. The current desktop HUD does not yet include microphone/STT or TTS playback; the character therefore keeps its mouth closed until a real TTS integration publishes amplitude samples. It clamps amplitude samples, applies a noise gate and smoothing, and returns a mouth-open value only while TTS is marked active. A future audio integration should publish `TTS_STARTED`, amplitude samples as `TTS_AUDIO_LEVEL`, and `TTS_FINISHED`; interruption should publish `USER_INTERRUPTED`.

The assistant session publishes `REQUEST_RECEIVED`, `THINKING`, and either `RESPONSE_READY` or `REQUEST_FAILED`. Each request lifecycle event carries a request ID so late events from an older request do not overwrite the state of a newer request. The event bus isolates observer exceptions so an animation/UI failure cannot break the AI request.

`CharacterRenderer` remains the toolkit-neutral frame contract. `RoseCharacterWidget` in `rose/character/qt_widget.py` is the optional PyQt6 renderer: it draws an original vector character and animates breathing, blinking, gaze, and controller-driven expressions. The desktop window uses a worker thread for provider requests so the UI stays responsive. `character_config.toml` is loaded by the HUD. The linked Live2D reference is only a style reference; its post is marked for sale/commissions, so its model files and artwork are not redistributed or copied.

## 6. Current and planned components

| Component | Status | Purpose |
|---|---|---|
| Python package and bootstrap | Implemented | Provides package metadata and a basic startup check |
| Action safety policy | Foundation implemented | Evaluates whether a proposed action is allowed, needs confirmation, or is blocked |
| Provider contract | Foundation implemented | Defines provider-neutral chat messages, responses, and the adapter interface |
| OpenAI provider adapter | Initial implementation | Sends Chat Completions requests and normalizes responses; uses mocked tests |
| Assistant session | Initial implementation | Coordinates in-memory turns through any compatible provider; retains 20 successful turns by default with a configurable limit; no persistence or token-aware trimming |
| Terminal chat command | Initial implementation | Connects the OpenAI adapter to the assistant session for opt-in text chat; no tools or system-action execution |
| Character engine foundation | Initial implementation | Event-driven state controller, transition model, renderer frame contract, settings model, and TTS amplitude mapping; no visible HUD or audio device integration yet |
| Additional providers | Planned | Adds local or hosted adapters through the same interface |
| Voice | Planned | Handles speech input and spoken output |
| Interface | Initial implementation | Optional PyQt6 chat HUD with an original animated vector character; advanced voice controls and settings editor remain planned |
| Launcher | Planned | Starts the application on Windows |

The safety policy is a decision helper only; it does not execute or enforce system actions by itself. The assistant session handles text conversation only and does not invoke system actions or tools.

## 7. Safety and permissions

ROSE should be clear about what it is doing. Sensitive actions should require confirmation instead of happening silently.

Examples include:

- deleting or overwriting files
- changing important system settings
- installing software
- running commands with elevated permissions
- sending messages or publishing content
- accessing private account information

The current policy helper permits read-only actions, requires confirmation for reversible changes, and blocks destructive or unknown-risk actions by default. The confirmation flag must be an actual boolean; other values raise a `TypeError` instead of being treated as approval. The helper is not yet connected to an action executor.

Do not give ROSE passwords, recovery codes, or other secrets in chat.

## 8. Troubleshooting

### Python command not found

Install Python and enable the option to add it to PATH, or use the Windows Python launcher (`py`).

### Virtual environment activation is blocked

Use the process-scoped PowerShell execution-policy command shown in the setup section, then activate the environment again.

### Editable installation fails

Check the Python version and internet connection. Pip may need to download the declared setuptools build backend. Keep the full error message before changing package versions.

### OpenAI API key is missing

The adapter reads the process environment; it does not load `.env` automatically. Check whether `OPENAI_API_KEY` is configured for the same process or terminal that launches ROSE. Do not paste the key into an issue or screenshot.

### OpenAI request fails

Check the HTTP status, network connection, configured model, and provider account limits. The adapter deliberately omits response bodies from errors to avoid exposing sensitive information. Automated tests use mocked responses, so they cannot confirm live account or model access.

### Voice is delayed or unavailable

Voice support is planned but not implemented. When it is added, test text mode first and then check microphone permissions and selected audio devices.

## 9. Development roadmap

1. [x] Set up the Python package and application bootstrap entry point.
2. [x] Build the assistant core and connect provider implementations (provider contract, OpenAI adapter, bounded in-memory conversation session, and opt-in terminal chat path are implemented; desktop HUD integration remains).
3. [x] Create the first PyQt6 desktop HUD with the original animated vector character and dark red/blue styling.
4. [ ] Add microphone capture, speech recognition, and spoken responses, publishing real audio/TTS events to the character engine.
5. [ ] Add character art/animation assets, settings loading, logs, and a Windows launcher.
6. [ ] Test the integrated features and document a stable release.

## 10. Keeping this manual current

This guide should change alongside the code. If a command or feature is not present in the current implementation, treat it as planned rather than available.

## 11. Discord development notifications

The GitHub Actions workflow in `.github/workflows/discord-logs.yml` can post a commit summary to Discord after a push to `main` or `master`. It is a push notifier, not a separate scheduled daily digest; a daily report appears only when the scheduled development run pushes a commit.

To enable it:

1. Create a webhook in your Discord channel settings.
2. Open the GitHub repository and go to **Settings → Secrets and variables → Actions**.
3. Create a repository secret named `DISCORD_WEBHOOK_URL`.
4. Paste the webhook URL into GitHub's secret-value field and save it.

Do not paste the webhook URL into ChatGPT, source code, `.env.example`, or a commit. If the secret is not configured, the workflow skips the notification with a warning instead of failing the run.

---

**Project:** Project ROSE  
**Maintainer:** Nyxen  
**Status:** In development
