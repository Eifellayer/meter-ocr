"""0.7.27: after a check confirmed with one decimal less the shown reading does not run ahead.

While the roller left out passes from 9 to 0 the roller before it is between two numbers and
was shown as the higher one; the next complete check then stepped the reading back.
"""

from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run  # noqa: E402

CAMERA = "camera.meter"


def shown(reading, decimals=2):
    return {"camera": CAMERA, "reading": reading, "decimals": decimals, "integer_digits": 5, "image_time": 1}


class CautiousCoarseReading(TestCase):
    def test_unreadable_roller_shows_the_lower_value(self):
        readings = ["10727.8?", "10727.8?"]
        self.assertEqual("10727.7", run.cautious_coarse_reading("10727.8?", readings, 1))

    def test_roller_between_nine_and_zero_shows_the_lower_value(self):
        readings = ["10727.89", "10727.80", "10727.8?"]
        self.assertEqual("10727.7", run.cautious_coarse_reading("10727.8?", readings, 1))

    def test_roller_clearly_away_from_the_change_keeps_the_value(self):
        readings = ["10727.83", "10727.84"]
        self.assertEqual("10727.8?", run.cautious_coarse_reading("10727.8?", readings, 1))

    def test_the_lower_value_carries_into_the_digits_before(self):
        self.assertEqual("10726.9", run.cautious_coarse_reading("10727.0?", ["10727.0?"] * 2, 1))
        self.assertEqual("10699.99", run.cautious_coarse_reading("10700.00?", [], 2))
        self.assertEqual("00999,9", run.cautious_coarse_reading("01000,0?", [], 1))

    def test_two_rollers_left_out_look_at_the_first_of_them(self):
        self.assertEqual("10727.7", run.cautious_coarse_reading("10727.8??", ["10727.89?", "10727.80?"], 1))
        self.assertEqual("10727.8??", run.cautious_coarse_reading("10727.8??", ["10727.84?", "10727.85?"], 1))

    def test_whole_cubic_metres_are_left_alone(self):
        self.assertEqual("10727.?", run.cautious_coarse_reading("10727.?", ["10727.?"] * 2, 0))
        self.assertEqual("00000.0?", run.cautious_coarse_reading("00000.0?", [], 1))


class ShownReadingAfterACoarseCheck(TestCase):
    def test_the_next_complete_check_no_longer_steps_back(self):
        history = {"standalone_reading": shown("10727.65")}
        coarse = shown(run.cautious_coarse_reading("10727.8?", ["10727.8?"] * 2, 1), decimals=1)
        history["standalone_reading"] = run.next_standalone(history, coarse)
        self.assertEqual("10727.7", history["standalone_reading"]["reading"])
        complete = shown("10727.72")
        self.assertIs(complete, run.next_standalone(history, complete))

    def test_a_finer_reading_shown_before_stays(self):
        for before in ("10727.79", "10727.82"):
            history = {"standalone_reading": shown(before)}
            coarse = shown(run.cautious_coarse_reading("10727.8?", [], 1), decimals=1)
            kept = run.next_standalone(history, coarse)
            self.assertEqual(before, (kept or history["standalone_reading"])["reading"])


class PictureTimeAfterACoarseCheck(TestCase):
    """0.7.28: a coarser check that confirms the shown reading moves its picture time on."""

    def test_confirmed_shown_reading_gets_the_new_time(self):
        previous = shown("10782.42")
        lowered = {**shown("10782.3", decimals=1), "image_time": 7}
        kept = run.confirmed_by_coarse(previous, lowered, "10782.4??")
        self.assertEqual(("10782.42", 2, 7), (kept["reading"], kept["decimals"], kept["image_time"]))

    def test_a_reading_the_check_did_not_confirm_is_left_alone(self):
        lowered = {**shown("10782.3", decimals=1), "image_time": 7}
        self.assertIsNone(run.confirmed_by_coarse(shown("10782.52"), lowered, "10782.4??"))
        self.assertIsNone(run.confirmed_by_coarse(None, lowered, "10782.4??"))
        self.assertIsNone(run.confirmed_by_coarse(shown("10782.4", decimals=1), lowered, "10782.4??"))
