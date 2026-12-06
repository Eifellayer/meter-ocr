"""0.7.14: roller readers decide on counters with pointer dials; the pointers are shown."""

import io
from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import i18n
import pointer_dials

ROOT = Path(__file__).resolve().parents[1]
RUN = (ROOT / "run.py").read_text(encoding="utf-8")
PANEL = (ROOT / "panel.py").read_text(encoding="utf-8")


def drop(draw, x, y, colour=(200, 30, 30)):
    draw.ellipse((x - 9, y - 9, x + 9, y + 9), fill=colour)
    draw.polygon(((x - 5, y - 6), (x + 5, y - 6), (x, y - 26)), fill=colour)


class Pointers(TestCase):
    def face(self):
        image = Image.new("RGB", (400, 300), (25, 12, 12))
        draw = ImageDraw.Draw(image)
        draw.ellipse((90, 30, 330, 270), fill=(215, 220, 215))
        for x, y in ((250, 90), (290, 150), (250, 215)):
            drop(draw, x, y)
        return image, draw

    def test_red_surroundings_of_a_bright_picture_are_not_pointers(self):
        image, draw = self.face()
        # A large reddish reflection in the dark beside the meter.
        draw.ellipse((5, 200, 60, 290), fill=(120, 40, 40))
        draw.polygon(((20, 205), (45, 205), (32, 150)), fill=(120, 40, 40))
        found = pointer_dials.find_pointers(image)
        self.assertEqual(len(found), 3)
        self.assertTrue(all(150 < shape["centre"][0] < 330 for shape in found), [shape["centre"] for shape in found])

    def test_picture_shows_what_was_found(self):
        image, _ = self.face()
        shapes = pointer_dials.find_pointers(image)
        content = pointer_dials.picture(image, shapes, pointer_dials.read_pointers(shapes, 0))
        with Image.open(io.BytesIO(content)) as drawn:
            self.assertEqual(drawn.format, "JPEG")
            self.assertEqual(max(drawn.size), 480)
            green = sum(1 for r, g, b in drawn.convert("RGB").getdata() if g > 170 and r < 140 and b < 170)
        self.assertGreater(green, 200, "the pointers found are drawn in")
        self.assertIsNone(pointer_dials.picture(image, []))

    def test_overview_shows_the_pointers_in_shadow_mode(self):
        self.assertIn('<figure class="pointer-figure" id="pointer-figure" hidden>', PANEL)
        self.assertIn('images["/zeiger.jpg"] = history_path.with_name("zeiger.jpg")', PANEL)
        self.assertIn("picture.src = 'zeiger.jpg?v=' + Date.now();", PANEL)
        self.assertTrue(any("Zeiger (Schattenmodus)" in key and key in PANEL for key in i18n.EN_UI))
        self.assertIn("atomic_write(POINTER_PICTURE, drawn, 0o600)", RUN)


class RollerReadersDecide(TestCase):
    def body(self):
        start = RUN.index("def roller_readers(layout):")
        return RUN[start:RUN.index("def read_layout(layout, profile):", start)]

    def test_only_for_rollers_with_pointer_dials_and_own_frames(self):
        body = self.body()
        self.assertIn('active_rules.get("meter_display") != "mixed"', body)
        self.assertIn("manual or not custom_boxes or fraction_digits", body)

    def test_line_reader_must_agree(self):
        body = self.body()
        self.assertIn("read_by_line < integer_digits - 1", body)
        self.assertIn("sign.isdigit() and sign != digit for sign, digit in zip(line, rollers)", body)

    def test_text_recognition_reads_along_in_shadow_mode(self):
        self.assertIn('debug_log.record(kind="reader_choice", reading=by_rollers, text_recognition=shadow,', RUN)
        self.assertLess(RUN.index("by_rollers = roller_readers(layout)"), RUN.index("return by_rollers"))

    def test_row_one_digit_beside_the_counter_is_moved(self):
        self.assertIn("jump = next((known_window.offset(seen, wanted) for seen in texts", RUN)
