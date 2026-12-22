import io
from pathlib import Path
import sys
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run  # noqa: E402


class CaptureRetryTests(unittest.TestCase):
    def run_retry(self, outcomes, **options):
        calls, pauses, restarts = [], [], []

        def take():
            calls.append(1)
            outcome = outcomes[len(calls) - 1]
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome

        with redirect_stdout(io.StringIO()):
            result = run.retry_capture(take, sleep=pauses.append, before_retry=lambda: restarts.append(1),
                                       **options)
        return result, len(calls), pauses, len(restarts)

    def test_picture_on_first_try_needs_no_pause(self):
        self.assertEqual(("bild", 1, [], 0), self.run_retry(["bild"]))

    def test_late_camera_is_asked_again_after_a_short_pause(self):
        result = self.run_retry([TimeoutError(), TimeoutError(), "bild"])
        self.assertEqual(("bild", 3, [run.CAPTURE_RETRY_PAUSE] * 2, 2), result)

    def test_last_error_is_raised_when_every_try_fails(self):
        with self.assertRaises(TimeoutError):
            self.run_retry([OSError(), OSError(), TimeoutError()])

    def test_paused_automation_does_not_wait_for_further_tries(self):
        with self.assertRaises(TimeoutError):
            self.run_retry([TimeoutError(), "bild"], stopped=lambda: True)

    def test_other_errors_are_not_repeated(self):
        with self.assertRaises(ValueError):
            self.run_retry([ValueError(), "bild"])


if __name__ == "__main__":
    unittest.main()
