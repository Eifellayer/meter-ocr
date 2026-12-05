"""0.7.13: the roller readers taken over from VisionState help the setup to read the fitted row."""

from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import known_window

SOURCE = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")
WANTED = ("00501", "00502")


class RollerReaders(TestCase):
    def test_both_readers_read_the_fitted_row_first(self):
        start = SOURCE.index("def fitted(layout):")
        body = SOURCE[start:SOURCE.index("if attempt.known_window is not None and attempt.known_window[1] != captured:", start)]
        self.assertIn("for read_rollers in (wheel_shadow.read, paddle_shadow.read):", body)
        self.assertLess(body.index("wheel_shadow.read"), body.index("OCR_PROFILES[0]), (wide, OCR_PROFILES[0])"))
        self.assertIn("len(reading) == whole", body, "only a reading of the whole row counts")
        self.assertIn("except (OSError, ValueError, TypeError, RuntimeError, IndexError) as error:", body,
                      "without the readers the setup goes on with the text recognition")

    def test_a_reader_showing_the_whole_reading_is_enough(self):
        self.assertEqual(known_window.vote(["00501"], WANTED), (True, "00501"))
        self.assertEqual(known_window.vote(["00502", "?050?"], WANTED), (True, "00502"))

    def test_a_reader_with_one_wrong_digit_is_completed_by_the_others(self):
        self.assertEqual(known_window.vote(["06501", "?050?", "?050?"], WANTED), (True, "00501"))

    def test_readers_showing_another_number_do_not_count(self):
        self.assertFalse(known_window.vote(["73914", "73914"], WANTED)[0])
        self.assertFalse(known_window.vote(["10500", "?0?0?"], WANTED)[0], "the row upside down")
