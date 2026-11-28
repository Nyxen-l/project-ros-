"""Tests for the ROSE bootstrap command."""

import io
import unittest
from contextlib import redirect_stdout

from rose import __version__
from rose.__main__ import main


class MainTests(unittest.TestCase):
    def test_default_command_reports_incomplete_hud(self):
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main([])

        self.assertEqual(exit_code, 0)
        self.assertIn("desktop HUD is not implemented yet", output.getvalue())

    def test_version_flag_prints_package_version(self):
        output = io.StringIO()
        with redirect_stdout(output):
            with self.assertRaises(SystemExit) as raised:
                main(["--version"])

        self.assertEqual(raised.exception.code, 0)
        self.assertIn(__version__, output.getvalue())


if __name__ == "__main__":
    unittest.main()
