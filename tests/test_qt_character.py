"""Offscreen smoke tests for the optional PyQt6 character widget."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import unittest
from rose.character.qt_widget import QT_AVAILABLE, RoseCharacterWidget
from rose.character.config import CharacterConfig
from rose.character.character_controller import CharacterController
from rose.character.character_states import CharacterState
from rose.core.events import AssistantEvent, AssistantEventType, EventBus

if QT_AVAILABLE:
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtWidgets import QApplication

@unittest.skipUnless(QT_AVAILABLE, "PyQt6 desktop extra is not installed")
class QtCharacterSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.bus = EventBus()
        self.controller = CharacterController(self.bus)
        self.widget = RoseCharacterWidget(self.controller, CharacterConfig())
        self.widget.resize(380, 470)

    def tearDown(self):
        self.widget.close()
        self.controller.close()

    def test_widget_renders_to_an_offscreen_image(self):
        self.widget.show()
        self.app.processEvents()
        image = QImage(self.widget.size(), QImage.Format.Format_ARGB32)
        image.fill(0)
        painter = QPainter(image)
        self.widget.render(painter)
        painter.end()
        self.assertFalse(image.isNull())
        self.assertNotEqual(image.pixelColor(190, 235).alpha(), 0)

    def test_real_event_changes_rendered_character_state(self):
        self.bus.publish(AssistantEvent(AssistantEventType.MICROPHONE_STARTED))
        self.assertEqual(self.controller.state, CharacterState.LISTENING)
        self.widget.repaint()
        self.app.processEvents()

if __name__ == "__main__":
    unittest.main()
