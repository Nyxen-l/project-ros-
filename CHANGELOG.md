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
