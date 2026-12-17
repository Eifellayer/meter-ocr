"""0.7.36: vier Punkte in einer Version.

1. Die Selbsteinrichtung speichert keinen Rahmen, dessen Lesungen dem gezählten Stand widersprechen.
2. Pause, Weiter und Stopp stehen direkt bei der laufenden Einrichtung auf der Übersicht.
3. Energiesparmodus für kleine Rechner.
4. Lichttest: ein Bild ohne und eines mit Licht.
"""

import io
import json
import os
import unittest

from PIL import Image

from calibration import Calibration, Layout, rise_too_fast, setup_reading_fits
from test_ingress import IngressFixture

LAYOUT = Layout((0, 0, 80, 20), 0, 80)


def counted(litres, stamp, source="kamera"):
    return {"source": source, "anchor_litres": litres, "anchor_time": stamp, "floor_litres": litres,
            "reading_litres": litres, "timestamp": stamp, "step_litres": 10}


class UnpassendeRahmen(unittest.TestCase):
    def test_sprung_ueber_dem_hoechsten_durchfluss_bestaetigt_nicht(self):
        before = {"reading_litres": 5_000_000, "timestamp": 1000.0, "step_litres": 10}
        fast = {"reading_litres": 5_000_910, "timestamp": 1240.0, "step_litres": 10}
        slow = {"reading_litres": 5_000_300, "timestamp": 1240.0, "step_litres": 10}
        self.assertTrue(rise_too_fast(before, fast, 6000))
        self.assertFalse(rise_too_fast(before, slow, 6000))
        self.assertFalse(rise_too_fast({}, fast, 6000))
        self.assertFalse(rise_too_fast(before, fast, None))

    def test_lesung_muss_zum_gezaehlten_stand_passen(self):
        anchor = counted(5_000_000, 0.0)
        self.assertTrue(setup_reading_fits(5_000_200, 600.0, 10, anchor, 6000))
        self.assertFalse(setup_reading_fits(5_004_000, 600.0, 10, anchor, 6000))
        self.assertFalse(setup_reading_fits(4_998_000, 600.0, 10, anchor, 6000))
        self.assertTrue(setup_reading_fits(5_004_000, 600.0, 10, None, 6000))
        self.assertTrue(setup_reading_fits(5_004_000, 600.0, 10, {"total_litres": 3}, 6000))

    def test_speichern_wird_gegen_den_stand_der_statistik_geprueft(self):
        import run
        job = Calibration(limit=20, started=0)
        job.candidate = LAYOUT
        job.counter = {"reading_litres": 5_004_000, "timestamp": 600.0, "step_litres": 10}
        rules = {"max_flow_lph": 6000}
        history = {"consumption": counted(5_000_000, 0.0)}
        self.assertFalse(run.setup_save_fits(job, history, "kamera", rules))
        # Anderer Zähler (andere Bildquelle, Statistik nicht behalten): keine Prüfung.
        self.assertTrue(run.setup_save_fits(job, history, "andere", rules))
        # Statistik beim Zurücksetzen behalten: derselbe Zähler, es wird geprüft.
        self.assertFalse(run.setup_save_fits(
            job, {**history, "statistics_preserved_after_reset": True}, "andere", rules))
        # Ein danach eingegebener Stand geht vor.
        job.known_reading = {"time": 500.0, "value": 5_004_000}
        self.assertTrue(run.setup_save_fits(job, history, "kamera", rules))
        job.known_reading = {"time": -50.0, "value": 5_004_000}
        self.assertFalse(run.setup_save_fits(job, history, "kamera", rules))

    def test_verworfener_rahmen_verliert_alle_bestaetigungen(self):
        job = Calibration(limit=20, started=0, known_good_layout=LAYOUT)
        job.candidate, job.confirmations, job.best, job.best_confirmations = LAYOUT, 3, LAYOUT, 3
        job.counter = {"reading_litres": 5_004_000, "timestamp": 600.0, "step_litres": 10}
        job.drop_candidate(LAYOUT)
        self.assertIsNone(job.candidate)
        self.assertIsNone(job.known_good_layout)
        self.assertEqual((0, 0, {}), (job.confirmations, job.best_confirmations, job.counter))
        self.assertFalse(job.stationary_crop_ready())
        self.assertEqual("implausible", job.rejected[-1]["reason"])
        self.assertIn(LAYOUT.box, job.rejected_regions)


