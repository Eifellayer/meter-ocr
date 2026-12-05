"""0.7.10: a digit row found upside down is read the other way up as well."""

from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import known_window
from calibration import Layout

WANTED = ("00501", "00502")


class UpsideDown(TestCase):
    def layout(self, rotation):
        return Layout((10, 20, 110, 220), rotation, 100, known_window.uniform_boxes((100, 300, 900, 500), 5), "known_window")

    def test_twin_is_half_a_turn_away_with_mirrored_cells(self):
        twin = known_window.upside_down(self.layout(69))
        self.assertEqual(twin.rotation, -111)
        self.assertEqual(twin.digit_boxes[0], (100, 500, 260, 700))
        self.assertEqual(twin.digit_boxes[-1], (740, 500, 900, 700))
        self.assertEqual(known_window.upside_down(twin), self.layout(69))
        self.assertEqual(known_window.upside_down(self.layout(-111)).rotation, 69)
        self.assertEqual(known_window.upside_down(self.layout(0)).rotation, 180)
        self.assertEqual(known_window.upside_down(self.layout(180)).rotation, 0)

    def test_trace_counts_matches_and_contradictions(self):
        self.assertEqual(known_window.trace("?0?0?", WANTED), 4, "zeros read upside down still look like zeros")
        self.assertEqual(known_window.trace("?050?", WANTED), 6)
        self.assertEqual(known_window.trace("10500", WANTED), 0, "the whole row upside down contradicts")
        self.assertEqual(known_window.trace("?????", WANTED), 0)

    def test_setup_reads_both_ways_before_searching(self):
        source = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")
        self.assertIn("twin = known_window.upside_down(layout)", source)
        self.assertIn("if known_window.trace(twin_text, wanted) > known_window.trace(upright_text, wanted):", source)
        self.assertIn("layout, start = twin, twin_start", source)

    def test_a_row_beside_the_earlier_one_confirms(self):
        source = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")
        self.assertIn("confirmed = with_row(earlier, rect, turn)", source)
        self.assertIn("known_window.row_of(earlier.digit_boxes), wanted, logged(reader(earlier)),", source)
