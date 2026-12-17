"""0.7.37: Anzeige beim Wasserzähler.

- Der Zählerstand zeigt hinter den Rollen die Nachkommastellen der kleinen Zeiger.
- „Die letzten Leseversuche“ werden je Zähler gemerkt, nicht mehr für alle gemeinsam.
- Das Bild der kleinen Zeiger steht bei der aktuellen Prüfung.
"""

import json
import os
import time
import unittest
from pathlib import Path

from test_ingress import IngressFixture

PANEL = (Path(__file__).resolve().parents[1] / "panel.py").read_text(encoding="utf-8")
POINTER = {"published": 504.4317, "total": 504.4317, "dials": 4, "accepted_time": 1.0}


class Zeigerstellen(unittest.TestCase):
    def test_nachkommastellen_der_zeiger(self):
        import panel
        self.assertEqual("4317", panel.pointer_decimals({"pointer_reading": POINTER}, "00504"))
        self.assertEqual("0700", panel.pointer_decimals(
            {"pointer_reading": {**POINTER, "published": 504.07}}, "504"))

    def test_nur_bestaetigt_und_passend_zu_den_rollen(self):
        import panel
        unconfirmed = {key: value for key, value in POINTER.items() if key != "accepted_time"}
        self.assertEqual("", panel.pointer_decimals({"pointer_reading": unconfirmed}, "00504"))
        self.assertEqual("", panel.pointer_decimals({"pointer_reading": POINTER}, "00505"))
        self.assertEqual("", panel.pointer_decimals({"pointer_reading": POINTER}, "0050?"))
        self.assertEqual("", panel.pointer_decimals({"pointer_reading": POINTER}, "10504.43"))
        self.assertEqual("", panel.pointer_decimals({}, "00504"))
        self.assertEqual("", panel.pointer_decimals({"pointer_reading": POINTER}, None))


class Seite(unittest.TestCase):
    def test_leseversuche_werden_je_zaehler_gemerkt(self):
        self.assertIn("const lastReadingsKey = 'rf1-last-readings-z' + meterSlot;", PANEL)
        self.assertNotIn("const lastReadingsKey = 'rf1-last-readings';", PANEL)

    def test_zeigerbild_steht_bei_der_aktuellen_pruefung(self):
        card = PANEL[PANEL.index('id="automatic-images"'):PANEL.index('class="background-work-box"')]
        self.assertIn('id="pointer-figure"', card)
        self.assertEqual(1, PANEL.count('id="pointer-figure"'))


@unittest.skipUnless(os.getenv("RF1_CHROMIUM"), "Chromium fehlt")
class Anzeige(IngressFixture):
    def test_zaehlerstand_zeigt_die_zeigerstellen(self):
        from playwright.sync_api import sync_playwright

        self.skip_setup()
        self.source_selected = True
        now = time.time()
        self.history.write_text(json.dumps({
            "check_status": "ocr_only", "ocr_value": "00504", "last_check_at": now, "last_epoch": now,
            "pointer_reading": POINTER}))
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("RF1_CHROMIUM"))
            page = browser.new_page(viewport={"width": 390, "height": 844}, locale="de-DE")
            page.set_default_timeout(7000)
            page.goto(self.base)
            page.wait_for_function("() => document.querySelectorAll('#meter-odometer .roller.pointer').length === 4")
            self.assertEqual("00504,4317m³", page.locator("#meter-odometer").inner_text().replace("\n", ""))
            self.assertIn("00504,4317", page.locator("#meter-odometer").get_attribute("aria-label"))
            self.assertEqual("1", page.evaluate("meterSlot"))
            browser.close()


if __name__ == "__main__":
    unittest.main()
