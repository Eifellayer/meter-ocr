"""0.7.38: Sensoren wahlweise zusätzlich über MQTT, mit eindeutiger ID.

Die bisherigen Sensoren bleiben unverändert; der neue Weg kommt nur dazu und darf keine
Ablesung aufhalten.
"""

import json
import os
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

import auto_rules
import mqtt_sensors
from settings import DEFAULTS
from test_ingress import IngressFixture

STATE = "http://supervisor/core/api/states/"
TOTAL = {"state": "12.345", "attributes": {
    "friendly_name": "Meter OCR Gas gesamt", "unit_of_measurement": "m³", "device_class": "gas",
    "state_class": "total_increasing", "last_reading": "2026-01-01"}}


class FakeClient:
    def __init__(self):
        self.messages = []

    def publish(self, topic, body, qos=0, retain=False):
        self.messages.append((topic, body, qos, retain))


class MirrorFixture(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = os.path.join(folder.name, "mqtt_sensors.json")
        self.client = FakeClient()
        self.broker = {"host": "core-mosquitto", "port": 1883}
        self.connects = 0
        self.now = 0.0

    def mirror(self, connected=True):
        def make_client(broker, client_id, on_connect):
            self.connects += 1
            self.on_connect = on_connect
            return self.client
        mirror = mqtt_sensors.Mirror(store=self.store, find_broker=lambda token: self.broker,
                                     make_client=make_client, clock=lambda: self.now, version="0.7.38")
        self.made = mirror
        return mirror

    def connect(self, mirror, token="t"):
        """First call starts the connection; the service then reports that it stands."""
        mirror.mirror(STATE + "sensor.rf1_pruefstatus", {"state": "ok", "attributes": {}}, token)
        self.on_connect(True)
        self.client.messages.clear()


class Ankuendigung(unittest.TestCase):
    def test_eindeutige_id_eigener_name_und_geraet(self):
        config = mqtt_sensors.announcement("sensor.rf1_verbrauch_gesamt", TOTAL["attributes"], "0.7.38")
        self.assertEqual("ai_meter_reader_rf1_verbrauch_gesamt", config["unique_id"])
        self.assertEqual("sensor.rf1_verbrauch_gesamt_mqtt", config["default_entity_id"])
        self.assertEqual("Gas gesamt", config["name"])
        self.assertEqual("m³", config["unit_of_measurement"])
        self.assertEqual("gas", config["device_class"])
        self.assertEqual("total_increasing", config["state_class"])
        self.assertEqual(["ai_meter_reader_rf1"], config["device"]["identifiers"])
        self.assertEqual("0.7.38", config["device"]["sw_version"])
        self.assertEqual(config["state_topic"], config["json_attributes_topic"])
        self.assertNotIn("payload_on", config)

    def test_leckverdacht_ist_ein_binaerer_sensor(self):
        config = mqtt_sensors.announcement("binary_sensor.rf1_leckverdacht", {"device_class": "moisture"})
        self.assertEqual(("on", "off"), (config["payload_on"], config["payload_off"]))
        self.assertEqual("homeassistant/binary_sensor/ai_meter_reader_rf1_leckverdacht/config",
                         mqtt_sensors.topics("binary_sensor.rf1_leckverdacht")[0])

    def test_wert_ohne_beschreibende_angaben_und_ohne_wert_als_null(self):
        message = mqtt_sensors.value_message(TOTAL)
        self.assertEqual({"state": "12.345", "attributes": {"last_reading": "2026-01-01"}}, message)
        self.assertIsNone(mqtt_sensors.value_message({"state": "unknown"})["state"])

    def test_kontrollbild_und_fremde_adressen_werden_nicht_gespiegelt(self):
        self.assertEqual("", mqtt_sensors.entity_of(STATE + "sensor.rf1_kontrollbild"))
        self.assertEqual("", mqtt_sensors.entity_of(STATE + "light.blitz"))
        self.assertEqual("", mqtt_sensors.entity_of("http://anderswo/sensor.rf1_x"))
        self.assertEqual("sensor.rf1_pruefstatus", mqtt_sensors.entity_of(STATE + "sensor.rf1_pruefstatus"))


class Spiegelung(MirrorFixture):
    def test_ohne_schalter_geht_nichts_hinaus_und_keine_verbindung(self):
        mirror = self.mirror()
        self.assertFalse(mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t"))
        mirror.set_enabled(False)
        self.assertFalse(mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t"))
        self.assertEqual(0, self.connects)
        self.assertEqual([], self.client.messages)

    def test_eingeschaltet_ankuendigung_und_wert_bleibend(self):
        mirror = self.mirror()
        mirror.set_enabled(True)
        self.connect(mirror)
        self.assertTrue(mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t"))
        (config_topic, config, qos, retain), (state_topic, state, _, state_retain) = self.client.messages
        self.assertEqual("homeassistant/sensor/ai_meter_reader_rf1_verbrauch_gesamt/config", config_topic)
        self.assertEqual("ai_meter_reader/rf1_verbrauch_gesamt", state_topic)
        self.assertEqual("ai_meter_reader_rf1_verbrauch_gesamt", json.loads(config)["unique_id"])
        self.assertEqual("12.345", json.loads(state)["state"])
        self.assertEqual((1, True, True), (qos, retain, state_retain))
        with open(self.store, encoding="utf-8") as handle:
            self.assertIn("sensor.rf1_verbrauch_gesamt", json.load(handle))

    def test_gleicher_wert_wird_nicht_noch_einmal_gesendet_neuer_schon(self):
        mirror = self.mirror()
        mirror.set_enabled(True)
        self.connect(mirror)
        mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t")
        self.client.messages.clear()
        mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t")
        self.assertEqual([], self.client.messages)
        mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", {**TOTAL, "state": "12.350"}, "t")
        self.assertEqual(["ai_meter_reader/rf1_verbrauch_gesamt"], [m[0] for m in self.client.messages])

    def test_nach_neuer_verbindung_wird_alles_noch_einmal_gesendet(self):
        mirror = self.mirror()
        mirror.set_enabled(True)
        self.connect(mirror)
        mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t")
        self.client.messages.clear()
        self.on_connect(True)
        mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t")
        self.assertEqual(2, len(self.client.messages))

    def test_ausschalten_entfernt_die_zusaetzlichen_sensoren_auch_nach_neustart(self):
        mirror = self.mirror()
        mirror.set_enabled(True)
        self.connect(mirror)
        mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t")
        # Neustart der App, der Schalter steht inzwischen auf aus.
        self.client = FakeClient()
        restarted = self.mirror()
        restarted.set_enabled(False)
        restarted.mirror(STATE + "sensor.rf1_pruefstatus", {"state": "ok", "attributes": {}}, "t")
        self.on_connect(True)
        restarted.mirror(STATE + "sensor.rf1_pruefstatus", {"state": "ok", "attributes": {}}, "t")
        removed = {topic: body for topic, body, _, _ in self.client.messages}
        self.assertEqual("", removed["homeassistant/sensor/ai_meter_reader_rf1_verbrauch_gesamt/config"])
        self.assertEqual(0, restarted.status()["sensors"])
        with open(self.store, encoding="utf-8") as handle:
            self.assertEqual([], json.load(handle))

    def test_ohne_mqtt_dienst_bleibt_alles_wie_bisher_und_es_wird_selten_gefragt(self):
        self.broker = None
        mirror = self.mirror()
        mirror.set_enabled(True)
        asked = []
        mirror._find_broker = lambda token: asked.append(token)
        for _ in range(3):
            self.assertFalse(mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t"))
        self.assertEqual(1, len(asked))
        self.now = mqtt_sensors.RETRY_SECONDS + 1
        mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t")
        self.assertEqual(2, len(asked))

    def test_fehler_halten_keine_ablesung_auf(self):
        mirror = self.mirror()
        mirror.set_enabled(True)
        self.connect(mirror)
        self.client.publish = lambda *args, **kwargs: (_ for _ in ()).throw(OSError("weg"))
        self.assertFalse(mirror.mirror(STATE + "sensor.rf1_verbrauch_gesamt", TOTAL, "t"))


class EinbauInDieApp(unittest.TestCase):
    def test_jeder_sensorwert_geht_auch_an_die_spiegelung_und_weiter_direkt(self):
        import run
        seen = []

        class Answer:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        url = STATE + "sensor.rf1_test_0738"
        with patch.object(run.mqtt_sensors.MIRROR, "mirror", lambda *args: seen.append(args)), \
                patch.object(run, "open_core", lambda request, timeout=0: Answer()):
            self.assertTrue(run.publish_state(url, TOTAL, "t"))
        self.assertEqual([(url, TOTAL, "t")], seen)

    def test_schalter_ist_aus_bis_er_eingeschaltet_wird(self):
        self.assertFalse(auto_rules.default_rules(DEFAULTS)["mqtt_sensors_enabled"])

    def test_app_fragt_den_mqtt_dienst_nur_als_wunsch_an(self):
        import yaml
        from pathlib import Path
        app = Path(__file__).resolve().parents[1]
        config = yaml.safe_load((app / "config.yaml").read_text(encoding="utf-8"))
        self.assertEqual(["mqtt:want"], config["services"])
        docker = (app / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("python3-paho-mqtt", docker)
        self.assertIn("mqtt_sensors.py", docker)


class SchalterAufDerSeite(IngressFixture):
    def test_schalter_steht_in_den_einstellungen_und_ist_aus(self):
        self.skip_setup()
        page, _ = self.request("/?ui=settings")
        self.assertIn('name="mqtt_sensors_enabled" value="1" >', page)
        self.assertIn("Sensoren zusätzlich über MQTT anlegen", page)
        english, _ = self.request("/?ui=settings", accept="en")
        self.assertIn("Also create the sensors over MQTT", english)


if __name__ == "__main__":
    unittest.main()
