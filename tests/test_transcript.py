"""Tests for transcript presentation helpers."""
import unittest
from datetime import datetime, timezone

from rose.ui.transcript import format_message_timestamp


class TranscriptTimestampTests(unittest.TestCase):
    def test_formats_hour_and_minute(self):
        moment = datetime(2026, 12, 8, 9, 7, tzinfo=timezone.utc)
        self.assertEqual(format_message_timestamp(moment), "09:07")

    def test_uses_current_time_when_omitted(self):
        self.assertRegex(format_message_timestamp(), r"^\d{2}:\d{2}$")

    def test_rejects_non_datetime_values(self):
        with self.assertRaises(TypeError):
            format_message_timestamp("09:07")


if __name__ == "__main__":
    unittest.main()
