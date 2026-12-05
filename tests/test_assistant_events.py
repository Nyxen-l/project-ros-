"""Verify that AssistantSession publishes character-driving lifecycle events."""
import unittest
from rose.core.assistant import AssistantSession
from rose.core.events import AssistantEventType, EventBus
from rose.core.providers import ChatResponse, ProviderError

class SuccessProvider:
    def complete(self, messages):
        return ChatResponse("ROSE response", "test-model")

class FailureProvider:
    def complete(self, messages):
        raise ProviderError("test failure")

class AssistantEventTests(unittest.TestCase):
    def test_successful_request_publishes_lifecycle(self):
        bus = EventBus()
        seen = []
        bus.subscribe(seen.append)
        session = AssistantSession(SuccessProvider(), event_bus=bus)
        session.send("Hello")
        self.assertEqual(
            [event.type for event in seen],
            [AssistantEventType.REQUEST_RECEIVED, AssistantEventType.THINKING, AssistantEventType.RESPONSE_READY],
        )
        self.assertEqual(len({event.request_id for event in seen}), 1)

    def test_failed_request_publishes_failure_without_history(self):
        bus = EventBus()
        seen = []
        bus.subscribe(seen.append)
        session = AssistantSession(FailureProvider(), event_bus=bus)
        with self.assertRaises(ProviderError):
            session.send("Hello")
        self.assertEqual(seen[-1].type, AssistantEventType.REQUEST_FAILED)
        self.assertEqual(session.history, ())

if __name__ == "__main__":
    unittest.main()
