# Changelog

## 2026-12-06

- Fixed the launcher settings-save result so a successful save returns `True`; this allows the Launch ROSE button to continue starting the desktop HUD instead of stopping after saving settings.

## 2026-12-05

- Hardened saved remote MCP URL validation: reject embedded usernames/passwords, query strings, fragments, malformed hosts, invalid ports, and control characters so secrets cannot be persisted in plain-text connector settings.
- Added regression tests for credential-bearing and malformed remote MCP URLs.
- Added a step-by-step Windows guide for installing Ollama, downloading and testing a local model, connecting it to ROSE, and troubleshooting common setup issues.
- Added a launcher choice between an OpenAI API brain and local Ollama AI.
- Added a loopback-only Ollama chat provider and shared provider selection for the launcher, desktop HUD, and terminal chat.
- Added persistent non-secret provider/model settings and tests for local-mode privacy and provider selection.


## 2026-12-05

- Added optional MCP client transports for local stdio and remote Streamable HTTP, plus a configured direct REST API adapter.
- Added a connector manager that separates server discovery from tool approval and enforces ROSE's action-risk policy before tool execution.
- Added explicit per-tool allowlisting; unapproved and unknown-risk tools are blocked, reversible actions require confirmation, and destructive actions remain blocked.
- Added persistent connector definitions and a Connectors tab in the launcher to add, enable, disable, and remove local stdio and remote HTTPS server configurations.
- Connector definitions contain no credentials and do not launch servers automatically.
- Added automated tests for configuration validation, persistence, permissions, and lifecycle behavior.

## 2026-12-05

- Added a dedicated PyQt6 ROSE Launcher with General & AI and Character settings tabs.
- Added one-click launch of the existing desktop HUD, process status monitoring, and a shortcut to the configuration folder.
- Added editable OpenAI model selection and a masked API-key field. API keys are passed only to the launched process and are never written to configuration files.
- Added persistent character visibility, animation quality, scale, HUD position, voice-sync toggle, and animation-intensity settings.
- Added launcher preference persistence and tests for settings round-tripping and invalid model values.

## 2026-12-05

- Added an optional PyQt6 desktop HUD launched with `python -m rose --desktop`; the existing terminal chat remains available with `--chat`.
- Added an original procedural vector character renderer with idle breathing, timed blinking, mouse gaze, state-driven listening/thinking/sleeping/happy/error expressions, and a crimson/electric-blue HUD palette.
- Connected the desktop chat window to the existing `AssistantSession` and `EventBus`; requests run on a worker thread so provider latency does not freeze the interface.
- Added TOML settings loading for character visibility, quality, size, anchor, voice sync, and animation intensity, plus configuration tests.
- Added the optional `desktop` dependency extra. The core install remains dependency-free.
- The linked third-party Live2D post is marked for sale/commissions, so its model/artwork is not reused. The ROSE renderer is original vector artwork.
- Microphone/STT capture and real TTS playback are still not present; mouth movement is driven only by actual TTS amplitude events and remains closed without them.
