# Project ROSE

*A personal desktop AI assistant I'm building for Windows.*

ROSE combines AI conversation with an original animated desktop character and a dedicated launcher for startup and preferences.

## Features

- **Launcher and settings** — open a control center with one-click launch, model selection, and character preferences.
- **AI conversation** — connect through the OpenAI provider or the Ollama local-model adapter, with local-time labels and distinct, safely escaped user/ROSE/error message bubbles.
- **Animated desktop HUD** — original vector character with event-driven expressions and a crimson/electric-blue theme.
- **Configurable character** — visibility, quality, scale, screen anchor, voice-sync toggle, and animation intensity.
- **Credential privacy** — an optional masked API-key field passes the key to the launched process only; the key is never written to a settings file.

## Quick start

From the repository folder in PowerShell:

\`\`\`powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop]"
python -m rose --launcher
\`\`\`

The launcher has **Launch ROSE**, **General & AI**, and **Character** sections. General & AI lets you choose OpenAI or Ollama and configure the model and local endpoint. Settings are saved in \`launcher_settings.toml\` and \`character_config.toml\` in the project folder. API keys are not stored in either file.

You can also start components directly. Terminal chat uses the same saved provider/model/endpoint settings as the desktop HUD (with `ROSE_PROVIDER`, `ROSE_MODEL`, and `ROSE_BASE_URL` environment overrides):

\`\`\`powershell
python -m rose --desktop
python -m rose --chat
python -m unittest discover -v
\`\`\`

The desktop opens without an API key, but chat requests need \`OPENAI_API_KEY\`. You may set it in the environment before starting the launcher, or enter it in the launcher's masked field for a single launch.

## Current limitations

ROSE is in development. Microphone capture, speech recognition, TTS playback, persistent chat history, and computer-action execution are not implemented. Character mouth movement responds only to actual TTS amplitude events.

## Documentation

See [INSTRUCTION_MANUAL.md](INSTRUCTION_MANUAL.md) for setup, configuration, and troubleshooting.
