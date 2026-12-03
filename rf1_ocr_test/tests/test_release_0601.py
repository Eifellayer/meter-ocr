"""0.6.1: Einrichtungsassistent Schritt für Schritt, Gaspreis sichtbar, Kameradiagnose mit Werten der Kamera."""

import json
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import camera_diagnosis  # noqa: E402
import i18n  # noqa: E402
import run  # noqa: E402

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
PANEL = (APP / "panel.py").read_text(encoding="utf-8")


def wizard_steps():
    form = PANEL[PANEL.index('<form method="post" action="einrichtung" id="setup-form">'):]
    form = form[:form.index("</form>")]
    steps = []
    for part in form.split('<fieldset class="setup-step')[1:]:
        head = re.match(r'[^"]*" data-step="(\d)"><legend>([^<]+)</legend>', part)
        steps.append((head[1], head[2], part[head.end():]))
    return steps


class WizardTests(unittest.TestCase):
    def test_six_short_steps_in_order(self):
        steps = wizard_steps()
        self.assertEqual(["1. Kamera auswählen", "2. Zähler beschreiben", "3. Zählerstand ablesen",
                          "4. Ziffern finden", "5. Gaspreis und Kosten", "6. Fertig"], [title for _, title, _ in steps])
        self.assertEqual(list("012345"), [index for index, _, _ in steps])
        for _, title, body in steps:
            self.assertIn('<p class="setup-lead">', body, title)

    def test_the_gas_price_is_visible_without_unfolding(self):
        body = wizard_steps()[4][2]
        for name in ("gas_work_price", "gas_base_price", "gas_state_factor", "calorific_value", "kwh_conversion_factor"):
            self.assertIn(f'name="{name}"', body)
        self.assertNotIn("<details", body)

    def test_every_field_of_the_form_is_still_there_once(self):
        form = "".join(body for _, _, body in wizard_steps())
        for name in ("source_mode", "camera", "meter_kind", "meter_display", "integer_digits", "fraction_digits",
                     "decimals", "fallback_value", "fallback_time", "attempts", "polarity", "interval_minutes",
                     "max_flow", "gas_work_price", "notifications_enabled", "review_minutes", "experiments_enabled"):
            self.assertEqual(1, len(re.findall(rf'name="{name}"', form)), name)

    def test_new_texts_are_translated(self):
        english = i18n.translate_page(PANEL)
        for text in ("1. Choose the camera", "5. Gas price and costs", "Advanced: schedule and corrections",
                     "<summary>Gas price and costs</summary>"):
            self.assertIn(text, english)
        self.assertNotIn("Zähler beschreiben", english)

    def test_the_settings_show_the_price_section_open(self):
        self.assertIn('<details class="help" id="gas-price-settings" open>\n<summary>Gaspreis und Kosten</summary>', PANEL)


class CameraHealthTests(unittest.TestCase):
    def diagnose(self, device, language="de"):
        return camera_diagnosis.diagnose(None, None, None, "", NOW, language, device=device)

    def test_weak_wifi_and_brownout_are_problems(self):
        result = self.diagnose({"signal": "-82", "reason": "Brownout Reset"})
        self.assertIn("wifi_weak", result["problems"])
        self.assertIn("restart_power", result["problems"])
        self.assertTrue(any("-82 dBm" in hint for hint in result["hints"]))
        self.assertTrue(any("Netzteil" in hint for hint in result["hints"]))

    def test_good_values_are_only_notes(self):
        result = self.diagnose({"signal": "-58.0", "reason": "Power On Reset"})
        self.assertNotIn("wifi_weak", result["problems"])
        self.assertNotIn("restart_power", result["problems"])
        self.assertTrue(any("-58 dBm (gut)" in hint for hint in result["hints"]))
        self.assertTrue(any("Einschalten (normal)" in hint for hint in result["hints"]))
        self.assertTrue(any("power-on (normal)" in hint for hint in self.diagnose({"reason": "Power On"}, "en")["hints"]))

    def test_missing_values_leave_no_line(self):
        for device in (None, {}, {"signal": "unavailable", "reason": "unknown"}):
            hints = self.diagnose(device)["hints"]
            self.assertFalse(any("WLAN" in hint or "Neustart" in hint for hint in hints), device)

    def test_a_crash_names_the_reason(self):
        result = self.diagnose({"reason": "Task WDT"})
        self.assertIn("restart_crash", result["problems"])

    def test_values_come_from_the_camera_device(self):
        calls = []

        def post(url, token, payload):
            calls.append(payload["template"])
            return json.dumps({"signal": "-61", "reason": "Software Reset"}).encode()

        run.CAMERA_HEALTH_CACHE.clear()
        self.assertEqual({"signal": "-61", "reason": "Software Reset"},
                         run.camera_health("camera.zaehler", "t", post=post, now=lambda: 0))
        self.assertIn("device_id('camera.zaehler')", calls[0])
        run.camera_health("camera.zaehler", "t", post=post, now=lambda: 30)
        self.assertEqual(1, len(calls))
        self.assertEqual({}, run.camera_health("camera.x'); drop", "t", post=post))

    def test_no_answer_gives_no_values(self):
        def post(url, token, payload):
            raise OSError("offline")

        run.CAMERA_HEALTH_CACHE.clear()
        self.assertEqual({}, run.camera_health("camera.zaehler", "t", post=post))


