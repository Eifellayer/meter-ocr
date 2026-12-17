"""0.7.32: Fensterleiste auch mit anhängendem Dunklem, nur mit Fenstern heller als die Stege."""

import math
from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import register_scan
from test_release_0731 import water_meter


class Clutter(TestCase):
    def test_counter_touching_a_dark_cable_is_found(self):
        picture, centre, length = water_meter()
        draw = ImageDraw.Draw(picture)
        # Ein dunkles Kabel berührt den Rahmen schräg von unten links.
        draw.line((centre[0] - 70, centre[1] + 20, centre[0] - 260, centre[1] + 260), fill=(20, 20, 20), width=9)
        found = register_scan.ladders(picture, 5)
        self.assertTrue(found)
        self.assertLess(math.dist(found[0][2], centre), 12)
        self.assertLess(abs(found[0][3] - length) / length, .15)

    def test_windows_light_needs_brighter_windows(self):
        picture = Image.new("L", (300, 100), 200)
        draw = ImageDraw.Draw(picture)
        for index in range(6):
            draw.rectangle((50 + index * 40, 20, 54 + index * 40, 80), fill=30)
        bars = [2 + index * 40 - 100 for index in range(6)]
        self.assertTrue(register_scan.windows_light(picture, 0, (150, 50), 60, bars))
        self.assertFalse(register_scan.windows_light(Image.new("L", (300, 100), 40), 0, (150, 50), 60, bars))
