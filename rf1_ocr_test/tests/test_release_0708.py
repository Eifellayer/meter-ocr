"""0.7.8: a digital display is recognised by the setup although rollers were chosen."""

import io
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import calibration
import run


SOURCE = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")


class DigitalSwitch(TestCase):
    def test_setup_looks_for_a_digital_display_first(self):
        self.assertIn("elif digital_probe():", SOURCE)
        self.assertIn('fits = digits[:whole] in wanted if wanted else earlier == digits', SOURCE,
                      "the entered reading, or two pictures alike")
        self.assertIn('if "?" in digits or len(digits) != whole + fraction:', SOURCE, "every digit must be read")
        self.assertIn('save_auto_rules({**get_auto_rules(), "meter_display": "digital"}, request_check=False)', SOURCE)
        self.assertEqual(run.DIGITAL_PROBE_IMAGES, 2)

    def test_only_setups_started_by_the_user_look(self):
        start = SOURCE.index("def digital_probe():")
        body = SOURCE[start:SOURCE.index("def known_window_step():", start)]
        self.assertIn("attempt.automatic or attempt.background or attempt.intensive or attempt.region", body)
        self.assertIn('active_rules.get("meter_display") == "digital"', body)

    def test_setup_remembers_the_digits_of_the_previous_picture(self):
        self.assertEqual(calibration.Calibration.__dataclass_fields__["digital_seen"].default, "")

    def test_digital_row_is_searched_in_the_full_picture(self):
        full = Image.new("RGB", (1600, 1200), (90, 90, 90))
        with io.BytesIO() as buffer:
            full.save(buffer, "JPEG", quality=90)
            reduced = run.working_picture(buffer.getvalue())
        with Image.open(io.BytesIO(reduced)) as frame:
            frame.load()
        sizes = []
        with patch.object(run.lcd, "find_row", side_effect=lambda picture, *rest: sizes.append(picture.size)):
            run._digital_rows.clear()
            self.assertIsNone(run.digital_register(frame, 5, 0))
            self.assertIsNone(run.digital_register(Image.new("RGB", (800, 600)), 5, 0))
        self.assertEqual(sizes, [(1600, 1200), (800, 600)])
