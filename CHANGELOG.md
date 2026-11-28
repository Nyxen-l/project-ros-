# Changelog

Notable project changes are recorded here. Dates use YYYY-MM-DD.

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
