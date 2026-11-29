"""0.5.58: a factory reset that keeps the statistics also keeps the digit library of the meter."""

import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import run  # noqa: E402


class ResetKeepsLibraryTests(unittest.TestCase):
    def test_keeping_the_statistics_keeps_history_and_digit_library(self):
        self.assertTrue(run.kept_on_reset(run.HISTORY, True))
        self.assertTrue(run.kept_on_reset(run.HISTORY.with_name("digit-library.json"), True))

    def test_settings_and_frames_are_still_reset(self):
        for path in (run.AUTO_RULES, run.SOURCE_SETTINGS, run.GOOD_IMAGE):
            with self.subTest(path=path.name):
                self.assertFalse(run.kept_on_reset(path, True))

    def test_a_full_reset_deletes_everything(self):
        self.assertFalse(run.kept_on_reset(run.HISTORY, False))
        self.assertFalse(run.kept_on_reset(run.HISTORY.with_name("digit-library.json"), False))

    def test_the_reset_clears_the_library_only_without_statistics(self):
        source = (APP / "run.py").read_text(encoding="utf-8")
        self.assertIn("if not keep_statistics:\n                digit_library.LIBRARY.clear()", source)


if __name__ == "__main__":
    unittest.main()
