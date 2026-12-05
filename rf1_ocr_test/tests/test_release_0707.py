"""0.7.7: a digit row lying at any angle is searched in every direction."""

from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import register_scan
from layout import turn_crop


class Directions(TestCase):
    def test_neighbouring_directions_belong_together(self):
        hits = [(56, "a"), (60, "b"), (64, "c"), (244, "d"), (248, "e"), (120, "f")]
        found = register_scan.groups(hits)
        self.assertEqual([[hit[0] for hit in group] for group in found], [[56, 60, 64], [244, 248], [120]])

    def test_directions_join_across_the_full_turn(self):
        found = register_scan.groups([(0, "a"), (4, "b"), (352, "c"), (356, "d"), (180, "e")])
        self.assertEqual([hit[0] for hit in found[0]], [352, 356, 0, 4])

    def test_without_dials_the_middle_of_the_picture_is_searched(self):
        self.assertEqual(register_scan.face_box(Image.new("RGB", (800, 600), (120, 120, 120))), (100, 0, 700, 600))
        self.assertEqual(register_scan.face_box(Image.new("RGB", (600, 800), (120, 120, 120))), (0, 100, 600, 700))

    def test_box_around_a_window_holds_it_in_its_middle(self):
        frame = Image.new("RGB", (400, 300), (40, 40, 40))
        ImageDraw.Draw(frame).rectangle((180, 120, 260, 150), fill=(250, 250, 250))
        outer = (100, 50, 340, 250)
        for rotation in (0, 30, 64, 244):
            turned = turn_crop(frame.crop(outer), rotation).convert("L").point(lambda value: 255 if value > 200 else 0)
            window = turned.getbbox()
            box, size = register_scan.around(frame, outer, rotation, window)
            again = turn_crop(frame.crop(box), rotation).convert("L").point(lambda value: 255 if value > 200 else 0)
            self.assertEqual(again.size, size)
            left, top, right, bottom = again.getbbox()
            self.assertLess(abs((left + right) / 2 - size[0] / 2), 4, rotation)
            self.assertLess(abs((top + bottom) / 2 - size[1] / 2), 4, rotation)
            self.assertLess(abs((right - left) - (window[2] - window[0])), 5, rotation)

    def test_empty_picture_has_no_places(self):
        self.assertEqual(register_scan.places(Image.new("RGB", (320, 240), (128, 128, 128)), 5), [])

    def test_search_can_be_stopped(self):
        self.assertEqual(register_scan.places(Image.new("RGB", (320, 240)), 5, stopped=lambda: True), [])

    def test_setup_tries_the_places_first(self):
        source = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")
        self.assertIn("register_scan.places(frame, whole, stopped)", source)
        self.assertIn("for layout in [*attempt.window_scan, *(layout for layout, _score in ranked[:3])]:", source)
        self.assertIn("register_scan.py", (Path(__file__).resolve().parents[1] / "Dockerfile").read_text(encoding="utf-8"))
