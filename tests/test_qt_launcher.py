"""Offscreen construction smoke test for the ROSE launcher."""

import unittest

try:
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False

from rose.ui.launcher import launch_launcher


@unittest.skipUnless(QT_AVAILABLE, "PyQt6 desktop extra is not installed")
class LauncherSmokeTests(unittest.TestCase):
    def test_launcher_constructs_and_enters_event_loop(self):
        app = QApplication.instance() or QApplication([])
        QTimer.singleShot(0, app.quit)
        self.assertEqual(launch_launcher(), 0)
        for widget in app.topLevelWidgets():
            widget.close()


if __name__ == "__main__":
    unittest.main()