class Pause(unittest.TestCase):
    def test_pause_haelt_die_zeit_an_und_behaelt_den_stand(self):
        job = Calibration(limit=20, started=0.0)
        job.candidate, job.confirmations, job.last_image_at = LAYOUT, 2, 90.0
        left = job.remaining(100.0)
        job.pause(100.0)
        self.assertTrue(job.status(100.0)["paused"])
        self.assertEqual(left, job.remaining(5000.0))
        self.assertFalse(job.expired(5000.0))
        self.assertFalse(job.image_wait_expired(5000.0))
        job.resume(5000.0)
        self.assertFalse(job.status(5000.0)["paused"])
        self.assertEqual(left, job.remaining(5000.0))
        self.assertEqual((LAYOUT, 2), (job.candidate, job.confirmations))
        self.assertFalse(job.image_wait_expired(5010.0))


class PauseAufDerSeite(IngressFixture):
    def test_pause_und_weiter_werden_angenommen(self):
        self.skip_setup()
        self.control_calibration("start", 8)
        self.assertEqual(303, self.submit("/selbsteinrichtung", action="pause", lang="de")[0])
        self.assertIs(True, self.calibration["paused"])
        self.assertEqual(303, self.submit("/selbsteinrichtung", action="resume", lang="de")[0])
        self.assertIs(False, self.calibration["paused"])
        self.assertEqual("waiting", self.calibration["state"])
        self.calibration["state"] = "saved"
        self.assertEqual(409, self.submit("/selbsteinrichtung", action="pause", lang="de")[0])

    @unittest.skipUnless(os.getenv("RF1_CHROMIUM"), "Chromium fehlt")
    def test_knoepfe_stehen_bei_der_laufenden_einrichtung(self):
        from playwright.sync_api import sync_playwright

        self.skip_setup()
        self.source_selected = True
        self.control_calibration("start", 8)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("RF1_CHROMIUM"))
            page = browser.new_page(viewport={"width": 390, "height": 844}, locale="de-DE")
            page.set_default_timeout(7000)
            page.goto(self.base)
            page.locator("#calibration-pause").wait_for(state="visible")
            self.assertTrue(page.locator("#calibration-stop").is_visible())
            self.assertFalse(page.locator("#calibration-resume").is_visible())
            page.locator("#calibration-pause").click()
            page.locator("#calibration-resume").wait_for(state="visible")
            self.assertIn("pausiert", page.locator("#calibration-overview-state").inner_text())
            page.locator("#calibration-resume").click()
            page.locator("#calibration-pause").wait_for(state="visible")
            page.locator("#calibration-stop").click()
            page.wait_for_function("() => document.querySelector('#calibration-run-actions').hidden")
            browser.close()
        self.assertEqual("cancelled", self.calibration["state"])


class Energiesparmodus(unittest.TestCase):
    def test_einstellung_ist_aus_bis_sie_eingeschaltet_wird(self):
        import run
        self.assertFalse(run.power_saving({}))
        self.assertFalse(run.power_saving({"power_saving_enabled": "1"}))
        self.assertTrue(run.power_saving({"power_saving_enabled": True}))

    def test_pruefintervall_mindestens_eine_viertelstunde(self):
        import run
        on = {"power_saving_enabled": True}
        self.assertEqual(15, run.power_saving_interval(5, on))
        self.assertEqual(30, run.power_saving_interval(30, on))
        self.assertEqual(5, run.power_saving_interval(5, {}))

    def test_einrichtung_rechnet_hoechstens_die_halbe_zeit(self):
        import run
        on = {"power_saving_enabled": True}
        self.assertEqual(5, run.setup_capture_pause(5, 28.0, {}))
        self.assertEqual(28.0, run.setup_capture_pause(5, 28.0, on))
        self.assertEqual(run.POWER_SAVING_SETUP_PAUSE, run.setup_capture_pause(5, 3.0, on))

    def test_ziffern_werden_nacheinander_gelesen(self):
        import run
        run._power_saving["on"] = True
        try:
            self.assertEqual(1, run.digit_workers())
        finally:
            run._power_saving["on"] = False


class EnergiesparmodusAufDerSeite(IngressFixture):
    def test_schalter_steht_in_den_einstellungen(self):
        self.skip_setup()
        page, _ = self.request("/?ui=settings")
        self.assertIn('name="power_saving_enabled" value="1" >', page)
        self.assertIn("Energiesparmodus", page)
        english, _ = self.request("/?ui=settings", accept="en")
        self.assertIn("Power-saving mode", english)


