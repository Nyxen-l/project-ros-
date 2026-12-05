"""Tests for the ROSE desktop single-instance lock."""

import tempfile
import unittest
from pathlib import Path

from rose.ui.instance import acquire_instance_lock


class FakeLock:
    def __init__(self, path, *, acquired=True):
        self.path = path
        self.acquired = acquired
        self.timeout = None

    def tryLock(self, timeout):
        self.timeout = timeout
        return self.acquired


class InstanceLockTests(unittest.TestCase):
    def test_creates_user_data_directory_and_acquires_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder) / "ROSE" / "Data"
            created = []

            def factory(path):
                lock = FakeLock(path)
                created.append(lock)
                return lock

            lock = acquire_instance_lock(data_dir, lock_factory=factory)
            self.assertIs(lock, created[0])
            self.assertTrue(data_dir.is_dir())
            self.assertEqual(lock.path, str(data_dir / "rose-desktop.lock"))
            self.assertEqual(lock.timeout, 0)

    def test_returns_none_when_another_instance_owns_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            lock = acquire_instance_lock(
                folder, lock_factory=lambda path: FakeLock(path, acquired=False)
            )
            self.assertIsNone(lock)

    def test_qt_lock_prevents_a_second_instance(self):
        try:
            from PyQt6.QtCore import QLockFile
        except ImportError:
            self.skipTest("PyQt6 desktop extra is not installed")

        with tempfile.TemporaryDirectory() as folder:
            first = acquire_instance_lock(folder)
            self.assertIsNotNone(first)
            try:
                self.assertIsNone(acquire_instance_lock(folder))
            finally:
                first.unlock()
            second = acquire_instance_lock(folder)
            self.assertIsNotNone(second)
            second.unlock()


if __name__ == "__main__":
    unittest.main()
