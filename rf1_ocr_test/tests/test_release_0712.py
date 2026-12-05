"""0.7.12: the digit row is laid onto the digits, read several ways and taken together."""

from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import known_window

WANTED = ("00501", "00502")
SOURCE = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")


def counter(start=120, pitch=44, top=150, height=36, size=(400, 300), blur=1.5):
    """Five dark digits (as upright strokes) at an even distance on a face that gets darker to one side."""
    image = Image.new("L", size, 200)
    draw = ImageDraw.Draw(image)
    for x in range(size[0]):
        draw.line((x, 0, x, size[1]), fill=200 - x // 8)
    for place in range(5):
        left = start + place * pitch + pitch * .28
        draw.rectangle((left, top, left + pitch * .12, top + height), fill=40)
        draw.rectangle((left + pitch * .3, top, left + pitch * .42, top + height), fill=40)
        draw.rectangle((left, top, left + pitch * .42, top + 4), fill=40)
        draw.rectangle((left, top + height - 4, left + pitch * .42, top + height), fill=40)
    draw.text((start + 5 * pitch + 12, top + 8), "m3", fill=60)
    return image.filter(ImageFilter.GaussianBlur(blur)).convert("RGB")


class FitRow(TestCase):
    def check(self, row, **shape):
        shape = {"start": 120, "pitch": 44, "top": 150, "height": 36, **shape}
        picture = counter(**shape)
        rect = known_window.fit_row(picture, row, 5)
        self.assertIsNotNone(rect)
        left, top, right, bottom = (rect[0] * 400 / 1000, rect[1] * 300 / 1000, rect[2] * 400 / 1000, rect[3] * 300 / 1000)
        self.assertAlmostEqual(left, shape["start"], delta=shape["pitch"] * .22, msg=str(rect))
        self.assertAlmostEqual((right - left) / 5, shape["pitch"], delta=shape["pitch"] * .12, msg=str(rect))
        self.assertLessEqual(top, shape["top"] + 4)
        self.assertGreaterEqual(bottom, shape["top"] + shape["height"] - 4)
        self.assertLess(bottom - top, shape["height"] * 2.4, "the row fits the height of the digits closely")

    def test_row_too_wide_too_tall_and_beside_the_digits(self):
        self.check((200, 330, 900, 800))

    def test_row_shifted_to_the_other_side(self):
        self.check((330, 380, 960, 760))

    def test_other_size_of_digits(self):
        self.check((250, 300, 950, 800), start=130, pitch=36, top=140, height=30)

    def test_nothing_is_fitted_where_nothing_is(self):
        self.assertIsNone(known_window.fit_row(Image.new("RGB", (400, 300), (180, 180, 180)), (200, 330, 900, 800), 5))
        self.assertIsNone(known_window.fit_row(Image.new("RGB", (40, 30)), (0, 0, 300, 100), 5))

    def test_grown_keeps_the_middle(self):
        self.assertEqual(known_window.grown((200, 400, 800, 600), 1.1, 1.5), (170, 350, 830, 650))
        self.assertEqual(known_window.grown((0, 0, 1000, 1000), 1.2, 1.2), (0, 0, 1000, 1000))


class Vote(TestCase):
    def test_readings_complete_each_other(self):
        self.assertEqual(known_window.vote(["?050?", "?050?", "?0501", "?0?0?"], WANTED), (True, "?0501"))
        self.assertEqual(known_window.vote(["0?501", "?0501"], WANTED), (True, "00501"))

    def test_a_digit_misread_now_and_then_does_not_spoil_it(self):
        shown, text = known_window.vote(["0??01", "00?01", "?6?0?", "0650?"], WANTED)
        self.assertTrue(shown)
        self.assertEqual(text.count("?"), 1)

    def test_row_upside_down_or_empty_is_not_the_reading(self):
        self.assertFalse(known_window.vote(["?0?0?", "?0?00", "10???", "10?0?"], WANTED)[0])
        self.assertFalse(known_window.vote(["?????", "??7??"], WANTED)[0])
        self.assertFalse(known_window.vote(["??50?", "??50?", "??50?", "??50?"], WANTED)[0], "two places are not enough")
        self.assertFalse(known_window.vote([], WANTED)[0])

    def test_other_reading_is_not_taken(self):
        self.assertFalse(known_window.vote(["73914", "73914", "7391?", "73914"], WANTED)[0])

    def test_next_number_counts_as_well(self):
        self.assertEqual(known_window.vote(["0050?", "?0502"], WANTED), (True, "00502"))


class Wiring(TestCase):
    def test_setup_fits_first_and_confirms_the_same_way(self):
        self.assertIn("found = fitted(layout)", SOURCE)
        self.assertIn("again = fitted(earlier)", SOURCE)
        self.assertIn("rect = known_window.fit_row(register_for(layout)[0], start, whole)", SOURCE)

    def test_row_is_only_turned_over_on_clear_evidence(self):
        self.assertIn("known_window.trace(twin_text, wanted) >= known_window.trace(upright_text, wanted) + 3", SOURCE)
