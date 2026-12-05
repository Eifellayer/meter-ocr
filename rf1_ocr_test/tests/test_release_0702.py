"""0.7.2: setup of a register without decimals with the entered reading as a guide."""

from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import known_window


def row_reader(true_rect, text):
    """Reads like equally wide cells over a row of digits standing at ``true_rect``."""
    count = len(text)
    true_cell = (true_rect[2] - true_rect[0]) / count
    calls = []

    def read(rect, turn=0):
        calls.append(rect)
        cell = (rect[2] - rect[0]) / count
        if not (rect[1] <= true_rect[1] + 30 and rect[3] >= true_rect[3] - 30):
            return "?" * count
        shown = []
        for index in range(count):
            left, right = rect[0] + index * cell, rect[0] + (index + 1) * cell
            inside = [place for place in range(count)
                      if left - true_cell * .2 <= true_rect[0] + place * true_cell
                      and true_rect[0] + (place + 1) * true_cell <= right + true_cell * .2]
            shown.append(text[inside[0]] if len(inside) == 1 else "?")
        return "".join(shown)

    return read, calls


class KnownWindow(TestCase):
    WANTED = ("00501", "00502")

    def test_agreement_and_acceptance(self):
        self.assertEqual(known_window.agreement("?0501", "00501"), (4, 0))
        self.assertEqual(known_window.agreement("40501", "00501"), (4, 1))
        self.assertTrue(known_window.accepts("?0501", self.WANTED))
        self.assertTrue(known_window.accepts("00502", self.WANTED), "the next number is the meter running on")
        self.assertTrue(known_window.accepts("0050?", self.WANTED), "0.7.8: a last roller between two digits")
        self.assertFalse(known_window.accepts("?050?", self.WANTED), "only one digit may stay unread")
        self.assertFalse(known_window.accepts("005?1", self.WANTED), "a digit in the middle must be read")
        self.assertFalse(known_window.accepts("40501", self.WANTED), "no digit may contradict")
        self.assertFalse(known_window.accepts("??501", self.WANTED))
        self.assertFalse(known_window.accepts("?????", self.WANTED))

    def test_shifted_copy_says_how_far_to_move(self):
        self.assertEqual(known_window.offset("??050", self.WANTED), 1)
        self.assertEqual(known_window.offset("0501?", self.WANTED), -1)
        self.assertEqual(known_window.offset("?0501", self.WANTED), 0)
        self.assertEqual(known_window.offset("?????", self.WANTED), 0)

    def test_row_one_digit_off_and_too_wide_is_found(self):
        read, calls = row_reader((227, 416, 844, 588), "00501")
        rect, _turn, text, best = known_window.search((55, 416, 741, 588), self.WANTED, read, deadline=1, clock=lambda: 0)
        self.assertIsNotNone(rect)
        self.assertTrue(known_window.accepts(text, self.WANTED))
        self.assertLessEqual(len(calls), 8, "the shifted digits lead straight to the row")
        self.assertGreaterEqual(best, 4)

    def test_nothing_is_found_where_no_digits_are(self):
        rect, _turn, text, best = known_window.search((100, 400, 800, 600), self.WANTED, lambda rect, turn: "?????",
                                                      deadline=1, clock=lambda: 0)
        self.assertEqual((rect, text, best), (None, None, 0))

    def test_other_digits_are_not_taken_for_the_reading(self):
        read, _ = row_reader((200, 400, 800, 600), "73914")
        rect, _, _, best = known_window.search((200, 400, 800, 600), self.WANTED, read, deadline=1, clock=lambda: 0)
        self.assertIsNone(rect)
        self.assertLess(best, 3)

    def test_thin_last_digit_needs_a_flat_straight_row(self):
        """0.7.5: the 1 at the end only reads from a flat row turned a little."""
        calls = []

        def read(rect, turn=0):
            calls.append((rect, turn))
            flat = rect[3] - rect[1] <= 240
            return "?0501" if flat and turn == -4 else "?050?"

        rect, turn, text, _ = known_window.search((100, 330, 900, 620), self.WANTED, read, deadline=1, clock=lambda: 0)
        self.assertEqual((turn, text), (-4, "?0501"))
        self.assertLessEqual(rect[3] - rect[1], 240)
        self.assertLessEqual(len(calls), 12)

    def test_unread_ends_make_the_row_wider_first(self):
        """0.7.8: both end digits unread - the row is too narrow."""
        calls = []

        def read(rect, turn=0):
            calls.append(rect)
            return "00501" if rect[2] - rect[0] >= 800 else "?050?"

        rect, _turn, text, _ = known_window.search((150, 360, 850, 640), self.WANTED, read, deadline=1, clock=lambda: 0)
        self.assertEqual(text, "00501")
        self.assertGreaterEqual(rect[2] - rect[0], 800)
        self.assertLessEqual(len(calls), 3)

    def test_search_stops_at_the_deadline(self):
        ticks = iter(range(100))
        read, calls = row_reader((227, 416, 844, 588), "00501")
        known_window.search((500, 100, 900, 200), self.WANTED, read, deadline=3, clock=lambda: next(ticks))
        self.assertLessEqual(len(calls), 3)

    def test_wanted_readings_follow_the_entered_value(self):
        known = {"value": 501_000, "time": 1000}
        self.assertEqual(known_window.wanted_readings(known, 5, 6000, 1000), ("00501", "00502"))
        later = known_window.wanted_readings(known, 5, 6000, 1000 + 3600)
        self.assertEqual((later[0], later[-1], len(later)), ("00501", "00508", 8))
        self.assertEqual(len(known_window.wanted_readings(known, 5, 6000, 1000 + 5 * 3600)), 32)
        self.assertEqual(known_window.wanted_readings(known, 5, 6000, 1000 + 40 * 3600), (),
                         "an old entry no longer says which digits stand there")
        self.assertEqual(known_window.wanted_readings(None, 5, 6000, 0), ())
        self.assertEqual(known_window.wanted_readings({"value": 99_999_000, "time": 0}, 5, 0, 0), ("99999",))

    def test_cells_are_equally_wide(self):
        self.assertEqual(known_window.uniform_boxes((100, 400, 600, 600), 5),
                         ((100, 400, 200, 600), (200, 400, 300, 600), (300, 400, 400, 600),
                          (400, 400, 500, 600), (500, 400, 600, 600)))
        self.assertEqual(known_window.row_of(((100, 400, 200, 600), (500, 380, 600, 610))), (100, 380, 600, 610))
        self.assertIsNone(known_window.row_of(()))


class SetupWiring(TestCase):
    def test_setup_uses_the_search_and_turns_by_itself(self):
        source = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")
        self.assertIn("candidate = known_window_step()", source)
        self.assertIn('control_calibration("turn-right", 0, trigger="auto")', source)
        self.assertIn("whole_range=None, parallel=True)", source, "the search reads without help from the entered value")
        self.assertIn('if trigger != "auto":', source, "a turn by the user ends the automatic turns")
        self.assertIn('attempt.window_evidence.append(sum(character.isdigit() for character in shown))', source,
                      "without an entered reading the digits read are the trace")
        dockerfile = (Path(__file__).resolve().parents[1] / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("known_window.py", dockerfile)
