"""0.7.33: Zählwerke ohne Stege und klein abgebildete Zählwerke werden in der Einrichtung gefunden.

Die Suche nach Fensterleisten braucht dunkle Stege zwischen den Ziffern. Manche Zählwerke zeigen
ihre Ziffern auf einem durchgehenden hellen Streifen, bei anderen sind die Stege im Bild nur
haarfein, und aus größerem Abstand ist das Zählwerk klein. Gesucht wird deshalb zusätzlich nach
einer Reihe gleich großer Zeichen in gleichem Abstand, über und unter der eine Kante läuft. Die
Bilder hier sind künstlich nachgebaut.
"""

from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import register_scan
from layout import turn_crop
from tests.test_release_0731 import digit

FACE = (205, 210, 200)


def plain_meter(reading="00158", size=(640, 820), cell=34, tall=50, origin=(190, 300), light=True):
    """Zifferblatt mit einem Zählwerk ohne Stege, darunter eine eng gesetzte Nummer und ein Strichcode."""
    picture = Image.new("RGB", size, (40, 40, 45))
    draw = ImageDraw.Draw(picture)
    draw.ellipse((40, 130, size[0] - 40, size[1] - 130), fill=FACE)
    left, top = origin
    right = left + cell * len(reading)
    band, ink = ((240, 240, 235), (25, 25, 25)) if light else ((20, 20, 20), (235, 235, 230))
    draw.rectangle((left - 3, top - 3, right + 3, top + tall + 3), fill=(110, 110, 110))
    draw.rectangle((left, top, right, top + tall), fill=band)
    for index, sign in enumerate(reading):
        digit(draw, left + index * cell + cell // 4, top + tall // 6, cell // 2, tall * 2 // 3, sign, colour=ink)
    # Eng gesetzte Nummer: Zeichen dicht an dicht, ohne Fenster.
    for index, sign in enumerate("27252241"):
        digit(draw, left + index * 15, top + 3 * tall, 12, 20, sign, colour=(60, 60, 60))
    # Strichcode.
    for index in range(30):
        draw.rectangle((left + index * 5, top + 4 * tall, left + index * 5 + 1 + index % 2, top + 4 * tall + 40),
                       fill=(20, 20, 20))
    return picture, (left, top, right, top + tall)


def row_centre(place):
    """Mitte der gefundenen Reihe im Bild (für ungedrehte Funde)."""
    box, _rotation, row = place
    width, height = box[2] - box[0], box[3] - box[1]
    return (box[0] + (row[0] + row[2]) / 2000 * width, box[1] + (row[1] + row[3]) / 2000 * height)


def inside(point, rect, slack=0):
    return rect[0] - slack <= point[0] <= rect[2] + slack and rect[1] - slack <= point[1] <= rect[3] + slack


class ZaehlwerkOhneStege(TestCase):
    def test_durchgehender_heller_streifen_wird_gefunden(self):
        picture, counter = plain_meter()
        self.assertEqual(register_scan.ladder_places(picture, 5), [], "ohne Stege keine Fensterleiste")
        found = register_scan.row_places(picture, 5)
        self.assertTrue(found)
        self.assertEqual(found[0][1], 0)
        self.assertTrue(inside(row_centre(found[0]), counter))

    def test_reihe_deckt_die_ziffern(self):
        picture, counter = plain_meter()
        box, rotation, row = register_scan.row_places(picture, 5)[0]
        width, height = box[2] - box[0], box[3] - box[1]
        left, right = box[0] + row[0] * width / 1000, box[0] + row[2] * width / 1000
        top, bottom = box[1] + row[1] * height / 1000, box[1] + row[3] * height / 1000
        self.assertLess(abs(left - counter[0]), 12)
        self.assertLess(abs(right - counter[2]), 12)
        self.assertLessEqual(top, counter[1] + 10)
        self.assertGreaterEqual(bottom, counter[3] - 10)

    def test_helle_ziffern_auf_dunklen_rollen(self):
        picture, counter = plain_meter(light=False)
        found = register_scan.row_places(picture, 5)
        self.assertTrue(found)
        self.assertTrue(inside(row_centre(found[0]), counter))

    def test_klein_abgebildetes_zaehlwerk(self):
        picture, counter = plain_meter()
        small = Image.new("RGB", (640, 820), (40, 40, 45))
        small.paste(picture.resize((240, 308), Image.Resampling.LANCZOS), (200, 250))
        found = register_scan.row_places(small, 5)
        self.assertTrue(found)
        shrunk = tuple(value * 240 / 640 + offset for value, offset in zip(counter, (200, 250, 200, 250)))
        self.assertTrue(inside(row_centre(found[0]), shrunk, slack=3))

    def test_gedrehtes_zaehlwerk(self):
        picture, _counter = plain_meter()
        for turn in (30, -40):
            turned = picture.rotate(turn, resample=Image.Resampling.BICUBIC, fillcolor=(40, 40, 45))
            found = register_scan.row_places(turned, 5)
            self.assertTrue(found, turn)
            box, rotation, row = found[0]
            # Der gedrehte Ausschnitt zeigt die Reihe wieder waagerecht: fünf dunkle Ziffern auf Hell.
            cut = turn_crop(turned.crop(box), rotation).convert("L")
            window = cut.crop((row[0] * cut.width // 1000, row[1] * cut.height // 1000,
                               row[2] * cut.width // 1000, row[3] * cut.height // 1000))
            self.assertGreater(window.width, 3 * window.height, turn)
            values = sorted(window.resize((60, 20)).tobytes())
            self.assertGreater(values[len(values) // 2], 180, turn)

    def test_eine_ziffer_zwischen_zwei_stellungen(self):
        picture, counter = plain_meter()
        draw = ImageDraw.Draw(picture)
        # Die dritte Ziffer fehlt (Rolle dreht gerade): ihr Platz ist leer.
        draw.rectangle((counter[0] + 2 * 34 + 2, counter[1] + 2, counter[0] + 3 * 34 - 2, counter[3] - 2),
                       fill=(240, 240, 235))
        found = register_scan.row_places(picture, 5)
        self.assertTrue(found)
        self.assertTrue(inside(row_centre(found[0]), counter))


class KeinZaehlwerk(TestCase):
    def test_aufdruck_und_strichcode_allein(self):
        picture, counter = plain_meter()
        ImageDraw.Draw(picture).rectangle((counter[0] - 6, counter[1] - 6, counter[2] + 6, counter[3] + 6), fill=FACE)
        self.assertEqual(register_scan.row_places(picture, 5), [])

    def test_ziffern_ohne_fensterkante(self):
        # Weit gesetzte Ziffern frei auf dem Zifferblatt: ohne Kante darüber und darunter kein Zählwerk.
        picture = Image.new("RGB", (640, 820), FACE)
        draw = ImageDraw.Draw(picture)
        for index, sign in enumerate("00158"):
            digit(draw, 200 + index * 34, 300, 17, 33, sign)
        self.assertEqual(register_scan.row_places(picture, 5), [])

    def test_lange_textzeile(self):
        # Vierzehn gleich große Zeichen in einer Zeile: weder als Ganzes noch jedes zweite ein Zählwerk.
        line = [(60 + index * 36, 300, 34, []) for index in range(14)]
        self.assertEqual(register_scan.glyph_chains(line, 5), [])
        # Sieben Zeichen in gleichem Abstand dagegen schon.
        self.assertEqual(len(register_scan.glyph_chains(line[:7], 5)), 1)


class Reihenfolge(TestCase):
    def test_fensterleiste_bleibt_vorn(self):
        from tests.test_release_0731 import water_meter
        picture = water_meter()[0]
        first = register_scan.places(picture, 5)[0]
        self.assertEqual(first, register_scan.ladder_places(picture, 5)[0])

    def test_reihe_vor_der_alten_suche(self):
        picture, counter = plain_meter()
        found = register_scan.places(picture, 5)
        self.assertTrue(inside(row_centre(found[0]), counter))

    def test_suche_laesst_sich_abbrechen(self):
        picture, _counter = plain_meter()
        self.assertEqual(register_scan.glyph_rows(picture, 5, stopped=lambda: True), [])
