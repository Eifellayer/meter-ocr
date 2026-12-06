"""0.7.16: sensors lost in a restart of Home Assistant come back without waiting for a reading."""

from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RUN = (ROOT / "run.py").read_text(encoding="utf-8")
URL = "http://supervisor/core/api/states/sensor.rf1_test"


class Answer:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def missing(url, token=None, timeout=8):
    raise HTTPError(url, 404, "Not Found", None, None)


class RestoreLostStates(TestCase):
    def setUp(self):
        run._published_states.clear()
        run._last_bodies.clear()
        run._core_backoff.update(failures=0, until=0.0)
        self.sent = []

        def fake_open(request, timeout=10):
            self.sent.append((request.full_url, request.data))
            return Answer()

        self.enterContext(patch.object(run, "open_core", fake_open))

    def test_lost_states_are_written_again(self):
        run.publish_state(URL, {"state": "1"}, "token")
        run.publish_state(URL + "_2", {"state": "2"}, "token")
        self.sent.clear()
        with patch.object(run, "get_bytes", missing):
            self.assertEqual(2, run.restore_lost_states("token"))
        self.assertEqual({URL, URL + "_2"}, {url for url, _ in self.sent})

    def test_nothing_is_written_while_home_assistant_still_has_the_states(self):
        run.publish_state(URL, {"state": "1"}, "token")
        self.sent.clear()
        with patch.object(run, "get_bytes", lambda url, token=None, timeout=8: b"{}"):
            self.assertEqual(0, run.restore_lost_states("token"))
        self.assertEqual([], self.sent)

    def test_other_errors_do_not_write(self):
        run.publish_state(URL, {"state": "1"}, "token")
        self.sent.clear()

        def unreachable(url, token=None, timeout=8):
            raise OSError("502 Bad Gateway")

        with patch.object(run, "get_bytes", unreachable):
            self.assertEqual(0, run.restore_lost_states("token"))
        self.assertEqual([], self.sent)

    def test_old_states_stay_gone(self):
        run.publish_state(URL, {"state": "1"}, "token")
        body, stamp = run._last_bodies[URL]
        run._last_bodies[URL] = (body, stamp - run.STATE_RESTORE_MAX_AGE - 1)
        self.sent.clear()
        with patch.object(run, "get_bytes", missing):
            self.assertEqual(0, run.restore_lost_states("token"))
        self.assertEqual([], self.sent)

    def test_the_last_body_survives_a_failed_write(self):
        run.publish_state(URL, {"state": "1"}, "token")

        def failing(request, timeout=10):
            raise OSError("restart")

        with patch.object(run, "open_core", failing):
            with self.assertRaises(OSError):
                run.publish_state(URL + "_2", {"state": "x"}, "token")
        self.assertNotIn(URL, run._published_states)
        self.assertIn(URL, run._last_bodies)
        run._core_backoff.update(failures=0, until=0.0)
        self.sent.clear()
        with patch.object(run, "get_bytes", missing):
            self.assertEqual(1, run.restore_lost_states("token"))
        self.assertEqual([(URL, b'{"state": "1"}')], self.sent)

    def test_no_check_during_the_backoff(self):
        run.publish_state(URL, {"state": "1"}, "token")
        run._core_backoff.update(failures=1, until=run.time.monotonic() + 30)
        self.sent.clear()
        with patch.object(run, "get_bytes", missing):
            self.assertEqual(0, run.restore_lost_states("token"))
        self.assertEqual([], self.sent)

    def test_the_app_starts_the_check(self):
        self.assertIn('Thread(target=keep_states, args=(token,), daemon=True, name="state-keeper").start()', RUN)
        self.assertEqual(60, run.STATE_WATCH_SECONDS)
