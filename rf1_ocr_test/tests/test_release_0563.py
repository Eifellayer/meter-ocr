"""0.5.63: digital displays (LCD / seven segments) are found and read without text recognition."""

import random
import sys
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import lcd  # noqa: E402
import run  # noqa: E402

SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg",
            "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def draw_digit(draw, x, y, width, height, stroke, character, colour, slant):
    def point(px, py):
        return x + px + slant * (height - py), y + py

    middle = height / 2
    shapes = {
        "a": [(stroke, 0), (width - stroke, 0), (width - stroke, stroke), (stroke, stroke)],
        "d": [(stroke, height - stroke), (width - stroke, height - stroke), (width - stroke, height), (stroke, height)],
        "g": [(stroke, middle - stroke / 2), (width - stroke, middle - stroke / 2),
              (width - stroke, middle + stroke / 2), (stroke, middle + stroke / 2)],
        "f": [(0, stroke), (stroke, stroke), (stroke, middle - stroke / 2), (0, middle - stroke / 2)],
        "b": [(width - stroke, stroke), (width, stroke), (width, middle - stroke / 2), (width - stroke, middle - stroke / 2)],
        "e": [(0, middle + stroke / 2), (stroke, middle + stroke / 2), (stroke, height - stroke), (0, height - stroke)],
        "c": [(width - stroke, middle + stroke / 2), (width, middle + stroke / 2), (width, height - stroke),
              (width - stroke, height - stroke)],
    }
    for name in SEGMENTS[character]:
        draw.polygon([point(*corner) for corner in shapes[name]], fill=colour)


def meter_picture(value, slant=.1, contrast=45, seed=0):
    """A synthetic electricity meter: label print, an LCD with slanted segment digits, noise."""
    random.seed(seed)
    picture = Image.new("RGB", (900, 560), (205, 208, 200))
    draw = ImageDraw.Draw(picture)
    for line in range(3):
        draw.rectangle((40 + line * 220, 30, 220 + line * 220, 60), fill=(45, 45, 45))
    background = (175, 185, 160)
    draw.rectangle((80, 100, 620, 330), fill=background)
    ink = tuple(channel - contrast for channel in background)
    for index, character in enumerate(value):
        draw_digit(draw, 110 + index * 64, 140, 48, 110, 9, character, ink, slant)
    draw.rectangle((60, 460, 400, 500), outline=(40, 40, 40), width=4)
    picture = picture.filter(ImageFilter.GaussianBlur(1.3))
    pixels = picture.load()
    for _ in range(40000):
        x, y = random.randrange(900), random.randrange(560)
        change = random.randint(-6, 6)
        pixels[x, y] = tuple(max(0, min(255, channel + change)) for channel in pixels[x, y])
    return picture


class LcdTests(unittest.TestCase):
    def read(self, picture, whole=7, fraction=1):
        run._digital_rows.clear()
        register = run.select_register(picture, None, (0, 0, 10, 10), 5, 0, whole, fraction, digital=True)
        self.assertEqual("lcd", register[4])
        return lcd.read_strip(register[0], [*register[2], *register[3]], whole)

    def test_a_slanted_low_contrast_display_is_read(self):
        self.assertEqual("0038750.9", self.read(meter_picture("00387509", slant=.12, contrast=40)))

    def test_upright_digits_and_ones(self):
        self.assertEqual("1234567.8", self.read(meter_picture("12345678", slant=0, contrast=60)))
        self.assertEqual("1010101.0", self.read(meter_picture("10101010", slant=.08, contrast=50, seed=2)))

    def test_the_found_row_is_reused_for_the_next_picture(self):
        first = meter_picture("00387509")
        self.read(first)
        run._digital_rows.clear()
        register = run.digital_register(first, 7, 1)
        self.assertIsNotNone(register)
        self.assertEqual(1, len(run._digital_rows))
        again = run.digital_register(meter_picture("00387510", seed=4), 7, 1)
        self.assertEqual("0038751.0", lcd.read_strip(again[0], [*again[2], *again[3]], 7))

    def test_a_picture_without_display_gives_no_row(self):
        self.assertIsNone(run.digital_register(Image.new("RGB", (640, 480), (128, 128, 128)), 7, 1))

    def test_a_single_stroke_on_the_left_is_no_one(self):
        # The edge of a display reads like a left stroke; a seven-segment "1" is lit on the right.
        self.assertNotIn("ef", lcd.PATTERNS)
        self.assertEqual("1", lcd.PATTERNS["bc"])

    def test_digital_displays_use_the_segment_reader_in_checks(self):
        source = (APP / "run.py").read_text(encoding="utf-8")
        self.assertIn('digital_display = active_rules.get("meter_display") == "digital"', source)
        self.assertIn('if digital_display and read_state["source"] == "lcd":', source)


if __name__ == "__main__":
    unittest.main()
