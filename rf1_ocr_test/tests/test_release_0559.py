"""0.5.59: soft digits of a blurred camera picture are read as one line of cells.

The single-digit OCR misses most digits of a washed-out, blurred picture and sometimes reads a
9 as 4. The cells, cut to their middle and set side by side, are read as one line; unclear cells
are filled where every variant agrees and a cell contradicting such a line is not trusted. The
evenly divided cells of the glyph search are moved onto their digits first.
"""

import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw, ImageFilter, ImageFont

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import calibration  # noqa: E402
import checks  # noqa: E402
import run  # noqa: E402

ONE = {"1": .69, "7": .56}
BOXES = [(10 + 50 * index, 5, 55 + 50 * index, 75) for index in range(7)]


def soft_register(digits="1060903"):
    """Synthetic light digits on a dark roller band, blurred and low in contrast."""
    try:
        font = ImageFont.load_default(size=46)
    except (TypeError, OSError):
        return None
    image = Image.new("L", (370, 80), 95)
    draw = ImageDraw.Draw(image)
    for digit, (left, top, right, bottom) in zip(digits, BOXES):
        draw.text(((left + right) / 2, (top + bottom) / 2), digit, fill=215, font=font, anchor="mm")
    return image.filter(ImageFilter.GaussianBlur(2.2)).convert("RGB")


class CellRowTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("tesseract"), "tesseract missing")
    def test_a_soft_row_of_light_digits_is_read_as_one_line(self):
        register = soft_register()
        if register is None:
            self.skipTest("no scalable font")
        row = checks.read_cell_row(register, BOXES, True)
        self.assertIsNotNone(row)
        self.assertEqual(len(row), len(BOXES))
        for read, truth in zip(row, "1060903"):
            self.assertIn(read, ("?", truth))
        self.assertGreaterEqual(sum(read == truth for read, truth in zip(row, "1060903")), 5)

    def test_disagreeing_variants_leave_the_digit_unclear(self):
        answers = iter(["1060903", "1060403", "1060903", "", "", ""])

        class Done:
            def __init__(self, text):
                self.stdout = text.encode()

        with mock.patch.object(checks.subprocess, "run", side_effect=lambda *a, **k: Done(next(answers))):
            row = checks.read_cell_row(Image.new("RGB", (370, 80), 90), BOXES, True)
        self.assertEqual(row, "1060?03")


class VisibleDigitTests(unittest.TestCase):
    def read(self, cells, row, scores=ONE):
        values = iter(cells)
        register = Image.new("RGB", (370, 80), 90)
        with mock.patch.object(run, "read_digit", side_effect=lambda *a, **k: next(values)), \
                mock.patch.object(run, "read_cell_row", return_value=row), \
                mock.patch.object(run, "glare_slots", return_value=[]), \
                mock.patch.object(run.glyph_match, "washed_out", return_value=[]), \
                mock.patch.object(run, "glyph_scores", return_value=scores), \
                mock.patch.object(run.digit_library.LIBRARY, "digits", {}):
            return run.read_visible_digits(register, 260, BOXES[:5], BOXES[5:], True, "auto", profile=None,
                                           whole_digits=5, fraction_digits=2, prefer_boxes=True,
                                           recognize=lambda *a, **k: None, parallel=False, cell_row=True)

    def test_unclear_cells_are_filled_from_the_line(self):
        self.assertEqual(self.read("??6??" "?3", "1060903"), "10609.03")

    def test_a_cell_contradicting_the_line_is_not_trusted(self):
        self.assertEqual(self.read("??604" "03", "1060903"), "1060?.03")

    def test_unclear_columns_of_the_line_change_nothing(self):
        self.assertEqual(self.read("??6?4" "03", "10?0?03"), "10604.03")

    def test_a_one_or_seven_from_the_line_needs_the_digit_shapes(self):
        self.assertEqual(self.read("?06??" "03", "7060903", ONE), "?0609.03")
        self.assertEqual(self.read("?06??" "03", "1060903", {"1": .56, "7": .69}), "?0609.03")
        self.assertEqual(self.read("?06??" "03", "1060903", ONE), "10609.03")

    def test_a_single_one_is_not_overruled_by_a_seven_from_the_line(self):
        self.assertEqual(self.read("106??" "03", "7060903"), "10609.03")

    def test_a_supplied_reader_does_not_use_the_line_by_default(self):
        values = iter("??6??" "?3")
        with mock.patch.object(run, "read_digit", side_effect=lambda *a, **k: next(values)), \
                mock.patch.object(run, "read_cell_row") as line:
            run.read_visible_digits(Image.new("RGB", (370, 80), 90), 260, BOXES[:5], BOXES[5:], True, "auto",
                                    profile=None, whole_digits=5, fraction_digits=2, prefer_boxes=True,
                                    recognize=lambda *a, **k: None, parallel=False, glyphs=False)
        line.assert_not_called()

    def test_the_setup_reads_with_the_line(self):
        source = (APP / "run.py").read_text(encoding="utf-8")
        self.assertIn("recognize=cached_digit, cell_row=True,", source)


class RecenterTests(unittest.TestCase):
    def test_evenly_divided_glyph_cells_are_moved_onto_their_digits(self):
        source = (APP / "calibration.py").read_text(encoding="utf-8")
        self.assertIn("cells = recenter_on_glyphs(strip, cells, RECENTER_LIMIT)", source)
        self.assertLess(calibration.RECENTER_LIMIT, .5)


if __name__ == "__main__":
    unittest.main()
