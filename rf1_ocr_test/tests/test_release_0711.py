"""0.7.11: frames with room around them, and a quick second picture for the confirmation."""

from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import known_window
from calibration import Layout
from layout import turn_crop

SOURCE = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")


def white_centre(picture):
    left, top, right, bottom = picture.convert("L").point(lambda value: 255 if value > 200 else 0).getbbox()
    return (left + right) / 2, (top + bottom) / 2


class Room(TestCase):
    def test_cells_stay_on_the_same_digits(self):
        frame = Image.new("RGB", (800, 600), (30, 30, 30))
        ImageDraw.Draw(frame).ellipse((326, 296, 338, 308), fill=(255, 255, 255))
        for box, rotation in (((270, 192, 397, 411), 69), ((270, 192, 397, 411), -111), ((250, 250, 420, 350), 0),
                              ((0, 240, 400, 360), 20)):
            layout = Layout(box, rotation, 100, known_window.uniform_boxes((100, 300, 900, 700), 5), "known_window")
            grown = known_window.roomy(layout, frame.size)
            self.assertNotEqual(grown.box, layout.box)
            places = []
            for candidate in (layout, grown):
                register = turn_crop(frame.crop(candidate.box), candidate.rotation)
                x, y = white_centre(register)
                row = known_window.row_of(candidate.digit_boxes)
                places.append(((x * 1000 / register.width - row[0]) / (row[2] - row[0]),
                               (y * 1000 / register.height - row[1]) / (row[3] - row[1])))
            self.assertAlmostEqual(places[0][0], places[1][0], delta=.03, msg=str((box, rotation)))
            self.assertAlmostEqual(places[0][1], places[1][1], delta=.06, msg=str((box, rotation)))

    def test_frame_grows_on_every_side_within_the_picture(self):
        layout = Layout((270, 192, 397, 411), 69, 100, known_window.uniform_boxes((100, 300, 900, 700), 5), "x")
        self.assertEqual(known_window.roomy(layout, (800, 600)).box, (238, 160, 429, 443))
        edge = Layout((0, 0, 100, 200), 0, 100, layout.digit_boxes, "x")
        self.assertEqual(known_window.roomy(edge, (800, 600)).box, (0, 0, 125, 225))
        self.assertIs(known_window.roomy(Layout((1, 2, 30, 40), 0, 10, (), "x"), (800, 600)).digit_boxes, ())

    def test_setup_uses_room_and_skips_the_long_search_while_confirming(self):
        self.assertIn("*(known_window.roomy(layout, frame.size) for layout, _score in ranked[:3])]:", SOURCE)
        self.assertIn("candidate = None if (attempt.known_window is not None", SOURCE)
        self.assertIn("and attempt.remember_image(frame, captured)) else attempt.examine(", SOURCE)
