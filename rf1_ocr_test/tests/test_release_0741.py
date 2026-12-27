"""0.7.41: a reading confirmed with fewer decimals is shown only after a complete check."""

from datetime import datetime, timezone
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import COARSE_HELD_NOTICE, STANDALONE_VERIFIED_NOTICE  # noqa: E402
from i18n import english_result  # noqa: E402
import run  # noqa: E402

SOURCE = {"mode": "esphome", "url": "", "camera": "camera.meter", "reference": ""}


def meter_image(text):
    image = Image.new("RGB", (500, 100), "white")
    font = ImageFont.truetype("DejaVuSansMono.ttf", 66)
    ImageDraw.Draw(image).text((18, 50), text, font=font, fill="black", anchor="lm")
    with BytesIO() as stream:
        image.save(stream, "JPEG")
        return stream.getvalue()


class CoarseHeldTests(TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.paths = {key: self.folder / key for key in (
            "OPTIONS", "HISTORY", "EFFECTIVE_OPTIONS", "SOURCE_SETTINGS", "AUTO_RULES", "NOTIFICATIONS",
            "LANGUAGE_MODES", "AUTO_PAUSED", "DESTINATION", "GOOD_IMAGE", "AUTOMATIC_PREVIEW",
        )}
        self.paths["OPTIONS"].write_text("{}")
        self.paths["SOURCE_SETTINGS"].write_text(json.dumps(SOURCE))
        self.paths["AUTO_RULES"].write_text(json.dumps({
            "decimals": 2, "attempts": 5, "crop_mode": "manual", "crop": "0,0,500,100", "width": 300,
            "setup_completed": {"source": run.setup_source_id({**SOURCE, "selected": True}),
                                "time": datetime.now(timezone.utc).timestamp()},
        }))
        now = datetime.now(timezone.utc).timestamp()
        self.paths["HISTORY"].write_text(json.dumps({
            "consumption": {"source": ["esphome", "camera.meter", ""], "timestamp": now - 900,
                            "reading_litres": 10472200, "anchor_litres": 10472200, "step_litres": 10,
                            "total_litres": 2000},
            "standalone_reading": {"camera": "camera.meter", "reading": "10472.20", "decimals": 2,
                                   "integer_digits": 5, "image_time": "2026-01-01T00:00:00+00:00"},
        }))
        self.enterContext(patch.multiple(run, **self.paths))
        self.enterContext(patch.dict(os.environ, {"SUPERVISOR_TOKEN": "stub"}))
        self.enterContext(patch.object(run, "start_panel", return_value=(None, None, None)))
        self.enterContext(patch.object(run, "read_register", return_value=None))
        self.enterContext(patch.object(run, "publish_state"))

    def check(self, reading, picture):
        class StopLoop(Exception):
            pass

        with patch.object(run, "get_bytes", return_value=meter_image(picture)), \
                patch.object(run, "read_visible_digits", return_value=reading), \
                patch.object(run, "publish_consumption", side_effect=StopLoop):
            with self.assertRaises(StopLoop):
                run.main()
        return json.loads(self.paths["HISTORY"].read_text())

    def test_coarse_check_neither_shows_nor_books(self):
        before = json.loads(self.paths["HISTORY"].read_text())
        history = self.check("10472.3?", "1")
        self.assertEqual(run.STANDALONE_PENDING, history["check_status"])
        self.assertEqual(COARSE_HELD_NOTICE, history["check_detail"])
        self.assertEqual(before["consumption"], history["consumption"])
        self.assertEqual(before["standalone_reading"], history["standalone_reading"])
        self.assertNotIn("standalone_candidate", history)

    def test_coarse_check_does_not_confirm_the_waiting_first_image(self):
        first = self.check("10472.31", "1")
        self.assertEqual(run.STANDALONE_PENDING, first["check_status"])
        candidate = first["standalone_candidate"]
        held = self.check("10472.3?", "2")
        self.assertEqual(COARSE_HELD_NOTICE, held["check_detail"])
        self.assertEqual(candidate, held["standalone_candidate"])
        self.assertEqual(first["consumption"], held["consumption"])
        self.assertEqual("10472.20", held["standalone_reading"]["reading"])
        confirmed = self.check("10472.32", "3")
        self.assertEqual("ocr_only", confirmed["check_status"])
        self.assertEqual(STANDALONE_VERIFIED_NOTICE, confirmed["check_detail"])
        self.assertEqual("10472.32", confirmed["standalone_reading"]["reading"])
        self.assertNotIn("standalone_candidate", confirmed)

    def test_complete_checks_unchanged(self):
        self.check("10472.31", "1")
        confirmed = self.check("10472.32", "2")
        self.assertEqual(STANDALONE_VERIFIED_NOTICE, confirmed["check_detail"])
        self.assertEqual("10472.32", confirmed["standalone_reading"]["reading"])

    def test_notice_has_an_english_text(self):
        self.assertTrue(english_result(COARSE_HELD_NOTICE).startswith("The last roller was unclear"))
