# Changelog

## 2026-12-05

- Added an optional PyQt6 desktop HUD launched with `python -m rose --desktop`; the existing terminal chat remains available with `--chat`.
- Added an original procedural vector character renderer with idle breathing, timed blinking, mouse gaze, state-driven listening/thinking/sleeping/happy/error expressions, and a crimson/electric-blue HUD palette.
- Connected the desktop chat window to the existing `AssistantSession` and `EventBus`; requests run on a worker thread so provider latency does not freeze the interface.
- Added TOML settings loading for character visibility, quality, size, anchor, voice sync, and animation intensity, plus configuration tests.
- Added the optional `desktop` dependency extra. The core install remains dependency-free.
- The linked third-party Live2D post is marked for sale/commissions, so its model/artwork is not reused. The ROSE renderer is original vector artwork.
- Microphone/STT capture and real TTS playback are still not present; mouth movement is driven only by actual TTS amplitude events and remains closed without them.


## 2026-12-05

- Added the first event-driven character-engine foundation with canonical ROSE states, deterministic expression identifiers, a thread-safe in-process event bus, and smooth transition calculations.
- Added optional assistant-session lifecycle events so real request start, thinking, response-ready, and failure events can drive the character controller without coupling the AI provider to UI code.
- Added a toolkit-neutral character frame model, validated starter configuration, and a TTS amplitude-to-mouth synchronizer that remains silent unless playback is explicitly marked active.
- Added tests for state transitions, stale request events, observer isolation, renderer snapshots, configuration validation, assistant event emission, and voice synchronization.
- The visible HUD character, character art/animation assets, microphone capture, and live TTS hookup remain follow-up phases because those application layers are not yet present.


## 2026-12-05

- Hardened direct OpenAI timeout construction against extremely large integers that overflow when converted to a float; invalid values now raise a consistent configuration error.
- Added a regression test for unrepresentably large timeout values.


## 2026-12-04

- Hardened OpenAI timeout validation to reject non-finite values (`nan`, `inf`, and `-inf`) in both direct construction and environment configuration, before any network request.
- Added regression tests for non-finite timeout values.


## 2026-12-03

- Added `OPENAI_TIMEOUT_SECONDS` environment configuration for the OpenAI adapter; it defaults to 30 seconds and rejects invalid or non-positive values with a sanitized configuration error.
- Added mocked tests for the default timeout, custom timeout, and invalid timeout settings.


Notable project changes are recorded here. Dates use YYYY-MM-DD.


## 2026-12-02

- Added an opt-in `python -m rose --chat` terminal command that connects `OpenAIChatProvider.from_env()` to `AssistantSession`.
- Added a concise ROSE system prompt, blank-input handling, `/exit` and `/quit` commands, and graceful EOF/Ctrl+C shutdown.
- Provider failures are handled with a generic user-facing message so raw exception details and credentials are not displayed; no computer actions are executed.
- Missing provider configuration exits cleanly with status code 2 and a setup message.
- Added entrypoint tests for provider wiring, missing configuration, safe error recovery, input handling, EOF, and version output.
- Ran 48 standard-library unit tests across the entrypoint, assistant, provider, and safety modules in an isolated Python 3.13.5 harness assembled from the fetched project sources: all passed. No live API request was made.


## 2026-11-30

- Added a configurable conversation-history limit to `AssistantSession`, retaining the latest 20 successful exchanges by default.
- Added `max_history_turns` configuration; positive integers set the retained-turn limit and `None` opts into unlimited history.
- History is trimmed only after a valid provider response, keeps complete user/assistant pairs, and continues to send the configured system prompt.
- Added three focused tests for history trimming, unlimited history, and invalid limits.
- Ran all 11 focused assistant-session tests in an isolated Python 3.13.5 harness: all passed; `compileall` also passed.
- Documented that the turn limit is not a token budget and updated the assistant status and roadmap notes.


- Added `AssistantSession`, a provider-neutral in-memory conversation orchestrator that works with the existing `AIProvider` contract.
- Added optional system prompts, follow-up context, immutable history snapshots, and a reset method.
- Conversation turns are recorded only after a valid `ChatResponse`; provider failures and invalid return values leave existing history unchanged.
- Added eight focused tests for conversation flow, system prompts, reset behavior, provider failures, invalid responses, and input validation.
- Ran the eight focused assistant-session tests in an isolated Python 3.13.5 harness: all passed.
- Ran `compileall` against the assistant module and tests: passed.
- Updated the README and instruction manual with usage, limitations, and roadmap status.
- The session is in-memory only: persistence, context trimming, streaming, retries, tool execution, and desktop UI integration remain planned.

## 2026-11-29

- Hardened the action safety policy so only an actual boolean can count as explicit confirmation; truthy values such as strings or integers are rejected.
- Added a regression test covering non-boolean confirmation values.
- Updated the instruction manual to document strict confirmation handling.
- Ran the focused action-policy tests locally: all 6 passed.

- Added the first concrete `OpenAIChatProvider` adapter using Python's standard library.
- Added environment-based API key configuration through `OPENAI_API_KEY` and model selection through `OPENAI_MODEL`.
- Normalized successful chat completions to the shared `ChatResponse` type.
- Added sanitized provider errors for HTTP, network, and malformed-response failures; credentials and response bodies are not included in error messages.
- Added 13 mocked unit tests for request construction, protocol compatibility, environment configuration, invalid inputs, and error handling.
- Ran the 13 new provider tests locally: all passed. No live OpenAI request was made.
- Updated the README, instruction manual, and environment template to document the adapter and its current limitations.

## 2026-11-28

- Added a conservative action policy in `rose/core/safety.py`.
- Read-only actions are permitted; reversible changes require explicit confirmation.
- Destructive and unknown-risk actions are blocked by default.
- Added unit tests covering all four policy outcomes.
- The policy evaluates permissions only; it does not execute system actions.
- Added `pyproject.toml` with Python 3.11+ package metadata and a `rose` console entry point.
- Added `python -m rose` bootstrap and `--version` support; the bootstrap clearly reports that the desktop HUD is not implemented.
- Added package markers and entry-point tests; `unittest discover` now finds both entry-point and safety tests.
- Updated the README and instruction manual with the current install, run, and test commands.
- Hardened the Discord push notifier so a missing webhook secret skips cleanly instead of failing the workflow.
- Made notification links point directly to the browser commit page and documented secure GitHub secret setup.
- Added provider-neutral `ChatMessage` and `ChatResponse` data types plus the `AIProvider` protocol and `ProviderError` base exception.
- Added seven tests for message validation, provider protocol compatibility, and standard responses.
- Updated the README and instruction manual to distinguish the provider contract foundation from an actual connected AI provider.
- Verified the full standard-library unit test suite locally: 14 tests passed.
- Hardened `ChatResponse` validation so provider adapters cannot return non-string or blank response content, or invalid model identifiers.
- Added tests for invalid response payloads and optional model metadata.
- Verified the complete standard-library unit test suite locally: 19 tests passed.
