"""0.5.60: a picture of only the digit field with the check frames for a dashboard camera."""

import sys
import unittest
from pathlib import Path

from PIL import Image

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import run  # noqa: E402


class DigitFieldTests(unittest.TestCase):
    def test_the_picture_is_cut_to_the_frames_with_a_small_margin(self):
        picture = Image.new("RGB", (600, 400), (10, 10, 10))
        field = run.digit_field(picture, [(100, 150, 150, 250), (150, 150, 200, 250)])
        self.assertEqual(field.size, (140, 140))

    def test_the_cut_stays_inside_the_picture(self):
        field = run.digit_field(Image.new("RGB", (120, 90)), [(0, 0, 120, 90)])
        self.assertEqual(field.size, (120, 90))

    def test_no_frames_no_picture(self):
        self.assertIsNone(run.digit_field(Image.new("RGB", (120, 90)), []))

    def test_it_is_written_to_the_media_folder_for_home_assistant(self):
        self.assertEqual(run.DIGIT_FIELD_IMAGE.name, "zaehlerfeld.jpg")
        self.assertEqual(run.DIGIT_FIELD_IMAGE.parent, run.DESTINATION.parent)
        self.assertIn("atomic_write(DIGIT_FIELD_IMAGE, buffer.getvalue(), 0o644)",
                      (APP / "run.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
