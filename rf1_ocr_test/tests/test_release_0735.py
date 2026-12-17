"""0.7.35: beim Ausrichten lassen sich Licht und Bild der Kamera einstellen.

Belichtung, Verstärkung, Helligkeit, automatische Belichtung, Umdrehen, Spiegeln und die Helligkeit
des Blitzes werden unter den Entitäten des Kamera-Geräts gefunden; nichts ist fest eingetragen.
"""

import json
import os
import unittest

from test_ingress import IngressFixture

CAMERA = "camera.kamera_bild"
ITEMS = [
    {"id": "light.kamera_blitz", "state": "on", "min": None, "max": None, "step": None, "brightness": 128},
    {"id": "number.kamera_belichtung", "state": "40.0", "min": 0, "max": 1200, "step": 10, "brightness": None},
    {"id": "number.kamera_verstarkung", "state": "20.0", "min": 0, "max": 30, "step": 1, "brightness": None},
    {"id": "number.kamera_helligkeit", "state": "2.0", "min": -2, "max": 2, "step": 1, "brightness": None},
    {"id": "switch.kamera_automatische_belichtung", "state": "on", "min": None, "max": None, "step": None, "brightness": None},
    {"id": "switch.kamera_bild_umdrehen", "state": "off", "min": None, "max": None, "step": None, "brightness": None},
    {"id": "switch.kamera_bild_spiegeln", "state": "unavailable", "min": None, "max": None, "step": None, "brightness": None},
    {"id": "switch.kamera_blitz_dauerhaft_an_einrichtung", "state": "off", "min": None, "max": None, "step": None, "brightness": None},
    {"id": "number.kamera_wlan_kanal", "state": "6", "min": 1, "max": 13, "step": 1, "brightness": None},
]


def home_assistant(calls, items=ITEMS):
    def post(url, token, payload):
        if url.endswith("/template"):
            return json.dumps(items).encode("utf-8")
        calls.append((url.split("/services/")[1], payload))
        return b"[]"
    return post


class KameraEinstellungen(unittest.TestCase):
    def test_einstellungen_werden_am_geraet_der_kamera_gefunden(self):
        import run
        found = run.alignment_controls(CAMERA, "t", post=home_assistant([]))
        self.assertEqual({"flash", "exposure", "gain", "brightness", "auto_exposure", "flip"}, set(found))
        self.assertEqual({"entity": "number.kamera_belichtung", "kind": "number", "value": 40.0,
                          "min": 0.0, "max": 1200.0, "step": 10.0}, found["exposure"])
        self.assertEqual(128, found["flash"]["value"])
        self.assertIs(True, found["auto_exposure"]["value"])
        self.assertIs(False, found["flip"]["value"])

    def test_die_seite_erfaehrt_keine_entitaetsnamen(self):
        import run
        public = run.public_alignment_controls(run.alignment_controls(CAMERA, "t", post=home_assistant([])))
        self.assertNotIn("kamera", json.dumps(public))
        self.assertEqual("number", public["gain"]["kind"])

    def test_schluessel_stimmen_mit_der_seite_ueberein(self):
        import panel
        import run
        self.assertEqual(set(run.ALIGNMENT_CONTROL_KEYS), set(panel.ALIGNMENT_CONTROL_KEYS))

    def test_zahl_schalter_und_blitz_werden_gesetzt(self):
        import run
        calls = []
        post = home_assistant(calls)
        run.set_alignment_control(CAMERA, "t", "exposure", "120", post=post)
        run.set_alignment_control(CAMERA, "t", "auto_exposure", "0", post=post)
        run.set_alignment_control(CAMERA, "t", "flip", "1", post=post)
        run.set_alignment_control(CAMERA, "t", "flash", "200", post=post)
        self.assertEqual([
            ("number/set_value", {"entity_id": "number.kamera_belichtung", "value": 120.0}),
            ("switch/turn_off", {"entity_id": "switch.kamera_automatische_belichtung"}),
            ("switch/turn_on", {"entity_id": "switch.kamera_bild_umdrehen"}),
            ("light/turn_on", {"entity_id": "light.kamera_blitz", "brightness": 200}),
        ], calls)

    def test_wert_ausserhalb_des_bereichs_und_fremde_einstellung_werden_abgelehnt(self):
        import run
        calls = []
        post = home_assistant(calls)
        for value in ("5000", "-1", "nan", ""):
            with self.assertRaises(ValueError):
                run.set_alignment_control(CAMERA, "t", "exposure", value, post=post)
        with self.assertRaises(ValueError):
            run.set_alignment_control(CAMERA, "t", "flip", "2", post=post)
        for key in ("mirror", "wlan_kanal", "nichts"):
            with self.assertRaises(LookupError):
                run.set_alignment_control(CAMERA, "t", key, "1", post=post)
        self.assertEqual([], calls)

    def test_kamera_ohne_einstellungen(self):
        import run
        self.assertEqual({}, run.alignment_controls(CAMERA, "t", post=home_assistant([], items=[])))
        self.assertEqual({}, run.alignment_controls("", "t", post=home_assistant([])))

        def broken(url, token, payload):
            raise OSError("offline")
        self.assertEqual({}, run.alignment_controls(CAMERA, "t", post=broken))


