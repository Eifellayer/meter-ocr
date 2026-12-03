"""0.5.62: optional pulse counter (reed contact) next to the camera."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import pulses  # noqa: E402
import run  # noqa: E402

ENTITY = "sensor.gaszaehler_impulse_gesamt"


def fetcher(count, unit="Imp"):
    def fetch(url, token, timeout=5):
        return json.dumps({"state": str(count), "attributes": {"unit_of_measurement": unit}}).encode()
    return fetch


class PulseLogicTests(unittest.TestCase):
    def test_first_reading_only_sets_the_anchor(self):
        state, verdict = pulses.on_reading(None, ENTITY, 10638.00, 120, "Imp", 1.0, "0.01")
        self.assertIsNone(verdict)
        self.assertEqual((10638.0, 120), (state["anchor_value"], state["anchor_count"]))

    def test_a_reading_that_fits_the_pulses_is_confirmed(self):
        state, _ = pulses.on_reading(None, ENTITY, 10638.00, 120, "Imp", 1.0, "0.01")
        state, verdict = pulses.on_reading(state, ENTITY, 10638.25, 145, "Imp", 2.0, "0.01")
        self.assertTrue(verdict["agrees"])
        self.assertEqual("Der Impulszähler bestätigt den Stand.", pulses.verdict_text(verdict))

    def test_a_misread_is_reported_with_the_expected_reading(self):
        state, _ = pulses.on_reading(None, ENTITY, 10638.00, 120, "Imp", 1.0, "0.01")
        _, verdict = pulses.on_reading(state, ENTITY, 10688.25, 145, "Imp", 2.0, "0.01")
        self.assertFalse(verdict["agrees"])
        self.assertIn("10638,250 m³", pulses.verdict_text(verdict))

    def test_the_pulse_value_is_learned_from_the_readings(self):
        state, reading, count = None, 10638.0, 0
        for step in range(4):
            state, _ = pulses.on_reading(state, ENTITY, reading, count, "Imp", step, "auto")
            reading, count = reading + 0.1, count + 10
        self.assertEqual(0.01, state["learned"])

    def test_a_restarted_counter_sets_a_new_anchor(self):
        state, _ = pulses.on_reading(None, ENTITY, 10638.00, 500, "Imp", 1.0, "0.01")
        state, verdict = pulses.on_reading(state, ENTITY, 10638.10, 3, "Imp", 2.0, "0.01")
        self.assertIsNone(verdict)
        self.assertEqual(3, state["anchor_count"])

    def test_a_counter_in_cubic_metres_needs_no_pulse_value(self):
        state, _ = pulses.on_reading(None, ENTITY, 10638.00, 2.5, "m³", 1.0, "auto")
        _, verdict = pulses.on_reading(state, ENTITY, 10638.30, 2.8, "m³", 2.0, "auto")
        self.assertTrue(verdict["agrees"])

    def test_the_live_reading_never_steps_back(self):
        state, _ = pulses.on_reading(None, ENTITY, 10638.00, 100, "Imp", 1.0, "0.01")
        state["published"] = 10638.05
        self.assertEqual(10638.05, pulses.live_reading(state, 102, "Imp", "0.01"))
        self.assertEqual(10638.1, pulses.live_reading(state, 110, "Imp", "0.01"))

    def test_settings_are_checked(self):
        self.assertEqual({"entity": "", "value": "auto"}, pulses.validated_settings("", ""))
        self.assertEqual("0.01", pulses.validated_settings(ENTITY, "0,01")["value"])
        with self.assertRaises(ValueError):
            pulses.validated_settings("light.flur", "auto")


class PulseIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.settings = Path(self.folder.name) / "impulszaehler.json"
        self.settings.write_text(json.dumps({"entity": ENTITY, "value": "0.01"}), encoding="utf-8")

    def tearDown(self):
        self.folder.cleanup()

    def latest(self, reading):
        return {"reading": reading, "decimals": 2, "integer_digits": 5}

    def test_checks_carry_the_verdict_into_the_detail(self):
        history = {}
        self.assertEqual("", run.pulse_check(history, self.latest("10638.00"), "t", 1.0,
                                             fetch=fetcher(100), settings_path=self.settings))
        note = run.pulse_check(history, self.latest("10638.20"), "t", 2.0,
                               fetch=fetcher(120), settings_path=self.settings)
        self.assertEqual("Der Impulszähler bestätigt den Stand.", note)
        self.assertEqual(10638.2, history["pulse_counter"]["anchor_value"])

    def test_without_a_counter_nothing_happens(self):
        self.settings.write_text(json.dumps({"entity": "", "value": "auto"}), encoding="utf-8")
        history = {"pulse_counter": {"entity": ENTITY}}
        self.assertEqual("", run.pulse_check(history, self.latest("10638.00"), "t", 1.0,
                                             fetch=fetcher(100), settings_path=self.settings))
        self.assertNotIn("pulse_counter", history)

    def test_the_live_sensor_is_carried_forward(self):
        history = {}
        run.pulse_check(history, self.latest("10638.00"), "t", 1.0, fetch=fetcher(100), settings_path=self.settings)
        sent = []
        original = run.publish_state
        run.publish_state = lambda url, payload, token: sent.append((url, payload))
        try:
            self.assertTrue(run.publish_pulse_reading(history, "t", fetch=fetcher(107), settings_path=self.settings))
        finally:
            run.publish_state = original
        url, payload = sent[0]
        self.assertTrue(url.endswith("_zaehlerstand_live"))
        self.assertEqual("10638.070", payload["state"])
        self.assertEqual("total_increasing", payload["attributes"]["state_class"])


class FirmwareTests(unittest.TestCase):
    def test_the_camera_firmware_offers_a_pulse_counter(self):
        package = (APP.parent / "esphome" / "common" / "impulszaehler.yaml").read_text(encoding="utf-8")
        self.assertIn("platform: pulse_meter", package)
        self.assertIn("${impuls_pin}", package)
        self.assertIn("pullup: true", package)
        for board in ("esp32-s3-cam.yaml", "esp32-cam.yaml", "xiao-esp32s3-sense.yaml", "waveshare-esp32s3-eth.yaml"):
            self.assertIn("# impulse: !include common/impulszaehler.yaml",
                          (APP.parent / "esphome" / board).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
