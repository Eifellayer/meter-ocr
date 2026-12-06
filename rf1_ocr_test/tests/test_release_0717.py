"""0.7.17: the pointer dials are found as an even row and each dial is read against its own light."""

import io
import math
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pointer_dials

ROOT = Path(__file__).resolve().parents[1]
PLACES = ((420, 110), (500, 200), (500, 320), (420, 410))


def drop(draw, centre, value, colour, length=40, hub=14):
    """A pointer at ``centre`` showing ``value`` (0 to 10, 0 at the top, clockwise)."""
    angle = math.radians(value * 36)
    x, y = centre
    tip = (x + length * math.sin(angle), y - length * math.cos(angle))
    left = (x + hub * math.cos(angle), y + hub * math.sin(angle))
    right = (x - hub * math.cos(angle), y - hub * math.sin(angle))
    draw.ellipse((x - hub, y - hub, x + hub, y + hub), fill=colour)
    draw.polygon((left, tip, right), fill=colour)


def meter(values=(5.32, 3.21, 2.14, 1.4), faces=None, colours=None, extra=None):
    """A meter face with four dials on an arc; every dial with its own light."""
    image = Image.new("RGB", (640, 520), (28, 14, 14))
    draw = ImageDraw.Draw(image)
    draw.ellipse((120, 10, 620, 510), fill=(205, 210, 205))
    faces = faces or [(205, 210, 205)] * 4
    colours = colours or [(170, 35, 30)] * 4
    for centre, value, face, colour in zip(PLACES, values, faces, colours):
        x, y = centre
        draw.ellipse((x - 50, y - 50, x + 50, y + 50), fill=face, outline=(70, 70, 70), width=2)
        if colour:
            drop(draw, centre, value, colour)
    if extra:
        extra(draw)
    return image


def digits(image, **more):
    reading = pointer_dials.read_pointers(pointer_dials.find_pointers(image, **more),
                                          layout={"reversed": False, "turn": "clockwise"})
    return "".join(str(digit) for digit in reading["digits"]) if reading else None


class EveryDialAgainstItsOwnLight(TestCase):
    def test_all_four_dials_in_good_light(self):
        self.assertEqual(digits(meter()), "5321")

    def test_dial_in_the_yellow_shadow_is_read(self):
        faces = [(205, 210, 205)] * 3 + [(96, 92, 58)]
        colours = [(170, 35, 30)] * 3 + [(104, 46, 26)]
        self.assertEqual(digits(meter(faces=faces, colours=colours)), "5321")

    def test_pale_pointer_in_the_reflection_of_the_light_is_read(self):
        faces = [(250, 250, 250)] + [(205, 210, 205)] * 3
        colours = [(236, 168, 170)] + [(170, 35, 30)] * 3
        self.assertEqual(digits(meter(faces=faces, colours=colours)), "5321")

    def test_noise_around_a_dark_dial_does_not_bend_its_pointer(self):
        import random
        random.seed(4)
        faces = [(205, 210, 205)] * 3 + [(80, 78, 60)]
        colours = [(170, 35, 30)] * 3 + [(100, 40, 28)]
        image = meter(faces=faces, colours=colours)
        pixels = image.load()
        x0, y0 = PLACES[3]
        for y in range(y0 - 50, y0 + 51):
            for x in range(x0 - 50, x0 + 51):
                r, g, b = pixels[x, y]
                pixels[x, y] = (max(0, min(255, r + random.randint(-14, 14))), max(0, min(255, g + random.randint(-14, 14))), b)
        self.assertEqual(digits(image), "5321")


