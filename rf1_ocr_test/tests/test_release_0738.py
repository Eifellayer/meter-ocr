"""0.7.38: Sensoren wahlweise über MQTT, mit eindeutiger ID.

Eingeschaltet übernimmt der MQTT-Dienst die Sensoren unter ihrem bisherigen Namen. Ein Sensor
hat immer nur einen Besitzer; klappt die Übergabe nicht, gilt wieder der direkte Weg.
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


class FakeHomeAssistant:
    """States of Home Assistant; with the integration it creates what is announced over MQTT."""

    def __init__(self, integration=True, deletable=True):
        self.states = {"sensor.rf1_verbrauch_gesamt", "sensor.rf1_pruefstatus"}
        self.integration, self.deletable = integration, deletable
        self.messages = []
        self.calls = []

    def publish(self, topic, body, qos=0, retain=False):
        self.messages.append((topic, body, qos, retain))
        if topic.endswith("/config"):
            if body == "":
                self.states = {entity for entity in self.states
                               if mqtt_sensors.topics(entity)[0] != topic}
            elif self.integration:
                self.states.add(json.loads(body)["default_entity_id"])

    def core(self, method, entity, token):
        self.calls.append((method, entity))
        if method == "DELETE":
            if not self.deletable:
                return 405
            found = entity in self.states
            self.states.discard(entity)
            return 200 if found else 404
        return 200 if entity in self.states else 404


class BridgeFixture(unittest.TestCase):
    URL = STATE + "sensor.rf1_verbrauch_gesamt"

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = os.path.join(folder.name, "mqtt_sensors.json")
        self.ha = FakeHomeAssistant()
        self.broker = {"host": "core-mosquitto", "port": 1883}
        self.connects = 0
        self.now = 1000.0

    def bridge(self):
        def make_client(broker, client_id, on_connect):
            self.connects += 1
            self.on_connect = on_connect
            return self.ha
        return mqtt_sensors.Bridge(store=self.store, find_broker=lambda token: self.broker,
                                   make_client=make_client, core=self.ha.core,
                                   clock=lambda: self.now, version="0.7.38")

    def connected(self, enabled=True):
        """Bridge with the switch set; the first value starts the connection, then it stands."""
        bridge = self.bridge()
        bridge.set_enabled(enabled)
        bridge.deliver(STATE + "sensor.rf1_anlauf", {"state": "x", "attributes": {}}, "t")
        if self.connects:
            self.on_connect(True)
        self.ha.messages.clear()
        return bridge

    def saved(self):
        with open(self.store, encoding="utf-8") as handle:
            return json.load(handle)


class Ankuendigung(unittest.TestCase):
    def test_eindeutige_id_bisheriger_name_und_geraet(self):
        config = mqtt_sensors.announcement("sensor.rf1_verbrauch_gesamt", TOTAL["attributes"], "0.7.38")
        self.assertEqual("ai_meter_reader_rf1_verbrauch_gesamt", config["unique_id"])
        self.assertEqual("sensor.rf1_verbrauch_gesamt", config["default_entity_id"])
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

    def test_kontrollbild_und_fremde_adressen_bleiben_beim_direkten_weg(self):
        self.assertEqual("", mqtt_sensors.entity_of(STATE + "sensor.rf1_kontrollbild"))
        self.assertEqual("", mqtt_sensors.entity_of(STATE + "light.blitz"))
        self.assertEqual("", mqtt_sensors.entity_of("http://anderswo/sensor.rf1_x"))
        self.assertEqual("sensor.rf1_pruefstatus", mqtt_sensors.entity_of(STATE + "sensor.rf1_pruefstatus"))


class Uebernahme(BridgeFixture):
    def test_ohne_schalter_bleibt_alles_direkt_und_es_gibt_keine_verbindung(self):
        bridge = self.bridge()
        self.assertFalse(bridge.deliver(self.URL, TOTAL, "t"))
        bridge.set_enabled(False)
        self.assertFalse(bridge.deliver(self.URL, TOTAL, "t"))
        self.assertEqual((0, [], []), (self.connects, self.ha.messages, self.ha.calls))

    def test_vor_der_verbindung_wird_nichts_uebergeben(self):
        bridge = self.bridge()
        bridge.set_enabled(True)
        self.assertFalse(bridge.deliver(self.URL, TOTAL, "t"))
        self.assertFalse(bridge.owns(self.URL))
        self.assertEqual([], self.ha.calls)

    def test_uebergabe_entfernt_erst_den_direkten_sensor_und_meldet_dann_an(self):
        bridge = self.connected()
        self.assertTrue(bridge.deliver(self.URL, TOTAL, "t"))
        self.assertEqual([("DELETE", "sensor.rf1_verbrauch_gesamt"), ("GET", "sensor.rf1_verbrauch_gesamt")],
                         self.ha.calls[-2:])
        (config_topic, config, qos, retain), (state_topic, state, _, state_retain) = self.ha.messages
        self.assertEqual("homeassistant/sensor/ai_meter_reader_rf1_verbrauch_gesamt/config", config_topic)
        self.assertEqual("sensor.rf1_verbrauch_gesamt", json.loads(config)["default_entity_id"])
        self.assertEqual("12.345", json.loads(state)["state"])
        self.assertEqual((1, True, True), (qos, retain, state_retain))
        self.assertTrue(bridge.owns(self.URL))
        self.assertIn("sensor.rf1_verbrauch_gesamt", self.saved()["handed"])

    def test_gibt_home_assistant_den_sensor_nicht_frei_bleibt_er_direkt(self):
        self.ha.deletable = False
        bridge = self.connected()
        self.assertFalse(bridge.deliver(self.URL, TOTAL, "t"))
        self.assertFalse(bridge.owns(self.URL))
        self.assertEqual([], self.ha.messages)
        self.assertIn("sensor.rf1_verbrauch_gesamt", self.ha.states)
        # Nicht bei jedem Wert neu versuchen.
        calls = len(self.ha.calls)
        bridge.deliver(self.URL, TOTAL, "t")
        self.assertEqual(calls, len(self.ha.calls))

    def test_gleicher_wert_wird_nicht_noch_einmal_gesendet_neuer_schon(self):
        bridge = self.connected()
        bridge.deliver(self.URL, TOTAL, "t")
        self.ha.messages.clear()
        self.assertTrue(bridge.deliver(self.URL, TOTAL, "t"))
        self.assertEqual([], self.ha.messages)
        bridge.deliver(self.URL, {**TOTAL, "state": "12.350"}, "t")
        self.assertEqual(["ai_meter_reader/rf1_verbrauch_gesamt"], [m[0] for m in self.ha.messages])

    def test_nach_neuer_verbindung_wird_alles_noch_einmal_gesendet(self):
        bridge = self.connected()
        bridge.deliver(self.URL, TOTAL, "t")
        self.ha.messages.clear()
        self.on_connect(True)
        bridge.deliver(self.URL, TOTAL, "t")
        self.assertEqual(2, len(self.ha.messages))

    def test_pruefung_bestaetigt_die_uebergabe(self):
        bridge = self.connected()
        bridge.deliver(self.URL, TOTAL, "t")
        self.now += mqtt_sensors.CHECK_SECONDS + 1
        self.assertTrue(bridge.deliver(self.URL, TOTAL, "t"))
        self.assertEqual(1, bridge.status()["checked"])
        self.assertEqual(["sensor.rf1_verbrauch_gesamt"], self.saved()["verified"])

    def test_zeigt_home_assistant_den_sensor_nicht_wird_alles_zurueckgenommen(self):
        self.ha.integration = False
        bridge = self.connected()
        self.assertTrue(bridge.deliver(self.URL, TOTAL, "t"))
        for _ in range(mqtt_sensors.CHECK_MISSES):
            self.now += mqtt_sensors.CHECK_SECONDS + 1
            bridge.deliver(self.URL, TOTAL, "t")
        self.assertTrue(bridge.status()["failed"])
        self.assertEqual("", self.ha.messages[-2][1])
        self.assertFalse(bridge.owns(self.URL))
        # Kurz warten, bis Home Assistant aufgeräumt hat, dann wieder direkt.
        self.assertTrue(bridge.deliver(self.URL, TOTAL, "t"))
        self.now += mqtt_sensors.HANDBACK_SECONDS + 1
        self.assertFalse(bridge.deliver(self.URL, TOTAL, "t"))
        # Auch nach einem Neustart kein neuer Versuch, erst nach Aus und Ein.
        restarted = self.bridge()
        restarted.set_enabled(True)
        self.assertFalse(restarted.deliver(self.URL, TOTAL, "t"))
        restarted.set_enabled(False)
        restarted.set_enabled(True)
        self.assertFalse(restarted.status()["failed"])

    def test_uebergebener_sensor_wird_nie_direkt_geschrieben_auch_ohne_verbindung(self):
        bridge = self.connected()
        bridge.deliver(self.URL, TOTAL, "t")
        # Neustart der App: Einstellungen noch nicht gelesen, dann Dienst nicht erreichbar.
        self.broker = None
        restarted = self.bridge()
        self.assertTrue(restarted.owns(self.URL))
        self.assertTrue(restarted.deliver(self.URL, TOTAL, "t"))
        restarted.set_enabled(True)
        self.assertTrue(restarted.deliver(self.URL, TOTAL, "t"))
        self.assertFalse(restarted.deliver(STATE + "sensor.rf1_pruefstatus", {"state": "ok"}, "t"))

    def test_ausschalten_gibt_die_sensoren_zurueck_auch_nach_neustart(self):
        bridge = self.connected()
        bridge.deliver(self.URL, TOTAL, "t")
        restarted = self.bridge()
        restarted.set_enabled(False)
        self.ha.messages.clear()
        self.assertTrue(restarted.deliver(self.URL, TOTAL, "t"))
        removed = {topic: body for topic, body, _, _ in self.ha.messages}
        self.assertEqual("", removed["homeassistant/sensor/ai_meter_reader_rf1_verbrauch_gesamt/config"])
        self.assertNotIn("sensor.rf1_verbrauch_gesamt", self.ha.states)
        self.assertFalse(restarted.owns(self.URL))
        self.assertEqual([], self.saved()["handed"])
        self.now += mqtt_sensors.HANDBACK_SECONDS + 1
        self.assertFalse(restarted.deliver(self.URL, TOTAL, "t"))

    def test_ausgeschaltet_und_dienst_weg_geht_es_nach_einer_weile_direkt_weiter(self):
        bridge = self.connected()
        bridge.deliver(self.URL, TOTAL, "t")
        self.broker = None
        restarted = self.bridge()
        restarted.set_enabled(False)
        self.assertTrue(restarted.deliver(self.URL, TOTAL, "t"))
        self.now += mqtt_sensors.OFF_GIVE_UP_SECONDS + 1
        restarted.deliver(self.URL, TOTAL, "t")
        self.now += mqtt_sensors.HANDBACK_SECONDS + 1
        self.assertFalse(restarted.deliver(self.URL, TOTAL, "t"))

    def test_ohne_mqtt_dienst_bleibt_alles_direkt_und_es_wird_selten_gefragt(self):
        self.broker = None
        bridge = self.bridge()
        bridge.set_enabled(True)
        asked = []
        bridge._find_broker = lambda token: asked.append(token)
        for _ in range(3):
            self.assertFalse(bridge.deliver(self.URL, TOTAL, "t"))
        self.assertEqual(1, len(asked))
        self.now += mqtt_sensors.RETRY_SECONDS + 1
        bridge.deliver(self.URL, TOTAL, "t")
        self.assertEqual(2, len(asked))

    def test_fehler_beim_senden_wirft_nichts(self):
        bridge = self.connected()
        bridge.deliver(self.URL, TOTAL, "t")
        self.ha.publish = lambda *args, **kwargs: (_ for _ in ()).throw(OSError("weg"))
        self.assertTrue(bridge.deliver(self.URL, {**TOTAL, "state": "13"}, "t"))


class EinbauInDieApp(unittest.TestCase):
    class Answer:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def test_uebernimmt_mqtt_den_wert_wird_nicht_direkt_geschrieben(self):
        import run
        url = STATE + "sensor.rf1_test_0738"
        written = []
        with patch.object(run.mqtt_sensors.BRIDGE, "deliver", lambda *args: True), \
                patch.object(run, "open_core", lambda request, timeout=0: written.append(request)):
            self.assertTrue(run.publish_state(url, TOTAL, "t"))
        self.assertEqual([], written)
        self.assertNotIn(url, run._last_bodies)

    def test_sonst_geht_der_wert_wie_bisher_direkt(self):
        import run
        url = STATE + "sensor.rf1_test_0738_direkt"
        written = []

        def open_core(request, timeout=0):
            written.append(request.full_url)
            return self.Answer()
        with patch.object(run.mqtt_sensors.BRIDGE, "deliver", lambda *args: False), \
                patch.object(run, "open_core", open_core):
            self.assertTrue(run.publish_state(url, TOTAL, "t"))
        self.assertEqual([url], written)

    def test_verlorene_sensoren_werden_nicht_direkt_wiederhergestellt_wenn_mqtt_sie_hat(self):
        import run
        url = STATE + "sensor.rf1_test_0738_mqtt"
        asked = []
        with run._published_lock:
            saved = dict(run._last_bodies)
            run._last_bodies.clear()
            run._last_bodies[url] = (b"{}", 10.0)
        try:
            with patch.object(run.mqtt_sensors.BRIDGE, "owns", lambda address: True), \
                    patch.object(run, "get_bytes", lambda *args, **kwargs: asked.append(args)):
                self.assertEqual(0, run.restore_lost_states("t", now=20.0))
        finally:
            with run._published_lock:
                run._last_bodies.clear()
                run._last_bodies.update(saved)
        self.assertEqual([], asked)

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
        self.assertIn("Sensoren über MQTT anlegen", page)
        english, _ = self.request("/?ui=settings", accept="en")
        self.assertIn("Create the sensors over MQTT", english)


if __name__ == "__main__":
    unittest.main()
