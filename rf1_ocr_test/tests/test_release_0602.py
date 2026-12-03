"""0.6.2: Zeilen-Leser (PP-OCR) und Begradigen der Ziffernreihe im Schattenmodus."""

import sys
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import experiments  # noqa: E402
import paddle_shadow  # noqa: E402
import shadow_log  # noqa: E402
import straighten  # noqa: E402


class PaddleShadowTests(unittest.TestCase):
    def output(self, text):
        import numpy
        steps = numpy.full((2 * len(text) + 1, 60), 0.001)
        steps[:, 0] = 0.9
        for index, character in enumerate(text):
            steps[2 * index + 1, 0] = 0.001
            steps[2 * index + 1, paddle_shadow.CLASSES[character]] = 0.95
        return steps

    def test_the_row_is_read_as_one_line(self):
        register = Image.new("RGB", (240, 60), "white")
        boxes = [(40 * index, 0, 40 * index + 40, 60) for index in range(6)]
        shapes = []

        def run(batch):
            shapes.append(batch.shape)
            return self.output("106382")

        result = paddle_shadow.read(register, boxes, run=run)
        self.assertEqual("106382", result["reading"])
        self.assertGreater(result["confidence"], .9)
        self.assertEqual((1, 3, 48), shapes[0][:3])
        self.assertNotIn("digits_missing", result)

    def test_a_read_with_too_few_digits_is_marked(self):
        register = Image.new("RGB", (160, 60), "white")
        boxes = [(40 * index, 0, 40 * index + 40, 60) for index in range(4)]
        result = paddle_shadow.read(register, boxes, run=lambda batch: self.output("10"))
        self.assertEqual("10", result["reading"])
        self.assertTrue(result["digits_missing"])

    def test_dividers_are_left_out(self):
        register = Image.new("RGB", (120, 40), "white")
        ImageDraw.Draw(register).line((40, 0, 40, 39), fill="black", width=3)
        line = paddle_shadow.counter_line(register, [(0, 0, 40, 40), (40, 0, 80, 40), (80, 0, 120, 40)])
        self.assertEqual((84, 40), line.size)
        self.assertGreater(line.convert("L").getextrema()[0], 200)

    def test_without_the_model_the_reader_says_so(self):
        paddle_shadow._state.update(session=None, failed=None)
        original = paddle_shadow.MODEL
        paddle_shadow.MODEL = Path("/nicht/vorhanden.onnx")
        try:
            result = paddle_shadow.read(Image.new("RGB", (80, 60)), [(0, 0, 40, 60), (40, 0, 80, 60)])
        finally:
            paddle_shadow.MODEL = original
            paddle_shadow._state.update(session=None, failed=None)
        self.assertIn(result.get("unavailable"), ("no_model", "no_runtime"))


class StraightenTests(unittest.TestCase):
    def slanted(self):
        """Fünf Balken, deren Ober- und Unterkante nach rechts ansteigen und die rechts kleiner werden."""
        register = Image.new("RGB", (300, 120), "white")
        draw = ImageDraw.Draw(register)
        glyphs, boxes = [], []
        for index in range(5):
            x = 30 + index * 60
            top, bottom = 40 - 4 * index, 100 - 7 * index
            draw.rectangle((x - 10, top, x + 10, bottom), fill="black")
            glyphs.append((x, top, bottom))
            boxes.append((x - 25, 0, x + 25, 120))
        return register, boxes, glyphs

    def test_a_slanted_row_becomes_level(self):
        register, boxes, glyphs = self.slanted()
        picture, moved, measured = straighten.straightened(register, boxes, glyphs)
        self.assertIsNotNone(picture)
        self.assertLess(measured["top_shift"], -10)
        self.assertEqual(len(boxes), len(moved))
        grey = picture.convert("L")
        tops, bottoms = [], []
        for left, _, right, _ in moved:
            column = [grey.getpixel(((left + right) // 2, y)) for y in range(grey.height)]
            dark = [y for y, value in enumerate(column) if value < 128]
            self.assertTrue(dark)
            tops.append(dark[0])
            bottoms.append(dark[-1])
        self.assertLessEqual(max(tops) - min(tops), 3)
        self.assertLessEqual(max(bottoms) - min(bottoms), 3)

    def test_a_level_row_is_left_alone(self):
        glyphs = [(30 + 60 * index, 40, 100) for index in range(5)]
        picture, moved, measured = straighten.straightened(Image.new("RGB", (300, 120)), [], glyphs)
        self.assertIsNone(picture)
        self.assertEqual(0, measured["top_shift"])

    def test_too_few_digits_measure_nothing(self):
        self.assertEqual((None, None, None), straighten.straightened(Image.new("RGB", (100, 50)), [], [(10, 5, 40)]))

    def test_the_shadow_record_names_what_was_read(self):
        register, boxes, glyphs = self.slanted()
        original = experiments.glyph_heights
        experiments.glyph_heights = lambda picture, frames: glyphs
        try:
            record = experiments.shadow_straighten(
                register, boxes, lambda picture, box: "7",
                (("wheel_reader", lambda picture, frames: {"reading": "12345"}),
                 ("paddle_reader", lambda picture, frames: {"unavailable": "no_model"})))
        finally:
            experiments.glyph_heights = original
        self.assertEqual("77777", record["reading"])
        self.assertEqual("12345", record["wheel_reader"])
        self.assertNotIn("paddle_reader", record)


class RegistrationTests(unittest.TestCase):
    def test_both_are_experiments_that_are_off_until_chosen(self):
        for name in ("paddle_reader", "straighten"):
            self.assertIn(name, experiments.EXPERIMENTS)
            self.assertIn(name, shadow_log.FUNCTIONS)
            self.assertFalse(experiments.shadow_active({"experiments_enabled": True, "experiments": {}}, name))
        dockerfile = (APP / "Dockerfile").read_text(encoding="utf-8")
        for text in ("paddle_shadow.py", "straighten.py", "9ef676d6ed3c88256a2d92c640c44f25b0c40947e111b14b8be8f594091563e6"):
            self.assertIn(text, dockerfile)
        self.assertIn("PP-OCRv6_tiny_rec", (APP.parent / "SOURCES.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
