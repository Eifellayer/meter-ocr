"""0.6.3: Speichern-Knopf der Einstellungen bleibt sichtbar, Speichern wird sichtbar bestätigt."""

import os
import unittest

from test_ingress import IngressFixture


class SaveBarTest(IngressFixture):
    def test_the_save_button_stays_in_view_and_saving_is_confirmed(self):
        from playwright.sync_api import sync_playwright

        self.skip_setup()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("RF1_CHROMIUM"))
            for width in (390, 1200):
                page = browser.new_page(viewport={"width": width, "height": 800}, locale="de-DE")
                page.set_default_timeout(7000)
                page.goto(self.base + "/?ui=settings")
                page.evaluate("document.querySelector('#automatic-settings').open = true")
                field = page.locator('#auto-form [name="interval_minutes"]')
                field.scroll_into_view_if_needed()
                box = page.locator("#save-auto-settings").bounding_box()
                self.assertIsNotNone(box)
                self.assertLessEqual(box["y"] + box["height"], 800)
                self.assertGreaterEqual(box["y"], 0)
                field.fill("30")
                page.locator("#save-auto-settings").click()
                toast = page.locator(".save-toast")
                toast.wait_for(state="visible")
                self.assertIn("gespeichert", toast.get_attribute("data-text"))
                self.assertEqual(30, self.rules["interval_minutes"])
                page.close()
            browser.close()


if __name__ == "__main__":
    unittest.main()