def picture(level, spot=False):
    image = Image.new("L", (160, 120), level)
    if spot:
        image.paste(255, (40, 30, 100, 80))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG")
    return buffer.getvalue()


class Lichttest(unittest.TestCase):
    CAMERA = "camera.kamera_bild"

    def run_test(self, dark, lit, source=None, light_state="off"):
        import run
        state = {"on": light_state == "on"}
        calls = []

        def fetch(url, token, timeout=8):
            if "/states/" in url:
                return json.dumps({"state": light_state}).encode("utf-8")
            return lit if state["on"] else dark

        def post(url, token, payload):
            if url.endswith("/template"):
                return b"light.kamera_blitz"
            state["on"] = url.endswith("turn_on")
            calls.append((url.rsplit("/", 1)[1], payload["entity_id"]))
            return b"[]"

        run.CAMERA_LIGHT_CACHE.clear()
        result = run.light_test(source or {"camera": self.CAMERA}, self.CAMERA, "t",
                                fetch=fetch, post=post, sleep=lambda seconds: None)
        return result, calls

    def test_licht_funktioniert(self):
        result, calls = self.run_test(picture(30), picture(140))
        self.assertEqual(("ok", "camera"), (result["verdict"], result["light"]))
        self.assertLess(result["before"], result["after"])
        self.assertEqual([("turn_on", "light.kamera_blitz"), ("turn_off", "light.kamera_blitz")], calls)

    def test_externes_licht_hat_vorrang_und_bleibt_wie_vorher(self):
        result, calls = self.run_test(picture(30), picture(140), light_state="on",
                                      source={"camera": self.CAMERA, "light": "light.keller"})
        self.assertEqual(("ok", "external"), (result["verdict"], result["light"]))
        self.assertEqual(["turn_off", "turn_on", "turn_on"], [name for name, _ in calls])
        self.assertEqual({"light.keller"}, {entity for _, entity in calls})

    def test_licht_ohne_wirkung_heller_fleck_und_zu_dunkel(self):
        self.assertEqual("no_effect_dark", self.run_test(picture(20), picture(24))[0]["verdict"])
        self.assertEqual("no_effect", self.run_test(picture(150), picture(152))[0]["verdict"])
        self.assertEqual("glare", self.run_test(picture(30), picture(120, spot=True))[0]["verdict"])
        self.assertEqual("dim", self.run_test(picture(10), picture(40))[0]["verdict"])

    def test_ohne_licht_wird_nichts_geschaltet(self):
        result, calls = self.run_test(picture(30), picture(140),
                                      source={"camera": self.CAMERA, "camera_light": False})
        self.assertEqual({"verdict": "no_light"}, result)
        self.assertEqual([], calls)


class LichttestAufDerSeite(IngressFixture):
    def test_lichttest_wird_durchgereicht(self):
        seen = []

        def alignment(action, *more):
            seen.append(action)
            return {"active": False, "verdict": "ok", "light": "camera", "before": 30, "after": 140}

        self.camera_alignment = alignment
        self.skip_setup()
        body, status = self.request("/kamera-ausrichten", data=dict(csrf=self.csrf, action="light-test", lang="de"))
        self.assertEqual(200, status)
        self.assertEqual("ok", json.loads(body)["verdict"])
        self.assertEqual(["light-test"], seen)

    @unittest.skipUnless(os.getenv("RF1_CHROMIUM"), "Chromium fehlt")
    def test_ergebnis_steht_auf_der_seite(self):
        from playwright.sync_api import sync_playwright

        self.camera_alignment = lambda action, *more: {
            "active": False, "verdict": "glare", "light": "external", "before": 30, "after": 140}
        self.skip_setup()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("RF1_CHROMIUM"))
            page = browser.new_page(viewport={"width": 1000, "height": 860}, locale="de-DE")
            page.set_default_timeout(7000)
            page.goto(self.base + "/?ui=tools")
            page.evaluate("document.querySelector('#camera-alignment').open = true")
            page.locator("#light-test").click()
            page.wait_for_function("() => document.querySelector('#light-test-result').textContent.includes('hellen Fleck')")
            text = page.locator("#light-test-result").inner_text()
            self.assertIn("externes Licht", text)
            self.assertIn("ohne Licht: 30", text)
            browser.close()


if __name__ == "__main__":
    unittest.main()
