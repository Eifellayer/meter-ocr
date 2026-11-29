"""0.5.55: a counter small in a large picture (a phone photo) is found, also in an uploaded test picture."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import calibration  # noqa: E402
import run  # noqa: E402
from calibration import counter_layout, glyph_register_layout  # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
RULES = {"integer_digits": 5, "fraction_digits": 3, "decimals": 2, "crop_mode": "auto", "crop": "0,0,800,600",
         "rotation": 0, "width": 300}


def meter_face(digits="16997432", pitch=60, height=80):
    """A synthetic counter: white digits on dark whole and red decimal rollers, "m3" beside it."""
    font = ImageFont.truetype(FONT, round(height * .62))
    image = Image.new("RGB", (pitch * 8 + 160, height + 120), (205, 208, 210))
    draw = ImageDraw.Draw(image)
    left, top = 40, 50
    draw.rectangle((left - 6, top - 6, left + 8 * pitch + 6, top + height + 6), fill=(20, 20, 22))
    for index, digit in enumerate(digits):
        x = left + index * pitch
        draw.rectangle((x + 3, top, x + pitch - 3, top + height), fill=(200, 40, 40) if index >= 5 else (28, 28, 30))
        draw.rectangle((x + 9, top + 6, x + pitch - 9, top + height - 6), fill=(12, 12, 14))
        draw.text((x + pitch / 2, top + height / 2), digit, font=font, fill=(240, 240, 240), anchor="mm")
    draw.text((left + 8 * pitch + 12, top + 8), "m3", font=font, fill=(20, 20, 20))
    return image


def phone_photo(y=900, scale=.45):
    """A tall photo of the whole meter: the counter is a small part of it."""
    face = meter_face()
    small = face.resize((round(face.width * scale), round(face.height * scale)), Image.Resampling.LANCZOS)
    photo = Image.new("RGB", (924, 2000), (190, 192, 195))
    photo.paste(small, (200, y))
    window = (200 + 40 * scale, y + 50 * scale, 200 + 520 * scale, y + 130 * scale)
    return photo, window


class SmallCounterTests(unittest.TestCase):
    def assert_on_counter(self, box, window):
        tolerance = (window[2] - window[0]) / 8
        for found, expected in zip(box, window):
            self.assertAlmostEqual(found, expected, delta=tolerance)

    def test_the_plain_search_misses_a_small_counter_in_a_phone_photo(self):
        photo, _ = phone_photo()
        for start in calibration.GLYPH_START_ANGLES:
            self.assertIsNone(glyph_register_layout(photo, 5, 3, start))

    def test_the_counter_of_a_phone_photo_is_found(self):
        for y in (300, 900, 1500):
            with self.subTest(y=y):
                photo, window = phone_photo(y)
                layout = counter_layout(photo, 5, 3)
                self.assertIsNotNone(layout)
                self.assertEqual(0, layout.rotation)
                self.assert_on_counter(layout.box, window)

    def test_the_self_setup_proposes_the_small_counter(self):
        photo, window = phone_photo()
        found = [layout for layout in calibration.layouts(photo, None, RULES, 0, None, skew=None)
                 if layout.method == "register_window"]
        self.assertTrue(found)
        self.assert_on_counter(found[0].box, window)

    def test_a_picture_without_a_counter_finds_nothing(self):
        self.assertIsNone(counter_layout(Image.new("RGB", (924, 2000), (190, 192, 195)), 5, 3))


class UploadedPictureTests(unittest.TestCase):
    def test_an_upload_of_another_size_does_not_use_the_camera_frame(self):
        camera = Image.new("RGB", (800, 600))
        with patch.object(run, "GOOD_IMAGE", Path("/nonexistent/letzter_treffer.jpg")):
            self.assertTrue(run.uploaded_foreign(camera))
        path = Path(self.id().replace(".", "_") + ".jpg")
        try:
            camera.save(path)
            with patch.object(run, "GOOD_IMAGE", path):
                self.assertFalse(run.uploaded_foreign(camera))
                self.assertTrue(run.uploaded_foreign(Image.new("RGB", (924, 2000))))
        finally:
            path.unlink(missing_ok=True)

    def test_the_counter_of_an_upload_is_cut_out_and_enlarged_for_reading(self):
        photo, _ = phone_photo()
        register, width, whole, fraction, source = run.select_register(
            photo, None, (0, 0, 800, 600), 300, 0, 5, 3, detect_raw=True, search_counter=True)
        self.assertEqual("raw_auto", source)
        self.assertEqual((5, 3), (len(whole), len(fraction)))
        self.assertGreaterEqual(register.height, run.UPLOAD_DIGIT_HEIGHT - 2)
        self.assertLessEqual(whole[-1][2], width)

    def test_without_the_upload_search_the_old_detection_is_used(self):
        photo, _ = phone_photo()
        with patch.object(run, "counter_layout") as search:
            run.select_register(photo, None, (0, 0, 800, 600), 300, 0, 5, 3, detect_raw=True)
        search.assert_not_called()


if __name__ == "__main__":
    unittest.main()
