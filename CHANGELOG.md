# Changelog

## 2026-12-05

- Added a per-user Qt lock in the application-data directory so only one ROSE desktop HUD can run at a time; the lock is released when the HUD exits.
- Added tests for lock acquisition, duplicate-instance rejection, and Qt lock behavior in desktop CI.

## 2026-12-05

- Changed launcher-entered OpenAI API keys to travel through a one-launch stdin pipe instead of the child process environment; the launcher never writes the key to settings files.
- Added entrypoint and launcher-process tests for the one-time credential handoff.

## 2026-12-05

- Fixed custom character event dispatch to preserve valid falsey callable dispatchers, with regression coverage for queue-like callable objects.
- Fixed a launcher control-flow bug where successful settings saves returned no success value, preventing the Launch ROSE action from continuing.
- Routed desktop character events through a queued Qt signal so assistant-worker events update character state on the UI thread rather than mutating UI-owned animation state directly.
- Kept the character engine toolkit-neutral by adding an optional event-dispatch callback; synchronous dispatch remains the default outside the Qt HUD.
- Added a regression test proving a custom dispatcher can defer character-state mutation until the event is delivered.
- Added Windows Python 3.11/3.13 unit-test and compile jobs, plus a Windows PyQt6 offscreen character-render smoke test.

## 2026-12-05

- Added a dedicated PyQt6 ROSE Launcher with General & AI and Character settings tabs.
- Added one-click launch of the existing desktop HUD, process status monitoring, and a shortcut to the configuration folder.
- Added editable OpenAI model selection and a masked API-key field. API keys are passed only to the launched process and are never written to configuration files.
- Added persistent character visibility, animation quality, scale, HUD position, voice-sync toggle, and animation-intensity settings.
- Added launcher preference persistence and tests for settings round-tripping and invalid model values.

## 2026-12-05

- Added an optional PyQt6 desktop HUD launched with \`python -m rose --desktop\`; the existing terminal chat remains available with \`--chat\`.
- Added an original procedural vector character renderer with idle breathing, timed blinking, mouse gaze, state-driven listening/thinking/sleeping/happy/error expressions, and a crimson/electric-blue HUD palette.
- Connected the desktop chat window to the existing \`AssistantSession\` and \`EventBus\`; requests run on a worker thread so provider latency does not freeze the interface.
- Added TOML settings loading for character visibility, quality, size, anchor, voice sync, and animation intensity, plus configuration tests.
- Added the optional \`desktop\` dependency extra. The core install remains dependency-free.
- The linked third-party Live2D post is marked for sale/commissions, so its model/artwork is not reused. The ROSE renderer is original vector artwork.
- Microphone/STT capture and real TTS playback are still not present; mouth movement is driven only by actual TTS amplitude events and remains closed without them.
