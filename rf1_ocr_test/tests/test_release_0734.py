"""0.7.34: nach einer Prüfung mit einer Nachkommastelle weniger springt der angezeigte Stand nicht zurück.

Eine verkürzt bestätigte Ablesung zeigt den gröberen Wert (10800.8). Liest die nächste vollständige
Prüfung knapp darunter (10800.79), wurde der angezeigte Stand um diesen Hauch zurückgesetzt. Er
bleibt jetzt stehen, bis eine Ablesung ihn erreicht.
"""

from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run  # noqa: E402

CAMERA = "camera.meter"


def reading(text, decimals):
    return {"camera": CAMERA, "reading": text, "decimals": decimals, "integer_digits": 5, "image_time": 1}


class KeinRuecksprung(TestCase):
    def test_feinere_ablesung_knapp_unter_dem_groben_stand_laesst_ihn_stehen(self):
        history = {"standalone_reading": reading("10800.8", 1)}
        self.assertIsNone(run.next_standalone(history, reading("10800.79", 2)))
        self.assertIsNone(run.next_standalone(history, reading("10800.795", 3)))

    def test_feinere_ablesung_ab_dem_groben_stand_wird_gezeigt(self):
        history = {"standalone_reading": reading("10800.8", 1)}
        self.assertEqual("10800.80", run.next_standalone(history, reading("10800.80", 2))["reading"])
        self.assertEqual("10800.86", run.next_standalone(history, reading("10800.86", 2))["reading"])

    def test_bestaetigter_lesefehler_setzt_weiterhin_zurueck(self):
        history = {"standalone_reading": reading("10800.8", 1)}
        self.assertEqual("10800.79", run.next_standalone(history, reading("10800.79", 2), lower_recovered=True)["reading"])

    def test_gleiche_genauigkeit_unveraendert(self):
        history = {"standalone_reading": reading("10800.80", 2)}
        self.assertIsNone(run.next_standalone(history, reading("10800.79", 2)))
        self.assertEqual("10800.81", run.next_standalone(history, reading("10800.81", 2))["reading"])
