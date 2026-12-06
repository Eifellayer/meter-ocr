"""0.7.15: the pointers are picked by equal size and closeness, not by the light they stand in."""

from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pointer_dials


def drop(draw, x, y, colour=(200, 30, 30), size=1.0):
    radius = 9 * size
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=colour)
    draw.polygon(((x - 5 * size, y - 6 * size), (x + 5 * size, y - 6 * size), (x, y - 26 * size)), fill=colour)


class PointerChoice(TestCase):
    def face(self):
        image = Image.new("RGB", (400, 300), (25, 12, 12))
        draw = ImageDraw.Draw(image)
        draw.ellipse((90, 30, 330, 270), fill=(215, 220, 215))
        # The lower part of the face lies in the shadow.
        draw.pieslice((90, 30, 330, 270), 60, 140, fill=(70, 72, 70))
        for x, y in ((250, 90), (290, 150), (265, 205)):
            drop(draw, x, y)
        return image, draw

    def centres(self, image):
        return sorted((round(shape["centre"][0]), round(shape["centre"][1])) for shape in pointer_dials.find_pointers(image))

    def test_pointer_in_the_dark_part_of_the_face_is_found(self):
        image, draw = self.face()
        drop(draw, 215, 245, colour=(75, 20, 22))
        found = self.centres(image)
        self.assertEqual(len(found), 4, found)
        self.assertTrue(any(abs(x - 215) < 8 and abs(y - 240) < 12 for x, y in found), found)

    def test_red_area_of_the_same_size_far_away_is_not_a_pointer(self):
        image, draw = self.face()
        draw.rectangle((0, 0, 70, 60), fill=(200, 205, 200))
        drop(draw, 30, 40)
        found = self.centres(image)
        self.assertEqual(len(found), 3, found)
        self.assertTrue(all(x > 200 for x, _ in found), found)

    def test_long_red_reflection_is_not_a_pointer(self):
        image, draw = self.face()
        draw.rectangle((305, 120, 312, 190), fill=(190, 40, 40))
        draw.polygon(((305, 120), (312, 120), (308, 100)), fill=(190, 40, 40))
        self.assertEqual(len(self.centres(image)), 3)

    def test_much_larger_red_areas_are_not_pointers(self):
        image, draw = self.face()
        drop(draw, 150, 160, size=2.6)
        found = self.centres(image)
        self.assertEqual(len(found), 3, found)
        self.assertTrue(all(x > 200 for x, _ in found), found)

    def test_picture_names_the_position_with_one_decimal(self):
        source = (Path(__file__).resolve().parents[1] / "pointer_dials.py").read_text(encoding="utf-8")
        # 0.7.17 puts the decimal place of the dial in front of the position.
        self.assertIn('{math.floor(known[1] * 10) / 10:.1f}".replace(".", ",")', source)
