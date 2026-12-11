"""Unit tests for ROSE's conservative action policy."""
import unittest

from rose.core.safety import ActionRisk, evaluate_action


class EvaluateActionTests(unittest.TestCase):
    def test_read_only_action_is_allowed_without_confirmation(self):
        decision = evaluate_action(ActionRisk.READ_ONLY)
        self.assertTrue(decision.allowed)
        self.assertFalse(decision.requires_confirmation)

    def test_reversible_action_requires_confirmation(self):
        decision = evaluate_action(ActionRisk.REVERSIBLE)
        self.assertFalse(decision.allowed)
        self.assertTrue(decision.requires_confirmation)

    def test_confirmed_reversible_action_is_allowed(self):
        decision = evaluate_action(ActionRisk.REVERSIBLE, confirmed=True)
        self.assertTrue(decision.allowed)
        self.assertFalse(decision.requires_confirmation)

    def test_destructive_action_is_blocked_even_if_confirmed(self):
        decision = evaluate_action(ActionRisk.DESTRUCTIVE, confirmed=True)
        self.assertFalse(decision.allowed)

    def test_unknown_action_is_blocked(self):
        decision = evaluate_action(ActionRisk.UNKNOWN, confirmed=True)
        self.assertFalse(decision.allowed)

    def test_non_boolean_confirmation_is_rejected(self):
        for value in ("yes", 1, None):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    evaluate_action(ActionRisk.REVERSIBLE, confirmed=value)

    def test_non_enum_risk_values_are_rejected(self):
        for value in ("read_only", "destructive", None, object()):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    evaluate_action(value)


if __name__ == "__main__":
    unittest.main()
