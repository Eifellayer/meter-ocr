"""0.7.24: a misread first digit is taken from the verified reading; the water reading no longer
creeps up by 0.1 l per check while no water runs."""

from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import checks  # noqa: E402
import run  # noqa: E402
from test_release_0720 import CENTRES, picture  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STAMP = 1_797_000_000.0
# Gas meter at 10700.117 m³ verified ten minutes ago.
ANCHOR = {"value": 10_700_117, "time": STAMP - 600}


class FirstDigit(TestCase):
    def test_four_read_for_one_is_a_misread(self):
        readings = ["40700.127", "40700.127", "40700.12?"]
        self.assertTrue(checks.leading_digit_misread(readings, ANCHOR, STAMP, 3, 5, 6000))
        normalized, filled = checks.anchored_leading_digits(readings, ANCHOR, STAMP, 3, 5, 6000)
        self.assertEqual(filled, [0])
        self.assertEqual(normalized[0], "10700.127")

    def test_more_than_the_first_digit_wrong_is_no_misread_of_it(self):
        readings = ["40800.127", "40800.127"]
        self.assertFalse(checks.leading_digit_misread(readings, ANCHOR, STAMP, 3, 5, 6000))
        self.assertIsNone(checks.anchored_leading_digits(readings, ANCHOR, STAMP, 3, 5, 6000))

    def test_agreeing_first_digit_untouched(self):
        self.assertFalse(checks.leading_digit_misread(["10700.127"] * 2, ANCHOR, STAMP, 3, 5, 6000))

    def test_without_a_fresh_anchor_nothing_is_corrected(self):
        old = {"value": 10_700_117, "time": STAMP - 10 * 24 * 3600}
        self.assertFalse(checks.leading_digit_misread(["40700.127"] * 2, old, STAMP, 3, 5, 6000))
        self.assertFalse(checks.leading_digit_misread(["40700.127"] * 2, None, STAMP, 3, 5, 6000))

    def test_run_takes_confirmed_misreads_into_the_fill(self):
        source = (ROOT / "run.py").read_text(encoding="utf-8")
        self.assertIn("first_misread = (not manual and ocr_confirmed", source)


class NoCreepWhileStandingStill(TestCase):
    def setUp(self):
        self.history = {}
        self.clock = 1000.0

    def read(self, total):
        fraction = round(total % 1, 4)
        digits = [int(character) for character in f"{fraction:.4f}"[2:]]
        result = {"digits": digits, "values": [0.0] * 4, "mismatch": 0.0, "fraction": fraction,
                  "centres": CENTRES, "layout": {"reversed": False, "turn": "clockwise"}}
        self.clock += 600
        sent = []
        with patch.object(run.debug_log, "record"), \
                patch.object(run.pointer_dials, "find_pointers", return_value=[{"centre": c, "angle": 0} for c in CENTRES]), \
                patch.object(run.pointer_dials, "read_pointers", return_value=result), \
                patch.object(run.pointer_dials, "picture", return_value=None), \
                patch.object(run.time, "time", return_value=self.clock):
            run.pointer_reading(self.history, picture(), {"meter_kind": "water"}, f"{int(total):05d}", "T",
                                self.clock, publish=lambda url, payload, token: sent.append(
                                    (url.rsplit("/", 1)[1], payload["state"])))
        return dict(sent).get(run.PRECISE_ENTITY)

    def test_noise_does_not_creep_up(self):
        self.read(502.7460)
        shown = [self.read(value) for value in (502.7461, 502.7460, 502.7461, 502.7459, 502.7461, 502.7460)]
        self.assertEqual(set(shown), {"502.7460"})

    def test_a_real_drip_counts_once_three_readings_show_it(self):
        self.read(502.7460)
        shown = [self.read(value) for value in (502.7461, 502.7462, 502.7463, 502.7464)]
        self.assertEqual(shown[:2], ["502.7460", "502.7460"])
        self.assertEqual(shown[2:], ["502.7461", "502.7462"])

    def test_larger_steps_count_at_once(self):
        self.read(502.7460)
        self.assertEqual(self.read(502.7520), "502.7520")


class Texts(TestCase):
    def test_changelog(self):
        self.assertTrue("## 0.7.24" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