if __name__ == "__main__":
    unittest.main()


class WheelShadowTests(unittest.TestCase):
    def setUp(self):
        import numpy
        self.numpy = numpy

    def logits(self, positions):
        values = self.numpy.full((len(positions), 100), -8.0)
        for index, position in enumerate(positions):
            values[index, position] = 8.0
        return values

    def read(self, positions):
        import wheel_shadow
        from PIL import Image
        register = Image.new("RGB", (40 * len(positions), 60), "white")
        boxes = [(40 * index, 0, 40 * index + 40, 60) for index in range(len(positions))]
        seen = []

        def run(cells):
            seen.append(cells.shape)
            return self.logits(positions)

        return wheel_shadow.read(register, boxes, run=run), seen

    def test_rollers_at_rest_give_their_digits(self):
        result, seen = self.read([10, 0, 60, 30, 80, 25])
        self.assertEqual("106382", result["reading"])
        self.assertAlmostEqual(2.5, result["last_position"], delta=.11)
        self.assertEqual([(6, 1, 48, 32)], seen)
        self.assertGreater(result["confidence"], .9)

    def test_a_roller_carried_along_keeps_the_lower_digit(self):
        # Letzte Rolle bei 9,6: die vorletzte ist schon 0,6 Stellen weiter gedreht (zwischen 4 und 5).
        result, _ = self.read([10, 46, 96])
        self.assertEqual("149", result["reading"])
        self.assertAlmostEqual(9.6, result["last_position"], delta=.11)

    def test_without_the_model_the_reader_says_so(self):
        import wheel_shadow
        from PIL import Image
        wheel_shadow._state.update(session=None, failed=None)
        original = wheel_shadow.MODEL
        wheel_shadow.MODEL = Path("/nicht/vorhanden.onnx")
        try:
            result = wheel_shadow.read(Image.new("RGB", (80, 60)), [(0, 0, 40, 60), (40, 0, 80, 60)])
        finally:
            wheel_shadow.MODEL = original
            wheel_shadow._state.update(session=None, failed=None)
        self.assertIn(result.get("unavailable"), ("no_model", "no_runtime"))

    def test_the_reader_is_an_experiment_of_its_own(self):
        import experiments
        import shadow_log
        self.assertIn("wheel_reader", experiments.EXPERIMENTS)
        self.assertIn("wheel_reader", shadow_log.FUNCTIONS)
        self.assertFalse(experiments.shadow_active({"experiments_enabled": True, "experiments": {}}, "wheel_reader"))
        self.assertTrue(experiments.shadow_active({"experiments_enabled": True,
                                                   "experiments": {"wheel_reader": True}}, "wheel_reader"))
        dockerfile = (APP / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("wheel_shadow.py", dockerfile)
        self.assertIn("37912f885b061a7b12298872fbdfa1b73ca0664363b293a55617b1d3680a98ac", dockerfile)
        self.assertIn("Apache License 2.0", (APP.parent / "SOURCES.md").read_text(encoding="utf-8"))
