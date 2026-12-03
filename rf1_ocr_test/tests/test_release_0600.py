"""0.6.0: digitale Anzeigen – „?“ statt falscher Ziffer, robustere Zeilensuche, Einrichtung ohne Rahmen."""

import sys
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import lcd  # noqa: E402
import run  # noqa: E402
from tests.test_release_0563 import draw_digit  # noqa: E402


def digit_mask(character, width=28, height=64, stroke=6, margin=12):
    mask = Image.new("L", (width + 2 * margin, height + 2 * margin), 0)
    draw_digit(ImageDraw.Draw(mask), margin, margin, width, height, stroke, character, 255, 0)
    return mask, (margin, margin, margin + width, margin + height)


class DoubtfulSegmentTests(unittest.TestCase):
    def test_a_clear_digit_is_read(self):
        for character in "0123456789":
            mask, box = digit_mask(character)
            self.assertEqual(character, lcd.cell_digit(lcd.Sums(mask), box), character)

    def test_a_half_hidden_segment_leaves_the_cell_open(self):
        # Eine 9, deren linkes oberes Segment zur Hälfte überstrahlt ist: weder sicher 9 noch 3.
        mask, box = digit_mask("9")
        left, top, right, bottom = box
        ImageDraw.Draw(mask).rectangle((left, top + 6, left + 6, top + 6 + 17), fill=0)
        digit, certainty = lcd.cell_reading(lcd.Sums(mask), box)
        self.assertLess(certainty, .8)
        self.assertIsNone(lcd.cell_digit(lcd.Sums(mask), box))

    def test_a_line_through_the_whole_strip_is_no_one(self):
        mask = Image.new("L", (60, 80), 0)
        ImageDraw.Draw(mask).rectangle((38, 0, 42, 79), fill=255)
        self.assertEqual((None, 0.0), lcd.cell_reading(lcd.Sums(mask), (16, 8, 44, 72)))
        one, box = digit_mask("1")
        self.assertEqual("1", lcd.cell_digit(lcd.Sums(one), box))


class RowSearchTests(unittest.TestCase):
    def test_long_lines_are_removed_but_digits_stay(self):
        mask, box = digit_mask("8")
        wide = Image.new("L", (300, mask.height), 0)
        wide.paste(mask, (100, 0))
        ImageDraw.Draw(wide).line((0, 3, 299, 3), fill=255)
        cleaned = lcd.without_lines(wide)
        self.assertEqual(0, cleaned.getpixel((50, 3)))
        self.assertEqual(255, cleaned.getpixel((100 + box[0] + 12, box[1] + 2)))

    def test_digits_joined_into_one_blob_are_split(self):
        joined = [(100 + 90 * index, 50, 100 + 90 * index + 85, 100, 500) for index in range(2)]
        single = [(300, 50, 328, 100, 200)]
        found = lcd.rows(joined + single, 400, 5)
        self.assertTrue(found)
        self.assertGreaterEqual(len(found[0]), 5)

    def test_digits_in_a_tall_strip_get_their_own_top_and_bottom(self):
        strip = Image.new("L", (400, 80), 0)
        draw = ImageDraw.Draw(strip)
        for index, character in enumerate("55502"):
            draw_digit(draw, 150 + index * 30, 22, 20, 40, 4, character, 255, 0)
        self.assertTrue(any(abs(top - 22) <= 3 and abs(bottom - 62) <= 3
                            for top, bottom in lcd.vertical_options(strip)))
        score, boxes, digits = lcd.fit_cells(strip, 5)
        self.assertEqual("55502", digits)


class DigitalSetupTests(unittest.TestCase):
    def test_a_digital_display_needs_no_frame(self):
        source = {"selected": True, "type": "camera", "entity": "camera.zaehler"}
        self.assertTrue(run.automatic_inputs_ready({"meter_display": "digital"}, source, {}))
        self.assertFalse(run.automatic_inputs_ready({"meter_display": "digital"}, {"selected": False}, {}))


if __name__ == "__main__":
    unittest.main()
