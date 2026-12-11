"""Conservative permission checks for actions requested by ROSE.

This module deliberately does not execute actions. It only decides whether a
requested action may proceed, needs user confirmation, or must be blocked.
"""
from dataclasses import dataclass
from enum import Enum


class ActionRisk(str, Enum):
    """Risk levels assigned by the caller before an action is executed."""

    READ_ONLY = "read_only"
    REVERSIBLE = "reversible"
    DESTRUCTIVE = "destructive"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class PolicyDecision:
    """A policy result for one proposed action."""

    allowed: bool
    requires_confirmation: bool
    reason: str


def evaluate_action(risk: ActionRisk, *, confirmed: bool = False) -> PolicyDecision:
    """Evaluate an action without performing it.

    Read-only actions are allowed. Reversible changes require explicit user
    confirmation. Destructive and unclassified actions are blocked by default.
    Both the risk classification and confirmation flag must use their
    declared types; untrusted strings are never interpreted as policy values.
    """
    if not isinstance(risk, ActionRisk):
        raise TypeError("The action risk must be an ActionRisk value.")
    if not isinstance(confirmed, bool):
        raise TypeError("The confirmation flag must be a boolean.")

    if risk is ActionRisk.READ_ONLY:
        return PolicyDecision(
            allowed=True,
            requires_confirmation=False,
            reason="Read-only action is permitted.",
        )

    if risk is ActionRisk.REVERSIBLE:
        if confirmed:
            return PolicyDecision(
                allowed=True,
                requires_confirmation=False,
                reason="User confirmation received for a reversible action.",
            )
        return PolicyDecision(
            allowed=False,
            requires_confirmation=True,
            reason="This reversible action needs explicit user confirmation.",
        )

    if risk is ActionRisk.DESTRUCTIVE:
        return PolicyDecision(
            allowed=False,
            requires_confirmation=False,
            reason="Destructive actions are blocked by the default policy.",
        )

    return PolicyDecision(
        allowed=False,
        requires_confirmation=False,
        reason="Unknown action risk is blocked by the default policy.",
    )
