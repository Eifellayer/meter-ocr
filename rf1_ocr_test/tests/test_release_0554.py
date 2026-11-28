"""0.5.54: the automatic repair counts the frame both profiles read before it tries variants of the old one."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import calibration  # noqa: E402
from calibration import REPAIR_GRACE_ATTEMPTS, REPAIR_GRACE_SECONDS, Calibration, Layout  # noqa: E402

RULES = {"decimals": 2, "fraction_digits": 3, "integer_digits": 5, "max_flow_lph": 6000,
         "crop": "51,190,486,528", "rotation": 34, "width": 314}
# The saved frame no longer fits after the camera settled by a few pixels; it is the larger one.
OLD = Layout((51, 190, 486, 528), 34, 314)
NEW = Layout((46, 184, 469, 516), 35, 314, method="register_window")
READINGS = {OLD: "??2?2.74?", NEW: "10592.74?"}


class RepairOrderTests(unittest.TestCase):
    def repair(self, pictures=1):
        job = Calibration(40, 0, automatic=True, simplified=True, attempt_limit=40, duration=600,
                          known_good_layout=OLD)
        swept = []
        decisions = []

        def angle_read(layout, profile):
            swept.append(layout)
            return "?????.???"

        with patch.object(calibration, "layouts", return_value=[OLD, NEW]):
            for number in range(pictures):
                picture = Image.new("RGB", (800, 600), (40 + number, 40, 40))
                swept.clear()
                job.examine(picture, None, {"reference_required": False}, 100 + 90 * number, RULES,
                            lambda layout, profile: READINGS.get(layout, "?????.???"),
                            # The time for one picture is over once the angle variants were read.
                            lambda: bool(swept), on_decision=decisions.append,
                            refine_read=angle_read, angle_read=angle_read)
        return job, decisions

    def test_the_frame_both_profiles_read_is_counted_before_variants_of_the_old_one(self):
        job, decisions = self.repair()
        self.assertEqual(NEW, job.candidate)
        self.assertEqual(1, job.confirmations)
        self.assertIn(decisions[-1], ("accepted", "accepted_partial"))

    def test_a_repair_with_a_first_hit_may_finish_confirming(self):
        job, _ = self.repair()
        self.assertEqual(40 + REPAIR_GRACE_ATTEMPTS, job.attempt_limit)
        self.assertEqual(600 + REPAIR_GRACE_SECONDS, job.duration)
        job.attempts = 40
        self.assertFalse(job.search_exhausted())

    def test_the_extra_attempts_are_granted_once(self):
        job, _ = self.repair(pictures=3)
        self.assertEqual(40 + REPAIR_GRACE_ATTEMPTS, job.attempt_limit)

    def test_a_repair_without_a_hit_ends_as_before(self):
        job = Calibration(40, 0, automatic=True, simplified=True, attempt_limit=40, duration=600)
        job.attempts = 40
        self.assertTrue(job.search_exhausted())

    def test_a_setup_by_hand_gets_no_extra_attempts(self):
        job = Calibration(40, 0, simplified=True, rank_candidates=True, attempt_limit=40)
        with patch.object(calibration, "layouts", return_value=[NEW]):
            job.examine(Image.new("RGB", (800, 600), (40, 40, 40)), None, {"reference_required": False}, 100,
                        RULES, lambda layout, profile: "10592.74?", lambda: False)
        self.assertEqual(40, job.attempt_limit)


class StandstillThresholdTests(unittest.TestCase):
    def pair(self, changed=()):
        import stationary
        boxes = [(index * 30, 0, index * 30 + 30, 50) for index in range(8)]
        before = Image.new("RGB", (240, 50), (30, 30, 30))
        after = before.copy()
        for index in range(8):
            # A digit as a bright bar; a roller that moved on shows it a little brighter and wider.
            before.paste((200, 200, 200), (index * 30 + 12, 10, index * 30 + 18, 40))
            wide = 21 if index in changed else 18
            after.paste((203, 203, 203), (index * 30 + 12, 10, index * 30 + wide, 40))
        return stationary.compare({"register": before, "boxes": boxes, "image": "a"},
                                  {"register": after, "boxes": boxes, "image": "b"})

    def test_an_unchanged_counter_is_stationary(self):
        record = self.pair()
        self.assertTrue(record["stationary"])

    def test_a_roller_that_differs_clearly_more_than_the_others_has_moved(self):
        record = self.pair(changed=(6,))
        self.assertLess(record["diff"][6], 12)
        self.assertEqual([7], record["moving"])
        self.assertFalse(record["stationary"])


if __name__ == "__main__":
    unittest.main()
