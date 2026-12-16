"""0.7.30: einzelne unklare Stellen aus Rollen- und Zeilen-Leser ergänzen (Schattenmodus)."""

import json
import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import background_view  # noqa: E402
import experiments  # noqa: E402

BOXES = [(index * 10, 0, index * 10 + 10, 20) for index in range(8)]


def result(text, **extra):
    return {"reading": text, **extra}


class DigitFillTests(unittest.TestCase):
    def fill(self, reading, first, second, decimals=2):
        return experiments.digit_fill(reading, [first, second], decimals, 5)

    def test_unclear_decimals_are_filled_where_both_readers_agree(self):
        self.assertEqual("12345.67?", self.fill("12345.6??", result("12345679"), result("12345672")))
        self.assertEqual("12345.67?", self.fill("12345.???", result("12345671"), result("12345673")))

    def test_a_misread_whole_number_of_one_reader_does_not_block(self):
        # The row reader takes a 7 for a 1; the established reading is sure of that place.
        self.assertEqual("12745.38?", self.fill("12745.3??", result("12745381"), result("12145385")))

    def test_disagreeing_readers_on_an_unclear_place_fill_nothing(self):
        self.assertIsNone(self.fill("12345.6??", result("12345679"), result("12345689")))
        self.assertIsNone(self.fill("1234?.6??", result("12345679"), result("12346679")))

    def test_a_contradicted_sure_decimal_fills_nothing(self):
        self.assertIsNone(self.fill("12345.6??", result("12345779"), result("12345779")))

    def test_incomplete_or_missing_reader_results_fill_nothing(self):
        self.assertIsNone(self.fill("12345.6??", result("1234567"), result("12345672")))
        self.assertIsNone(self.fill("12345.6??", {"unavailable": "no_model"}, result("12345672")))
        self.assertIsNone(experiments.digit_fill("12345.6??", [result("12345672")], 2, 5))

    def test_a_clear_reading_is_left_alone(self):
        self.assertIsNone(self.fill("12345.67?", result("12345679"), result("12345679")))

    def test_reader_fill_hands_over_what_the_readers_returned(self):
        seen = []
        experiments.reader_fill("12345.6??", None, BOXES, 2, 5,
                                (lambda register, boxes: result("12345679"),
                                 lambda register, boxes: result("12145672", confidence=.9)), seen=seen)
        self.assertEqual(["12345679", "12145672"], [item["reading"] for item in seen])


class ReviewTests(unittest.TestCase):
    def test_a_fill_between_two_confirmed_readings_counts_as_right(self):
        state = {}
        self.assertEqual([], experiments.review_digit_fill(state, "ocr_only", "12345.10?", 2, 5))
        self.assertEqual([], experiments.review_digit_fill(
            state, "ocr_unclear", "12345.???", 2, 5, candidate={"reading": "12345.17?"}, image="b1"))
        reviews = experiments.review_digit_fill(state, "ocr_only", "12345.23?", 2, 5)
        self.assertEqual([(12345170, 12345100, 12345230, True, "b1")],
                         [(item["litres"], item["before"], item["after"], item["agree"], item["image"])
                          for item in reviews])
        self.assertEqual(12345230, state["last"])
        self.assertNotIn("open", state)

    def test_a_fill_outside_the_confirmed_range_counts_as_wrong(self):
        state = {"last": 12345100}
        experiments.review_digit_fill(state, "standalone_pending", "12345.???", 2, 5,
                                      candidate={"reading": "12345.92?"})
        reviews = experiments.review_digit_fill(state, "ocr_only", "12345.23?", 2, 5)
        self.assertEqual([False], [item["agree"] for item in reviews])

    def test_without_a_confirmed_reading_before_nothing_is_kept(self):
        state = {}
        experiments.review_digit_fill(state, "ocr_unclear", "12345.???", 2, 5, candidate={"reading": "12345.17?"})
        self.assertNotIn("open", state)

    def test_a_reading_confirmed_with_fewer_decimals_does_not_close_the_review(self):
        state = {"last": 12345100}
        experiments.review_digit_fill(state, "ocr_unclear", "12345.???", 2, 5, candidate={"reading": "12345.17?"})
        self.assertEqual([], experiments.review_digit_fill(state, "ocr_only", "12345.2??", 2, 5))
        self.assertEqual(1, len(state["open"]))

    def test_only_the_newest_fills_are_kept(self):
        state = {"last": 12345100}
        for _ in range(experiments.DIGIT_FILL_OPEN + 3):
            experiments.review_digit_fill(state, "ocr_unclear", "12345.???", 2, 5,
                                          candidate={"reading": "12345.17?"})
        self.assertEqual(experiments.DIGIT_FILL_OPEN, len(state["open"]))


class ShadowSwitchTests(unittest.TestCase):
    def test_it_is_a_shadow_procedure_and_runs_in_the_check(self):
        self.assertIn("digit_fill", experiments.SHADOW_PROCEDURES)
        self.assertIn("digit_fill", experiments.SHADOW_PROCEDURES_EN)
        self.assertFalse(experiments.shadow_active({"experiments_enabled": False}, "digit_fill"))
        self.assertTrue(experiments.shadow_active({"experiments_enabled": True}, "digit_fill"))
        source = (APP / "run.py").read_text(encoding="utf-8")
        self.assertIn('shadow_log.enabled(active_rules, "digit_fill")', source)
        self.assertIn('shadow_log.record("digit_fill"', source)


class BackgroundViewTests(unittest.TestCase):
    def test_places_the_check_left_open_do_not_count_as_different(self):
        text = "\n".join(json.dumps(entry) for entry in (
            {"kind": "idle", "experiment": {"stable": "12345.67?", "wheel_reader": {"reading": "12345674"}}},
            {"kind": "idle", "experiment": {"stable": "12345.67?", "wheel_reader": {"reading": "12345664"}}},
            {"kind": "idle", "experiment": {"stable": "12345.67?", "wheel_reader": {"reading": "123456?4"}}},
        ))
        counted = background_view.summary(text)["experiments"]["wheel_reader"]
        self.assertEqual((1, 1, 1), (counted["same"], counted["different"], counted["unclear"]))


if __name__ == "__main__":
    unittest.main()
