"""0.7.21: rollers and pointer dials of a water meter are read together.

The case of the night of 12.12.: the meter stood at 502.9359 m³, the last roller between 2 and 3.
A re-read of the rollers gave 00504 (and 00503), a second picture "confirmed" it and a whole
cubic metre was booked although the pointers stood still at ,9357.
"""

from pathlib import Path
import sys
import tempfile
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import digit_library  # noqa: E402
import pointer_dials  # noqa: E402
import run  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WATER = {"meter_kind": "water", "fraction_digits": 0, "max_flow_lph": 1500, "rotation": 65}
STAMP = 1_797_040_000.0


def dials(fraction=.9357):
    digits = [int(char) for char in f"{fraction:.4f}"[2:]]
    return {"result": {"fraction": fraction, "digits": digits}}


def history(total=502.9359, accepted=STAMP - 1800, **more):
    return {"pointer_reading": {"total": total, "accepted_time": accepted, "dials": 4,
                                "search": run.POINTER_SEARCH}, **more}


class WholeByPointers(TestCase):
    def test_tonights_case(self):
        decide = pointer_dials.whole_by_pointers
        self.assertEqual(decide(504, 502.9359, .9357, .5, 1.5), (None, "misread"))
        self.assertEqual(decide(503, 502.9359, .9357, .5, 1.5), (502, "turning"))
        self.assertEqual(decide(502, 502.9359, .9357, .5, 1.5), (502, "fits"))

    def test_dials_past_zero_roller_behind(self):
        self.assertEqual(pointer_dials.whole_by_pointers(502, 502.95, .05, .2, 1.5), (503, "behind"))
        self.assertEqual(pointer_dials.whole_by_pointers(503, 502.95, .05, .2, 1.5), (503, "fits"))

    def test_real_use_over_a_long_gap_is_kept(self):
        self.assertEqual(pointer_dials.whole_by_pointers(503, 502.10, .20, 2, 1.5), (503, "fits"))
        self.assertEqual(pointer_dials.possible_wholes(502.10, .20, 2, 1.5), [502, 503, 504])

    def test_lower_is_left_to_the_correction(self):
        self.assertEqual(pointer_dials.whole_by_pointers(501, 502.5, .5, .2, 1.5), (501, "lower"))

    def test_without_stored_total_nothing_changes(self):
        self.assertEqual(pointer_dials.whole_by_pointers(504, None, .9, .2, 1.5), (504, "fits"))


class RollersByPointers(TestCase):
    def check(self, reading, known=None, fraction=.9357, captured=STAMP):
        with patch.object(run, "read_dials", return_value=dials(fraction)), patch.object(run.debug_log, "record"):
            return run.rollers_by_pointers(known or history(), b"picture", WATER, reading, captured)

    def test_misread_is_made_unreadable_so_no_second_picture_confirms_it(self):
        reading, note = self.check("00504")
        self.assertEqual(reading, "0050?")
        self.assertIn("passen nicht zu den Zeigern", note)

    def test_turning_roller_takes_the_lower_number(self):
        self.assertEqual(self.check("00503"), ("00502", "Letzte Rolle nach den Zeigern: 503 -> 502."))

    def test_fitting_reading_unchanged(self):
        self.assertEqual(self.check("00502"), ("00502", None))

    def test_running_lower_series_is_the_reference(self):
        # The stored total is the misread (503.9357); the lower readings being checked say 502.
        known = history(total=503.9357, lower_series=[[STAMP - 600, 502000]])
        self.assertEqual(self.check("00504", known)[0], "0050?")
        self.assertEqual(self.check("00503", known)[0], "00502")
        self.assertEqual(self.check("00502", known), ("00502", None))

    def test_no_pointers_no_jump_over_half_a_cubic_metre(self):
        with patch.object(run, "read_dials", return_value={"result": None}), patch.object(run.debug_log, "record"):
            reading, _ = run.rollers_by_pointers(history(total=502.30, accepted=STAMP - 600), b"p", WATER,
                                                 "00503", STAMP)
            self.assertEqual(reading, "0050?")
            self.assertEqual(run.rollers_by_pointers(history(total=502.93, accepted=STAMP - 600), b"p", WATER,
                                                     "00503", STAMP)[0], "00503")

    def test_no_pointers_no_more_than_can_have_run(self):
        # 0.7.22: the case of 04:14 - one dial not found, the rollers read two too high.
        with patch.object(run, "read_dials", return_value={"result": None}), patch.object(run.debug_log, "record"):
            known = history(total=503.9356, accepted=STAMP - 360, lower_series=[[STAMP - 600, 502000]])
            self.assertEqual(run.rollers_by_pointers(known, b"p", WATER, "00504", STAMP)[0], "0050?")
            self.assertEqual(run.rollers_by_pointers(known, b"p", WATER, "00503", STAMP)[0], "00503")
            self.assertEqual(run.rollers_by_pointers(known, b"p", WATER, "00502", STAMP)[0], "00502")

    def test_missing_picture_time_does_not_open_the_door(self):
        # 0.7.22: without a picture time the check took 24 hours and let 00504 through.
        known = history(total=502.9356)
        known["pointer_reading"]["at"] = STAMP - 600
        with patch.object(run.time, "time", return_value=STAMP):
            self.assertEqual(self.check("00504", known, captured=None)[0], "0050?")

    def test_learnt_flow_counts_not_the_configured_maximum(self):
        # 0.7.23: the case of 04:47 - 6 m³/h configured, 1.5 m³/h learnt, half an hour.
        known = history(total=502.9356, accepted=STAMP - 1700)
        known.update(flow_peaks={str(day): 700 for day in range(10)}, flow_peak_samples=50)
        rules = {**WATER, "max_flow_lph": 6000}
        with patch.object(run, "read_dials", return_value=dials(.9355)), patch.object(run.debug_log, "record"):
            self.assertEqual(run.rollers_by_pointers(known, b"p", rules, "00504", STAMP)[0], "0050?")

    def test_gas_and_meters_without_pointers_untouched(self):
        self.assertEqual(run.rollers_by_pointers(history(), b"p", {**WATER, "meter_kind": "gas"}, "00504", STAMP),
                         ("00504", None))
        self.assertEqual(run.rollers_by_pointers({}, b"p", WATER, "00504", STAMP), ("00504", None))


