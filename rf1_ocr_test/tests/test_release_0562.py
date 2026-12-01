"""0.5.62: routine checks run one OCR engine at a time; the self-setup keeps full speed."""

import sys
import time
import unittest
from pathlib import Path
from threading import Thread
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import check_cost  # noqa: E402
import run  # noqa: E402


class QuietTests(unittest.TestCase):
    def run_three(self):
        start = check_cost.begin()

        def work():
            with check_cost.ocr_run():
                time.sleep(.05)

        threads = [Thread(target=work) for _ in range(3)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return check_cost.finish(start)["ocr_parallel"]

    def test_outside_the_setup_one_engine_runs_at_a_time(self):
        self.assertFalse(check_cost.fast())
        self.assertEqual(1, self.run_three())

    def test_during_the_setup_engines_run_side_by_side(self):
        with check_cost.fast_phase():
            self.assertTrue(check_cost.fast())
            self.assertGreater(self.run_three(), 1)
        self.assertFalse(check_cost.fast())

    def test_routine_checks_read_one_digit_after_the_other(self):
        with patch.object(run, "usable_cores", return_value=4), \
                patch.object(run.os, "getloadavg", return_value=(0.1, 0, 0)):
            self.assertEqual(1, run.digit_workers())
            with check_cost.fast_phase():
                self.assertGreater(run.digit_workers(), 1)

    def test_a_failing_engine_releases_its_turn(self):
        with self.assertRaises(RuntimeError):
            with check_cost.ocr_run():
                raise RuntimeError
        self.assertEqual(1, self.run_three())

    def test_the_foreground_setup_runs_in_a_fast_phase(self):
        source = (APP / "run.py").read_text(encoding="utf-8")
        self.assertIn("calibration_worker = Thread(target=setup_at_full_speed,", source)
        self.assertIn("if job is not None and not job.background:\n            with check_cost.fast_phase():", source)


if __name__ == "__main__":
    unittest.main()