class EinstellungenAufDerSeite(IngressFixture):
    def test_regler_erscheinen_beim_ausrichten_und_setzen_den_wert(self):
        import io
        from PIL import Image
        from playwright.sync_api import sync_playwright

        buffer = io.BytesIO()
        Image.new("RGB", (64, 48), "gray").save(buffer, "JPEG")
        controls = {"exposure": {"kind": "number", "value": 40, "min": 0, "max": 1200, "step": 10},
                    "auto_exposure": {"kind": "switch", "value": True}}
        seen = []

        def alignment(action, key=None, value=None):
            seen.append((action, key, value))
            if action == "picture":
                return buffer.getvalue(), {"sharpness": 12.5, "brightness": 128, "contrast": 40}
            if action == "set" and key == "auto_exposure":
                controls[key]["value"] = value == "1"
            elif action == "set":
                controls[key]["value"] = float(value)
            if action in ("controls", "set"):
                return {"active": True, "controls": controls}
            return {"active": action == "start"}

        self.camera_alignment = alignment
        self.skip_setup()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("RF1_CHROMIUM"))
            page = browser.new_page(viewport={"width": 1000, "height": 860}, locale="de-DE")
            page.set_default_timeout(7000)
            page.goto(self.base + "/?ui=tools")
            page.evaluate("document.querySelector('#camera-alignment').open = true")
            self.assertFalse(page.locator("#alignment-controls").is_visible())
            page.locator("#alignment-start").click()
            page.locator('.alignment-control[data-key="exposure"]').wait_for(state="visible")
            self.assertEqual(2, page.locator(".alignment-control").count())
            self.assertIn("Belichtung", page.locator('.alignment-control[data-key="exposure"]').inner_text())
            page.locator('.alignment-control[data-key="auto_exposure"] input').uncheck()
            page.wait_for_function("() => !document.querySelector('.alignment-control[data-key=auto_exposure] input').checked")
            page.locator('.alignment-control[data-key="exposure"] input').evaluate(
                "field => { field.value = '120'; field.dispatchEvent(new Event('change')); }")
            page.wait_for_function("() => document.querySelector('.alignment-control[data-key=exposure] output').textContent === '120'")
            page.locator("#alignment-stop").click()
            page.locator("#alignment-start").wait_for(state="visible")
            self.assertFalse(page.locator("#alignment-controls").is_visible())
            browser.close()
        self.assertIn(("set", "auto_exposure", "0"), seen)
        self.assertIn(("set", "exposure", "120"), seen)

    def test_unbekannte_einstellung_wird_abgelehnt(self):
        self.camera_alignment = lambda action, *more: {"active": True, "controls": {}}
        self.skip_setup()
        for key, value in (("wlan_kanal", "1"), ("exposure", "abc"), ("exposure", "1e9")):
            status = self.submit("/kamera-ausrichten", action="set", key=key, value=value, lang="de")[0]
            self.assertEqual(400, status, (key, value))


if __name__ == "__main__":
    unittest.main()