class TakeBack(TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.library = digit_library.DigitLibrary(Path(self.folder.name) / "lib.json")
        self.library.digits = {"4": {"n": 2, "v": [0.0] * 560}, "2": {"n": 40, "v": [0.0] * 560}}

    def tearDown(self):
        self.folder.cleanup()

    def test_booked_misread_is_taken_back_when_the_pointers_stood_still(self):
        # After three lower readings: anchor still at the misread, floor at the proved 502.
        counter = {"timestamp": STAMP, "reading_litres": 502000, "step_litres": 1000, "total_litres": 3000,
                   "start_total": 0, "anchor_litres": 504000, "anchor_time": STAMP - 3600, "anchor_step": 1000,
                   "floor_litres": 502000, "pending_litres": None, "pending_time": None, "pending_step": None}
        updated = history(total=503.9357, reading_with_pointers=503.9357,
                          precise_consumption={"base": 0, "total_litres": 2938})
        with patch.object(run, "read_dials", return_value=dials(.9357)), patch.object(run.debug_log, "record"), \
                patch.object(digit_library, "LIBRARY", self.library):
            self.assertEqual(run.take_back_roller_jump(updated, counter, b"picture", WATER), 2000)
        self.assertEqual(counter["total_litres"], 1000)
        self.assertEqual((counter["anchor_litres"], counter["reading_litres"]), (502000, 502000))
        self.assertAlmostEqual(updated["pointer_reading"]["total"], 502.9357)
        self.assertAlmostEqual(updated["reading_with_pointers"], 502.9357)
        self.assertEqual(updated["precise_consumption"]["total_litres"], 1938)
        self.assertNotIn("4", self.library.digits, "the misread 4 learnt from two pictures is forgotten")
        self.assertIn("2", self.library.digits)

    def test_nothing_taken_back_when_water_ran(self):
        counter = {"timestamp": STAMP, "total_litres": 3000, "start_total": 0, "anchor_litres": 504000,
                   "floor_litres": 503000, "step_litres": 1000}
        with patch.object(run, "read_dials", return_value=dials(.40)), patch.object(run.debug_log, "record"):
            self.assertEqual(run.take_back_roller_jump(history(total=503.9357), counter, b"p", WATER), 0)
        self.assertEqual(counter["total_litres"], 3000)

    def test_only_for_water(self):
        counter = {"total_litres": 3000, "anchor_litres": 504000, "floor_litres": 502000}
        self.assertEqual(run.take_back_roller_jump(history(), counter, b"p", {**WATER, "meter_kind": "gas"}), 0)


class Texts(TestCase):
    def test_changelog(self):
        self.assertTrue("## 0.7.21" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
