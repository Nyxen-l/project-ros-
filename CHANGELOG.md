# Changelog

Notable project changes are recorded here. Dates use YYYY-MM-DD.

## 2026-11-28

- Added a conservative action policy in `rose/core/safety.py`.
- Read-only actions are permitted; reversible changes require explicit confirmation.
- Destructive and unknown-risk actions are blocked by default.
- Added unit tests covering all four policy outcomes.
- The policy evaluates permissions only; it does not execute system actions.
