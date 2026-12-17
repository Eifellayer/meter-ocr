"""0.7.31: Rollenzählwerke mit dunklen Ziffern in hellen Fenstern werden in der Einrichtung gefunden.

Viele Wasserzähler zeigen schwarze Ziffern in weißen Rollenfenstern, getrennt durch dunkle Stege
und umgeben von einem dunklen Rahmen. Die Suche nach hellen Ziffern griff dort auf Aufdruck neben
dem Zählwerk. Die Bilder hier sind künstlich nachgebaut.
"""

import math
from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import register_scan
from layout import turn_crop

# Sieben-Segment-Striche je Ziffer: oben, oben links, oben rechts, Mitte, unten links, unten rechts, unten.
SEGMENTS = {
    "0": "abcefg", "1": "cf", "2": "acdeg", "3": "acdfg", "4": "bcdf",
    "5": "abdfg", "6": "abdefg", "7": "acf", "8": "abcdefg", "9": "abcdfg",
}


def digit(draw, left, top, width, height, sign, colour=(25, 25, 25)):
    stroke = max(2, width // 6)
    x0, x1 = left + stroke, left + width - stroke
    y0, ym, y1 = top + stroke, top + height // 2, top + height - stroke
    lines = {"a": (x0, y0, x1, y0), "b": (x0, y0, x0, ym), "c": (x1, y0, x1, ym), "d": (x0, ym, x1, ym),
             "e": (x0, ym, x0, y1), "f": (x1, ym, x1, y1), "g": (x0, y1, x1, y1)}
    for segment in SEGMENTS[sign]:
        draw.line(lines[segment], fill=colour, width=stroke)


def water_meter(reading="00321", size=(640, 820)):
    """Künstlicher Wasserzähler: kleines Zählwerk oben, fetter Aufdruck daneben, vier rote Zeiger."""
    picture = Image.new("RGB", size, (15, 15, 20))
    draw = ImageDraw.Draw(picture)
    cx, cy, radius = size[0] // 2, size[1] // 2, 280
    draw.ellipse((cx - radius - 30, cy - radius - 30, cx + radius + 30, cy + radius + 30), fill=(60, 60, 60))
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(205, 210, 200))
    # Zählwerk: Rahmen, Stege, helle Fenster mit dunklen Ziffern.
    cell, tall = 30, 52
    left, top = cx - 75, cy - 160
    right = left + cell * len(reading)
    draw.rectangle((left - 4, top - 4, right + 4, top + tall + 4), fill=(30, 30, 30))
    for index, sign in enumerate(reading):
        x = left + index * cell
        draw.rectangle((x + 3, top, x + cell - 3, top + tall), fill=(235, 235, 230))
        digit(draw, x + 6, top + 8, cell - 12, tall - 16, sign)
    # Fetter Aufdruck links daneben, etwa so hoch wie die Ziffern.
    for index in range(4):
        x = left - 150 + index * 30
        draw.rectangle((x, top + 10, x + 22, top + 44), fill=(35, 35, 40))
        draw.rectangle((x + 7, top + 18, x + 15, top + 36), fill=(205, 210, 200))
    # Kennzeichnung unter dem Zählwerk, dünne Schrift.
    for index, sign in enumerate("4711088"):
        digit(draw, left - 10 + index * 26, top + 75, 18, 30, sign, colour=(120, 120, 120))
    # Vier rote Zeiger auf einem Bogen unterhalb der Mitte.
    for x, y in ((cx - 170, cy + 40), (cx - 80, cy + 150), (cx + 60, cy + 150), (cx + 160, cy + 40)):
        draw.ellipse((x - 34, y - 34, x + 34, y + 34), outline=(70, 70, 70), width=2)
        draw.polygon([(x - 6, y), (x + 6, y), (x, y - 28)], fill=(200, 30, 30))
    return picture, ((left + right) / 2, top + tall / 2), right - left


class WindowRow(TestCase):
    def test_counter_with_light_windows_is_found_in_every_direction(self):
        picture, centre, length = water_meter()
        for turn in (0, 30, 64, -40):
            turned = picture.rotate(turn, expand=True, fillcolor=(15, 15, 20)) if turn else picture
            moved = centre
            if turn:
                angle = math.radians(turn)
                dx, dy = centre[0] - picture.width / 2, centre[1] - picture.height / 2
                moved = (turned.width / 2 + dx * math.cos(angle) + dy * math.sin(angle),
                         turned.height / 2 - dx * math.sin(angle) + dy * math.cos(angle))
            found = register_scan.ladders(turned, 5)
            self.assertTrue(found, turn)
            _quality, angle_found, spot, width, _height = found[0]
            self.assertLess(math.dist(spot, moved), 12, turn)
            self.assertLess(abs(width - length) / length, .15, turn)
            # Der Winkel stimmt bis auf eine halbe Drehung (ein Kopfstand wird später geprüft).
            difference = (angle_found + turn) % 180
            self.assertLess(min(difference, 180 - difference), 4, turn)

    def test_place_cuts_the_counter_into_the_row(self):
        picture, centre, length = water_meter()
        places = register_scan.ladder_places(picture, 5)
        self.assertTrue(places)
        box, rotation, row = places[0]
        cut = turn_crop(picture.crop(box), rotation)
        middle = ((row[0] + row[2]) / 2000 * cut.width + box[0], (row[1] + row[3]) / 2000 * cut.height + box[1])
        self.assertLess(math.dist(middle, centre), 8)
        self.assertLess(abs((row[2] - row[0]) / 1000 * cut.width - length) / length, .15)

    def test_setup_search_tries_the_window_row_first(self):
        picture, centre, _length = water_meter()
        places = register_scan.places(picture, 5)
        self.assertTrue(places)
        box, _rotation, _row = places[0]
        self.assertLessEqual(box[0], centre[0])
        self.assertGreaterEqual(box[2], centre[0])
        self.assertLessEqual(box[1], centre[1])
        self.assertGreaterEqual(box[3], centre[1])

    def test_bold_print_alone_is_no_counter(self):
        picture = Image.new("RGB", (640, 480), (205, 210, 200))
        draw = ImageDraw.Draw(picture)
        for index in range(6):
            x = 150 + index * 50
            draw.rectangle((x, 200, x + 36, 260), fill=(35, 35, 40))
            draw.rectangle((x + 10, 212, x + 26, 248), fill=(205, 210, 200))
        self.assertEqual(register_scan.ladders(picture, 5), [])

    def test_gas_meter_demo_pictures_show_no_window_row(self):
        folder = Path(__file__).resolve().parents[1] / "demo_images"
        for path in sorted(folder.glob("gas-*.png")):
            with Image.open(path) as picture:
                self.assertEqual(register_scan.ladders(picture.convert("RGB"), 8), [], path.name)

    def test_search_can_be_stopped(self):
        picture, _centre, _length = water_meter()
        self.assertEqual(register_scan.ladders(picture, 5, stopped=lambda: True), [])
