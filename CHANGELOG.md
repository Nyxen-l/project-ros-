## 2027-01-01

- Added a regression test confirming Ollama model discovery rejects non-object entries in the model list with a sanitized provider error, rather than attempting to read fields from an unexpected value.

## 2026-12-31

- Added timeout-boundary regression coverage for Ollama model discovery, ensuring boolean and integer-overflow timeout values are rejected before any network request.

## 2026-12-30

- Deduplicated installed Ollama model IDs while preserving the server's first-seen order, so a future launcher model picker will not show repeated choices. Added a mocked regression test for repeated and whitespace-padded IDs.

## 2026-12-29

- Fixed the saved-provider regression fixtures to write valid TOML, so the tests exercise unsupported string and non-string provider values rather than malformed syntax. This corrects the CI failure found on the December 28 commit.

## 2026-12-28

- Reject unsupported or non-string saved AI provider values instead of silently falling back to OpenAI. This prevents malformed settings from unexpectedly selecting a hosted provider; added regression coverage for unknown strings and non-string TOML values.

## 2026-12-27

- Hardened launcher startup against unreadable, malformed, or structurally invalid `launcher_settings.toml` files. The launcher now reports a concise configuration error instead of exposing a TOML traceback; added regression tests for malformed TOML, invalid [ai] structure, read failures, and launcher error reporting.

## 2026-12-26

- Verified the December 25 Ollama HTTP-error redaction regression in the complete GitHub Actions suite: Python 3.11, Python 3.13, and the PyQt6 character-render smoke test all passed. The Discord log workflow also completed successfully; its job result confirms workflow completion, not independent delivery verification.

## 2026-12-25

- Added a regression test proving that Ollama model-discovery HTTP errors expose only the status code and do not leak response-body details from a local service or proxy.

# Changelog

## 2026-12-24

- Added read-only Ollama model discovery using the documented OpenAI-compatible `GET /v1/models` endpoint. The helper validates the configured endpoint, bounds response reads to 1 MiB, applies a short timeout, and rejects malformed model-list payloads. Added mocked regression tests; launcher model dropdown integration remains the next step.

## 2026-12-23

- Made terminal chat startup fail cleanly when launcher settings cannot be read or contain malformed TOML. ROSE now gives a concise recovery hint without exposing parser details or entering the chat loop. Added a regression test for malformed settings.

## 2026-12-22

- Updated terminal chat startup to use the same saved OpenAI/Ollama provider, model, and endpoint settings as the desktop HUD, with explicit `ROSE_PROVIDER`, `ROSE_MODEL`, and `ROSE_BASE_URL` environment overrides. Added regression coverage for default and local-provider selection.

## 2026-12-21

- Corrected the instruction manual to match the implemented OpenAI/Ollama launcher selection and desktop startup integration. Documented remaining local-service discovery, installed-model listing, and connection-test limitations.

## 2026-12-20

- Hardened Ollama endpoint validation with structured HTTP(S) URL parsing. Reject malformed hosts/ports, embedded credentials, query strings, and fragments before any network request; added regression coverage for accepted and rejected endpoints.

## 2026-12-19

- Hardened launcher TOML settings validation by rejecting control characters in model names and local endpoints. Added regression coverage for control-character rejection and quoted/backslash value round-tripping.

## 2026-12-18

- Connected the launcher and desktop session to the shared provider factory. The General & AI tab now selects OpenAI or Ollama, persists the provider/model/local endpoint without credentials, and preserves legacy model-only settings as OpenAI defaults. Added settings round-trip, migration, and validation tests.

## 2026-12-17

- Added a provider factory that creates OpenAI or Ollama adapters from explicit settings, supports a caller-supplied environment mapping for OpenAI credentials, and rejects unknown provider names. Added offline unit tests for provider selection and configuration isolation. The launcher and desktop session still need integration with this factory.

## 2026-12-16

- Bounded Ollama response reads to 4 MiB and reject oversized responses with a sanitized provider error, preventing unbounded response-body memory use. Added a mocked regression test and corrected the manual to distinguish the available Python adapter from the still-unwired desktop provider selection.

## 2026-12-15

- Added an Ollama local chat adapter implementing the shared AIProvider contract. It supports configurable local endpoints, model names, bounded request timeouts, non-streaming chat responses, and sanitized connection/response errors. Network behavior is covered with mocked tests; a running Ollama service is not required for the test suite.

## 2026-12-14

- Exposed the provider-neutral `AIProvider`, `ChatMessage`, `ChatResponse`, and `ProviderError` contracts from the public `rose.providers` package alongside the OpenAI adapter. This gives future local or third-party adapters one stable import surface.

## 2026-12-13

- Hardened OpenAI environment configuration: an explicitly supplied `environ` value must implement `Mapping`. Invalid containers now raise a sanitized `ProviderError` instead of leaking an `AttributeError`.

## 2026-12-11

- Hardened the action policy boundary: `evaluate_action` now rejects raw strings and other non-`ActionRisk` values instead of silently treating them as an unknown risk. This keeps callers on the explicit risk enum contract.

## 2026-12-10

- Corrected desktop provider-failure messages to use the dedicated ERROR speaker label, matching the existing error bubble styling.

## 2026-12-09

- Added distinct crimson/blue transcript bubbles for user messages, ROSE replies, and errors. Transcript rendering now escapes speaker names and message content before inserting rich text.

## 2026-12-08

- Added compact local-time timestamps to desktop chat messages so conversation turns are easier to follow.

## 2026-12-07

- Added a New conversation control to the desktop HUD. It clears the visible transcript and in-memory conversation history while preserving the system prompt, and is disabled during active requests to avoid racing an in-flight response.

## 2026-12-06

- Fixed the launcher settings-save result so a successful save returns `True`; this allows the Launch ROSE button to continue starting the desktop HUD instead of stopping after saving settings.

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
- Added an optional PyQt6 desktop HUD launched with `python -m rose --desktop`; the existing terminal chat remains available with `--chat`.
- Added an original procedural vector character renderer with idle breathing, timed blinking, mouse gaze, state-driven listening/thinking/sleeping/happy/error expressions, and a crimson/electric-blue HUD palette.
- Connected the desktop chat window to the existing `AssistantSession` and `EventBus`; requests run on a worker thread so provider latency does not freeze the interface.
- Added TOML settings loading for character visibility, quality, size, anchor, voice sync, and animation intensity, plus configuration tests.
- Added the optional `desktop` dependency extra. The core install remains dependency-free.
- The linked third-party Live2D post is marked for sale/commissions, so its model/artwork is not reused. The ROSE renderer is original vector artwork.
- Microphone/STT capture and real TTS playback are still not present; mouth movement is driven only by actual TTS amplitude events and remains closed without them.
