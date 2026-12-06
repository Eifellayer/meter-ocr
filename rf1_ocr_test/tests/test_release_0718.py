"""0.7.18: a whole-digit width one rounding step wider than the turned frame is the full width."""

from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run  # noqa: E402

BOXES = [[179, 419, 309, 576], [309, 419, 439, 576], [439, 419, 569, 576], [569, 419, 699, 576], [699, 419, 829, 576]]


class WidthAtTheEdgeOfTheFrame(TestCase):
    def setUp(self):
        self.frame = Image.new("RGB", (800, 600), (200, 200, 200))
        self.crop = (225, 163, 439, 441)

    def width(self, rotation):
        return run.turn_crop(run.crop_register(self.frame, self.crop), rotation).width

    def test_frame_turned_a_little_more_still_reads(self):
        full = self.width(65)
        narrower = next(turn for turn in (65.5, 66, 66.5, 67) if self.width(turn) < full)
        register, width, whole, fraction, source = run.select_register(
            self.frame, None, self.crop, full, narrower, 5, 0, digit_boxes=BOXES)
        self.assertEqual(width, register.width)
        self.assertEqual((len(whole), len(fraction), source), (5, 0, "manual"))

    def test_width_far_outside_the_frame_is_still_an_error(self):
        full = self.width(65)
        for wrong in (0, full + 40):
            with self.assertRaises(ValueError):
                run.select_register(self.frame, None, self.crop, wrong, 65, 5, 0, digit_boxes=BOXES)

    def test_changelog(self):
        self.assertTrue("## 0.7.18" in (Path(__file__).resolve().parents[1] / "CHANGELOG.md").read_text(encoding="utf-8"))
