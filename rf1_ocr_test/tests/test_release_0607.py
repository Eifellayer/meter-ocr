"""0.6.7: unklare Ziffern werden ergänzt, wenn Rollen- und Zeilen-Leser übereinstimmen."""

import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import experiments  # noqa: E402

BOXES = [(index * 10, 0, index * 10 + 10, 20) for index in range(8)]


def reader(text, **extra):
    return lambda register, boxes: {"reading": text, **extra}


class ReaderFillTests(unittest.TestCase):
    def fill(self, reading, first, second, decimals=2):
        return experiments.reader_fill(reading, None, BOXES, decimals, 5, (first, second))

    def test_agreeing_readers_fill_unclear_digits(self):
        self.assertEqual("10665.43?", self.fill("1066?.4??", reader("10665437"), reader("10665434", confidence=.9)))
        self.assertEqual("10663.63", self.fill("10663.?3", reader("10663630"), reader("10663638", confidence=.92)))

    def test_disagreeing_readers_fill_nothing(self):
        self.assertIsNone(self.fill("1066?.4??", reader("10665437"), reader("10655437", confidence=.95)))

    def test_a_contradiction_to_a_sure_digit_fills_nothing(self):
        self.assertIsNone(self.fill("1066?.4??", reader("10765437"), reader("10765437", confidence=.95)))

    def test_an_unsure_row_reader_fills_nothing(self):
        self.assertIsNone(self.fill("1066?.4??", reader("10665437"), reader("10665437", confidence=.6)))
        self.assertIsNone(self.fill("1066?.4??", reader("10665437"), reader("1066543", confidence=.95)))
        self.assertIsNone(self.fill("1066?.4??", reader("10665437"),
                                    reader("10665437", confidence=.95, digits_missing=True)))
        self.assertIsNone(self.fill("1066?.4??", lambda register, boxes: {"unavailable": "no_model"},
                                    reader("10665437", confidence=.95)))

    def test_a_clear_reading_is_left_alone(self):
        self.assertIsNone(self.fill("10665.43?", reader("10665437"), reader("10665437", confidence=.95)))

    def test_it_is_an_experiment_that_is_off_until_chosen(self):
        self.assertIn("reader_fill", experiments.EXPERIMENTS)
        self.assertFalse(experiments.shadow_active({"experiments_enabled": True, "experiments": {}}, "reader_fill"))
        source = (APP / "run.py").read_text(encoding="utf-8")
        self.assertIn('experiments.shadow_active(active_rules, "reader_fill")', source)
        self.assertIn('ocr_method = "reader_fill"', source)


if __name__ == "__main__":
    unittest.main()
