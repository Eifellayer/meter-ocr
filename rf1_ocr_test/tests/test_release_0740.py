"""0.7.40: a single misread lower roller must not turn into a correction by filled rollers.

The last roller was hard to read and was filled from the pointers. One picture read the rollers
two cubic metres too low; that started a series of lower readings, every following fill took the
lower number as its reference and the fills confirmed the misread as a correction. The meter then
stood two cubic metres too low for hours, and readings of the right number were rejected.
"""

from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run  # noqa: E402

WATER = {"meter_kind": "water", "fraction_digits": 0, "max_flow_lph": 1500, "rotation": 65}
STAMP = 1_797_040_000.0


def dials(fraction):
    digits = [int(char) for char in f"{fraction:.4f}"[2:]]
    return {"result": {"fraction": fraction, "digits": digits}}


def history(total, lower=None, accepted=STAMP - 900):
    known = {"pointer_reading": {"total": total, "accepted_time": accepted, "dials": 4,
                                 "search": run.POINTER_SEARCH}}
    if lower is not None:
        known["lower_series"] = [[STAMP - 300, lower]]
    return known


class FilledRollerAfterLowerMisread(TestCase):
    def check(self, reading, known, fraction=.9423):
        with patch.object(run, "read_dials", return_value=dials(fraction)), patch.object(run.debug_log, "record"):
            return run.rollers_by_pointers(known, b"picture", WATER, reading, STAMP)

    def test_fill_never_takes_the_lower_series(self):
        known = history(506.9423, lower=504000)
        reading, note = self.check("0050?", known)
        self.assertEqual(reading, "00506")
        self.assertIn("ergänzt", note)

    def test_fill_without_series_unchanged(self):
        self.assertEqual(self.check("0050?", history(506.9423))[0], "00506")

    def test_right_reading_is_not_rejected_by_a_far_lower_series(self):
        self.assertEqual(self.check("00506", history(506.9423, lower=504000)), ("00506", None))

    def test_lower_reading_still_goes_to_the_correction(self):
        # A lower reading is left as it is; only several agreeing real readings can correct.
        self.assertEqual(self.check("00504", history(506.9423, lower=504000)), ("00504", None))

    def test_turning_roller_case_of_0721_unchanged(self):
        # One cubic metre below: the lower series stays the reference, as before.
        known = history(503.9357, lower=502000)
        self.assertEqual(self.check("00503", known, .9357)[0], "00502")
        self.assertEqual(self.check("00504", known, .9357)[0], "0050?")
