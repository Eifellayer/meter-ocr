"""0.5.64: Impulse eines Stromzählers (Lichtsensor an der LED) und Zählerart."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import auto_rules  # noqa: E402
import pulses  # noqa: E402
import run  # noqa: E402
from settings import DEFAULTS  # noqa: E402

ENTITY = "sensor.stromzaehler_impulse_gesamt"


def fetcher(count, unit="Imp"):
    def fetch(url, token, timeout=5):
        return json.dumps({"state": str(count), "attributes": {"unit_of_measurement": unit}}).encode()
    return fetch


class MeterKindTests(unittest.TestCase):
    def test_the_meter_kind_defaults_to_gas(self):
        self.assertEqual("gas", auto_rules.default_rules(DEFAULTS)["meter_kind"])
        self.assertEqual(("kWh", "energy"), auto_rules.METER_KINDS["electricity"])

    def test_an_unknown_meter_kind_falls_back_to_gas(self):
        rules = auto_rules.default_rules(DEFAULTS)
        self.assertEqual("gas", auto_rules.stored_rules({**rules, "meter_kind": "oel"}, DEFAULTS)["meter_kind"])
        self.assertEqual("electricity",
                         auto_rules.stored_rules({**rules, "meter_kind": "electricity"}, DEFAULTS)["meter_kind"])


class ElectricityPulseTests(unittest.TestCase):
    def test_led_pulse_values_are_learned(self):
        # 5000 Imp./kWh: 0,0002 kWh je Blitz.
        state, reading, count = None, 38750.0, 0
        for _ in range(4):
            state, _ = pulses.on_reading(state, ENTITY, round(reading, 3), count, "Imp", 1.0, "auto", step=0.1)
            reading += 0.5
            count += 2500
        self.assertEqual(0.0002, state["learned"])

    def test_a_reading_with_one_decimal_may_lag_a_tenth(self):
        state, _ = pulses.on_reading(None, ENTITY, 38750.0, 0, "Imp", 1.0, "0.0002", step=0.1)
        _, verdict = pulses.on_reading(state, ENTITY, 38750.4, 2490, "Imp", 2.0, "0.0002", step=0.1)
        self.assertTrue(verdict["agrees"])
        _, verdict = pulses.on_reading(state, ENTITY, 38751.0, 2490, "Imp", 2.0, "0.0002", step=0.1)
        self.assertFalse(verdict["agrees"])

    def test_the_verdict_names_the_unit(self):
        verdict = {"expected": 38750.5, "difference": 0.5, "agrees": False}
        self.assertIn("38750,500 kWh", pulses.verdict_text(verdict, "kWh"))

    def test_the_live_sensor_reports_kwh(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        settings = Path(folder.name) / "impulszaehler.json"
        settings.write_text(json.dumps({"entity": ENTITY, "value": "0.001"}), encoding="utf-8")
        history = {}
        latest = {"reading": "38750.9", "decimals": 1, "integer_digits": 5}
        run.pulse_check(history, latest, "t", 1.0, fetch=fetcher(100), settings_path=settings, kind="electricity")
        sent = []
        original = run.publish_state
        run.publish_state = lambda url, payload, token: sent.append(payload)
        try:
            self.assertTrue(run.publish_pulse_reading(history, "t", fetch=fetcher(350), settings_path=settings,
                                                      kind="electricity"))
        finally:
            run.publish_state = original
        attributes = sent[0]["attributes"]
        self.assertEqual(("kWh", "energy"), (attributes["unit_of_measurement"], attributes["device_class"]))
        self.assertEqual(0.25, round(float(sent[0]["state"]) - history["pulse_counter"]["anchor_value"], 3))

    def test_settings_accept_led_pulse_values(self):
        for value in ("0.0001", "0.0002", "0.0005", "0.002"):
            self.assertEqual(value, pulses.validated_settings(ENTITY, value)["value"])


class FirmwareTests(unittest.TestCase):
    def test_the_filter_can_be_set_for_an_led(self):
        text = (APP.parent / "esphome" / "common" / "impulszaehler.yaml").read_text(encoding="utf-8")
        package = yaml.safe_load(text)
        self.assertEqual({"impuls_filter": "50ms", "impuls_filter_modus": "PULSE", "impuls_invertiert": "true"},
                         package["substitutions"])
        meter = package["sensor"][0]
        self.assertEqual("${impuls_filter}", meter["internal_filter"])
        self.assertEqual("${impuls_filter_modus}", meter["internal_filter_mode"])
        self.assertEqual("${impuls_invertiert}", meter["pin"]["inverted"])
        self.assertIn("impuls_filter_modus: EDGE", text)


if __name__ == "__main__":
    unittest.main()