class OnlyTheEvenRowCounts(TestCase):
    def test_red_drop_beside_the_row_is_not_a_dial(self):
        def beside(draw):
            draw.ellipse((525, 395, 625, 495), fill=(60, 30, 30))
            drop(draw, (575, 445), 3.0, (150, 40, 36))
        found = pointer_dials.find_pointers(meter(extra=beside))
        self.assertEqual(len(found), 4, [shape["centre"] for shape in found])
        self.assertTrue(all(shape["centre"][0] < 540 for shape in found))
        self.assertEqual(digits(meter(extra=beside)), "5321")

    def test_many_red_shadows_around_the_meter_do_not_push_out_a_dial(self):
        def shadows(draw):
            for index in range(16):
                x, y = 20 + (index % 4) * 28, 30 + (index // 4) * 120
                draw.ellipse((x, y, x + 60, y + 90), fill=(120, 40, 36))
        self.assertEqual(digits(meter(extra=shadows)), "5321")

    def test_row_is_found_from_two_pointers_the_search_sees(self):
        # The search of the whole picture only sees the two middle dials; the others are found
        # where the row goes on.
        image = meter()
        search = pointer_dials.candidates

        def two_only(picture, levels=(1.0,)):
            shapes, scale = search(picture, levels)
            return [shape for shape in shapes if 150 < shape["centre"][1] / scale < 370], scale

        with patch.object(pointer_dials, "candidates", side_effect=two_only):
            self.assertEqual(digits(image), "5321")

    def test_chains_need_even_distances_and_an_even_bend(self):
        def shape(x, y, area=400):
            return {"centre": (x, y), "area": area}
        arc = [shape(*place) for place in PLACES]
        chains = pointer_dials.dial_chains(arc + [shape(575, 445), shape(60, 60)])
        self.assertEqual(sorted(tuple(s["centre"]) for s in chains[0]), sorted(PLACES))
        self.assertEqual(pointer_dials.dial_chains([shape(0, 0), shape(100, 0), shape(400, 0)]), [])
        self.assertEqual(pointer_dials.dial_chains([shape(0, 0), shape(100, 0), shape(200, 0, area=4000)]), [])
        self.assertEqual(len(pointer_dials.dial_chains([shape(0, 0), shape(100, 0), shape(200, 0)])[0]), 3)


class DialsStayWhereTheyWereFound(TestCase):
    def test_known_places_are_read_without_a_search(self):
        places = {"centres": [list(place) for place in PLACES], "radius": 50}
        with patch.object(pointer_dials, "candidates", side_effect=AssertionError("no search")):
            found = pointer_dials.find_pointers(meter(values=(7.4, 4.1, 0.9, 9.2)), places)
        self.assertEqual(len(found), 4)
        self.assertTrue(all(shape["stored"] for shape in found))
        self.assertEqual(digits(meter(values=(7.4, 4.1, 0.9, 9.2)), places=places), "7409")

    def test_moved_camera_is_searched_again(self):
        places = {"centres": [[x - 200, y] for x, y in PLACES], "radius": 50}
        found = pointer_dials.find_pointers(meter(), places)
        self.assertEqual(len(found), 4)
        self.assertFalse(any(shape.get("stored") for shape in found))

    def test_finer_dial_corrects_all_dials_before_it(self):
        self.assertEqual(pointer_dials.digits_of([1.0, 0.02, 9.95, 0.5]), [1, 0, 0, 0])
        self.assertEqual(pointer_dials.digits_of([4.26, 3.99, 9.68, 6.29]), [4, 3, 9, 6])
        self.assertEqual(pointer_dials.digits_of([2.96, 0.2, 2.5]), [3, 0, 2])
        self.assertEqual(pointer_dials.digits_of([]), [])

    def test_app_keeps_the_places_and_drops_readings_of_the_old_search(self):
        import run
        content = io.BytesIO()
        meter().save(content, "JPEG", quality=92)
        history = {"pointer_reading": {"total": 501.2923, "dials": 5, "centres": [[1, 1]] * 5,
                                       "layout_votes": {"0:clockwise": 4}}}
        rules = {"meter_kind": "water", "rotation": 0}
        sent = []
        with patch.object(run.debug_log, "record"), patch.object(run, "atomic_write"):
            note = run.pointer_reading(history, content.getvalue(), rules, "00501", "T", "t",
                                       publish=lambda url, payload, token: sent.append(payload["state"]))
            self.assertEqual(note, "Mit Zeigern: 501.5321 m³.")
            stored = history["pointer_reading"]
            self.assertEqual(stored["search"], run.POINTER_SEARCH)
            self.assertEqual(stored["dials"], 4)
            self.assertEqual(stored["layout_votes"]["0:clockwise"], 5)
            self.assertEqual(len(stored["places"]["centres"]), 4)
            self.assertEqual(stored["places"]["size"], [640, 520])
            places = dict(stored["places"])
            with patch.object(pointer_dials, "candidates", side_effect=AssertionError("no search")):
                run.pointer_reading(history, content.getvalue(), rules, "00501", "T", "t", publish=lambda *a: None)
            self.assertEqual(history["pointer_reading"]["places"], places, "places stay as they were found")

    def test_picture_shows_the_dial_and_the_reading(self):
        image = meter()
        shapes = pointer_dials.find_pointers(image)
        result = pointer_dials.read_pointers(shapes)
        self.assertTrue(all(shape["radius"] > 30 for shape in shapes))
        plain = Image.open(io.BytesIO(pointer_dials.picture(image, shapes))).convert("RGB")
        drawn = Image.open(io.BytesIO(pointer_dials.picture(image, shapes, result, whole=501))).convert("RGB")
        corner = lambda picture: sum(sum(picture.getpixel((x, y))) for x in range(0, 90, 3) for y in range(0, 22, 3))
        self.assertLess(corner(drawn), corner(plain) * .6, "the reading is written on a dark field at the top left")

    def test_texts(self):
        import i18n
        panel = (ROOT / "panel.py").read_text(encoding="utf-8")
        self.assertIn("jeder grüne Kreis ist eine erkannte Messuhr", panel)
        self.assertTrue(any("jeder grüne Kreis" in key and key in panel for key in i18n.EN_UI))
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertTrue("## 0.7.17" in changelog)
