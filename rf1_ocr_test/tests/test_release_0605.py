"""0.6.5: der Assistent prüft den eingetragenen Zählerstand schon im Schritt selbst."""

import os
import unittest

from test_ingress import IngressFixture


class ReadingCheckTest(IngressFixture):
    def test_a_reading_with_too_few_decimals_is_caught_in_its_step(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("RF1_CHROMIUM"))
            page = browser.new_page(viewport={"width": 1000, "height": 860}, locale="de-DE")
            page.set_default_timeout(7000)
            page.goto(self.base + "/")
            page.locator("#wizard-source-mode").select_option("esphome")
            page.locator('#setup-form [name="camera"]').fill("camera.gasmeter")
            for step in (0, 1):
                page.locator(f'.setup-step[data-step="{step}"] .setup-next').click()
            page.evaluate("document.querySelector('#setup-form').elements.decimals.value = '2'")
            field = page.locator('#setup-form [name="fallback_value"]')
            field.fill("10660,2")
            page.locator('.setup-step[data-step="2"] .setup-next').click()
            self.assertEqual("2", page.locator("#setup-form .setup-step.active").get_attribute("data-step"))
            self.assertIn("2 Nachkommastellen", field.evaluate("field => field.validationMessage"))
            field.fill("10660,21")
            page.locator('.setup-step[data-step="2"] .setup-next').click()
            self.assertEqual("3", page.locator("#setup-form .setup-step.active").get_attribute("data-step"))
            page.locator('.setup-step[data-step="3"] .setup-back').click()
            field.fill("")
            page.locator('.setup-step[data-step="2"] .setup-next').click()
            self.assertEqual("3", page.locator("#setup-form .setup-step.active").get_attribute("data-step"))
            browser.close()


class AlignmentLightTests(unittest.TestCase):
    def test_the_permanent_switch_and_the_light_are_switched(self):
        import run
        calls = []

        def post(url, token, payload):
            calls.append((url.rsplit("/", 2)[-2:], payload))
            if url.endswith("/template"):
                template = payload["template"]
                return b"switch.kamera_blitz_dauerhaft_an_einrichtung" if "switch" in template else b"light.kamera_blitz"
            return b"[]"

        run.CAMERA_LIGHT_CACHE.clear()
        state = {}
        source = {"mode": "esphome", "camera": "camera.zaehler", "light": "", "camera_light": True}
        self.assertTrue(run.alignment_lights(state, source, "t", True, post=post))
        self.assertEqual("switch.kamera_blitz_dauerhaft_an_einrichtung", state["switch"])
        services = [call[0] for call in calls if call[0][0] in ("switch", "light")]
        self.assertEqual([["switch", "turn_on"], ["light", "turn_on"]], services)
        calls.clear()
        run.alignment_lights(state, source, "t", False, post=post)
        self.assertEqual([["switch", "turn_off"], ["light", "turn_off"]], [call[0] for call in calls])

    def test_without_a_camera_nothing_is_switched(self):
        import run
        self.assertFalse(run.alignment_lights({}, {"mode": "slfork", "camera": ""}, "t", True, post=lambda *a: b""))


class AlignmentPageTest(IngressFixture):
    def test_the_page_shows_the_live_picture_and_stops(self):
        import base64
        import io
        from PIL import Image
        from playwright.sync_api import sync_playwright

        buffer = io.BytesIO()
        Image.new("RGB", (64, 48), "gray").save(buffer, "JPEG")
        seen = []

        def alignment(action):
            seen.append(action)
            if action == "picture":
                return buffer.getvalue(), {"sharpness": 12.5, "brightness": 128, "contrast": 40}
            return {"active": action == "start"}

        self.camera_alignment = alignment
        self.skip_setup()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("RF1_CHROMIUM"))
            page = browser.new_page(viewport={"width": 1000, "height": 860}, locale="de-DE")
            page.set_default_timeout(7000)
            page.goto(self.base + "/?ui=tools")
            page.evaluate("document.querySelector('#camera-alignment').open = true")
            page.locator("#alignment-start").click()
            page.locator("#alignment-image").wait_for(state="visible")
            self.assertEqual("12.5", page.locator("#alignment-sharpness").inner_text())
            page.locator("#alignment-stop").click()
            page.locator("#alignment-start").wait_for(state="visible")
            page.wait_for_timeout(300)
            browser.close()
        self.assertEqual("start", seen[0])
        self.assertIn("picture", seen)
        self.assertEqual("stop", seen[-1])


if __name__ == "__main__":
    unittest.main()
