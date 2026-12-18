"""Tests for character state, event, transition, and voice synchronization."""
import unittest
from rose.core.events import AssistantEvent, AssistantEventType, EventBus
from rose.character.animation_manager import AnimationManager
from rose.character.character_controller import CharacterController
from rose.character.character_renderer import CharacterRenderer
from rose.character.character_states import CharacterState
from rose.character.config import CharacterConfig
from rose.character.voice_sync import VoiceSynchronizer

class CharacterEngineTests(unittest.TestCase):
    def setUp(self):
        self.bus = EventBus()
        self.controller = CharacterController(self.bus, transition_seconds=0.2)

    def tearDown(self):
        self.controller.close()

    def emit(self, kind, **kwargs):
        self.bus.publish(AssistantEvent(kind, **kwargs))

    def test_microphone_and_request_lifecycle(self):
        self.emit(AssistantEventType.MICROPHONE_STARTED)
        self.assertEqual(self.controller.state, CharacterState.LISTENING)
        self.emit(AssistantEventType.MICROPHONE_STOPPED)
        self.emit(AssistantEventType.REQUEST_RECEIVED, request_id="r1")
        self.assertEqual(self.controller.state, CharacterState.THINKING)
        self.emit(AssistantEventType.RESPONSE_READY, request_id="r1")
        self.assertEqual(self.controller.state, CharacterState.IDLE)

    def test_custom_dispatcher_can_queue_events_before_state_mutation(self):
        queued = []
        controller = CharacterController(self.bus, event_dispatcher=queued.append)
        try:
            self.emit(AssistantEventType.REQUEST_RECEIVED, request_id="queued")
            self.assertEqual(controller.state, CharacterState.IDLE)
            self.assertEqual(len(queued), 1)

            # A Qt queued signal invokes this callback later on the UI thread.
            controller.handle_event(queued.pop())
            self.assertEqual(controller.state, CharacterState.THINKING)
        finally:
            controller.close()

    def test_falsey_callable_dispatcher_is_preserved(self):
        class FalseyDispatcher:
            def __init__(self):
                self.events = []
            def __bool__(self):
                return False
            def __call__(self, event):
                self.events.append(event)

        dispatcher = FalseyDispatcher()
        controller = CharacterController(self.bus, event_dispatcher=dispatcher)
        try:
            self.emit(AssistantEventType.REQUEST_RECEIVED, request_id="falsey")
            self.assertEqual(controller.state, CharacterState.IDLE)
            self.assertEqual(len(dispatcher.events), 1)
            controller.handle_event(dispatcher.events.pop())
            self.assertEqual(controller.state, CharacterState.THINKING)
        finally:
            controller.close()

    def test_stale_request_events_are_ignored(self):
        self.emit(AssistantEventType.REQUEST_RECEIVED, request_id="old")
        self.emit(AssistantEventType.REQUEST_RECEIVED, request_id="new")
        self.emit(AssistantEventType.REQUEST_FAILED, request_id="old")
        self.assertEqual(self.controller.state, CharacterState.THINKING)
        self.emit(AssistantEventType.REQUEST_FAILED, request_id="new")
        self.assertEqual(self.controller.state, CharacterState.ERROR)

    def test_tts_and_interruption_control_mouth(self):
        self.emit(AssistantEventType.TTS_STARTED)
        self.emit(AssistantEventType.TTS_AUDIO_LEVEL, level=0.8)
        self.assertEqual(self.controller.state, CharacterState.SPEAKING)
        self.assertGreater(self.controller.voice.mouth_open, 0)
        self.emit(AssistantEventType.USER_INTERRUPTED)
        self.assertEqual(self.controller.state, CharacterState.IDLE)
        self.assertEqual(self.controller.voice.mouth_open, 0)

    def test_emotion_and_lifecycle_states(self):
        cases = [
            (AssistantEventType.ACTION_COMPLETED, CharacterState.HAPPY),
            (AssistantEventType.CHARACTER_CONFUSED, CharacterState.CONFUSED),
            (AssistantEventType.SLEEP_REQUESTED, CharacterState.SLEEPING),
            (AssistantEventType.WAKE_REQUESTED, CharacterState.IDLE),
            (AssistantEventType.APP_STARTED, CharacterState.GREETING),
            (AssistantEventType.APP_STOPPING, CharacterState.FAREWELL),
        ]
        for event, expected in cases:
            with self.subTest(event=event):
                self.emit(event)
                self.assertEqual(self.controller.state, expected)

    def test_renderer_frame_and_expression(self):
        renderer = CharacterRenderer(self.controller)
        self.emit(AssistantEventType.MICROPHONE_STARTED)
        frame = renderer.render(now=10.1)
        self.assertEqual(frame.state, CharacterState.LISTENING)
        self.assertEqual(frame.expression, "attentive")
        self.assertLessEqual(frame.transition_progress, 1.0)

    def test_voice_sync_is_silent_until_started(self):
        voice = VoiceSynchronizer()
        self.assertEqual(voice.update_amplitude(1.0), 0.0)
        voice.start()
        self.assertGreater(voice.update_amplitude(0.9), 0.0)
        voice.stop()
        self.assertEqual(voice.mouth_open, 0.0)

    def test_voice_sync_rejects_invalid_samples(self):
        voice = VoiceSynchronizer()
        voice.start()
        with self.assertRaises(ValueError):
            voice.update_amplitude(float("nan"))
        with self.assertRaises(TypeError):
            voice.update_amplitude(True)

    def test_smooth_transition_progress(self):
        manager = AnimationManager(0.5)
        manager.transition_to(CharacterState.THINKING, now=2.0)
        self.assertEqual(manager.snapshot(now=2.0).progress, 0.0)
        self.assertEqual(manager.snapshot(now=2.25).progress, 0.5)
        self.assertEqual(manager.snapshot(now=3.0).progress, 1.0)

    def test_config_validation(self):
        with self.assertRaises(ValueError):
            CharacterConfig(quality="ultra")

    def test_observer_failure_does_not_break_dispatch(self):
        received = []
        self.bus.subscribe(lambda event: (_ for _ in ()).throw(RuntimeError("UI failed")))
        self.bus.subscribe(lambda event: received.append(event.type))
        self.emit(AssistantEventType.APP_STARTED)
        self.assertIn(AssistantEventType.APP_STARTED, received)

if __name__ == "__main__":
    unittest.main()
