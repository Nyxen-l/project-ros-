"""Tests for transcript presentation helpers."""
import unittest
from datetime import datetime, timezone

from rose.ui.transcript import format_message_timestamp, render_message_html


class TranscriptTimestampTests(unittest.TestCase):
    def test_formats_hour_and_minute(self):
        moment = datetime(2026, 12, 8, 9, 7, tzinfo=timezone.utc)
        self.assertEqual(format_message_timestamp(moment), "09:07")

    def test_uses_current_time_when_omitted(self):
        self.assertRegex(format_message_timestamp(), r"^\d{2}:\d{2}$")

    def test_rejects_non_datetime_values(self):
        with self.assertRaises(TypeError):
            format_message_timestamp("09:07")


class TranscriptRenderingTests(unittest.TestCase):
    def test_renders_distinct_user_and_rose_styles(self):
        moment = datetime(2026, 12, 9, 8, 5, tzinfo=timezone.utc)
        user = render_message_html("YOU", "Hello", "user", moment)
        rose = render_message_html("ROSE", "Welcome", "rose", moment)
        self.assertIn("#13283a", user)
        self.assertIn("#2a1728", rose)
        self.assertIn("08:05", user)

    def test_escapes_untrusted_speaker_and_multiline_content(self):
        rendered = render_message_html("<YOU>", "<script>\nhello", "user")
        self.assertIn("&lt;YOU&gt;", rendered)
        self.assertIn("&lt;script&gt;<br>hello", rendered)
        self.assertNotIn("<script>", rendered)

    def test_error_style_uses_error_palette(self):
        rendered = render_message_html("ERROR", "Provider unavailable", "error")
        self.assertIn("#351d25", rendered)
        self.assertIn("#ff9a86", rendered)
        self.assertIn("ERROR", rendered)

    def test_unknown_style_uses_neutral_fallback(self):
        rendered = render_message_html("SYSTEM", "Notice", "unexpected")
        self.assertIn("#172033", rendered)

    def test_rejects_non_string_message_fields(self):
        with self.assertRaises(TypeError):
            render_message_html("ROSE", None)


if __name__ == "__main__":
    unittest.main()
