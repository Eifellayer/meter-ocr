"""0.7.38: optional second way to Home Assistant, sensors over MQTT with a unique ID.

The app writes its sensors straight into Home Assistant. Sensors made that way have no unique
ID, so they cannot be renamed or assigned to an area there. With the switch on, every sensor is
announced a second time over the MQTT service (discovery), with a unique ID and one device per
meter. The direct sensors stay exactly as they are; this way only adds to them and never holds
a reading back: every error here is swallowed and reported once.
"""
import json
import os
from threading import Lock
from urllib.error import HTTPError
from urllib.request import Request

from app_channel import APP_NAME, DATA_ROOT, LABEL_SUFFIX, NAMESPACE
from transport import open_core

SERVICE_URL = "http://supervisor/services/mqtt"
STATE_URL_PREFIX = "http://supervisor/core/api/states/"
DISCOVERY_PREFIX = "homeassistant"
TOPIC_ROOT = "ai_meter_reader"
ID_SUFFIX = "_mqtt"
DOMAINS = ("sensor", "binary_sensor")
# The picture sensor carries a whole image in its attributes; a second copy would only fill
# the database of Home Assistant.
SKIPPED = (f"sensor.{NAMESPACE}_kontrollbild",)
# These attributes describe the sensor and belong to its announcement, not to every value.
DESCRIBING = ("unit_of_measurement", "device_class", "state_class", "icon")
NO_VALUE = ("unknown", "unavailable", "")
STORE = os.path.join(DATA_ROOT, "mqtt_sensors.json")
RETRY_SECONDS = 300


def entity_of(url):
    """Entity behind a state address of Home Assistant, or '' when this way does not mirror it."""
    if not isinstance(url, str) or not url.startswith(STATE_URL_PREFIX):
        return ""
    entity = url[len(STATE_URL_PREFIX):]
    domain, _, name = entity.partition(".")
    if domain not in DOMAINS or not name or entity in SKIPPED:
        return ""
    return entity


def topics(entity):
    """(announcement topic, value topic) of one sensor."""
    domain, _, name = entity.partition(".")
    return f"{DISCOVERY_PREFIX}/{domain}/{TOPIC_ROOT}_{name}/config", f"{TOPIC_ROOT}/{name}"


def announcement(entity, attributes, version=""):
    """Discovery message for one sensor: unique ID, own entity name and the device of the meter."""
    domain, _, name = entity.partition(".")
    _config_topic, state_topic = topics(entity)
    label = str(attributes.get("friendly_name") or name)
    if LABEL_SUFFIX and label.endswith(LABEL_SUFFIX):
        label = label[:-len(LABEL_SUFFIX)]
    if label.startswith("Meter OCR "):
        label = label[len("Meter OCR "):]
    device = {"identifiers": [f"{TOPIC_ROOT}_{NAMESPACE}"], "name": APP_NAME + LABEL_SUFFIX,
              "manufacturer": APP_NAME}
    if version:
        device["sw_version"] = version
    config = {
        "name": label,
        "unique_id": f"{TOPIC_ROOT}_{name}",
        "default_entity_id": f"{entity}{ID_SUFFIX}",
        "state_topic": state_topic,
        "value_template": "{{ value_json.state }}",
        "json_attributes_topic": state_topic,
        "json_attributes_template": "{{ value_json.attributes | tojson }}",
        "device": device,
    }
    if domain == "binary_sensor":
        config["payload_on"], config["payload_off"] = "on", "off"
    for key in DESCRIBING:
        if attributes.get(key) not in (None, ""):
            config[key] = attributes[key]
    return config


def value_message(payload):
    """Value and remaining attributes of one state as the JSON the announcement expects."""
    attributes = payload.get("attributes") if isinstance(payload.get("attributes"), dict) else {}
    state = payload.get("state")
    return {"state": None if state is None or str(state) in NO_VALUE else state,
            "attributes": {key: value for key, value in attributes.items()
                           if key != "friendly_name" and key not in DESCRIBING}}


def broker_from_supervisor(token):
    """Access data of the MQTT service, or None when Home Assistant offers none."""
    request = Request(SERVICE_URL, headers={"Authorization": f"Bearer {token}"})
    try:
        with open_core(request, timeout=5) as response:
            data = json.loads(response.read()).get("data")
    except HTTPError:
        return None
    return data if isinstance(data, dict) and data.get("host") else None


def paho_client(broker, client_id, on_connect):
    """Connected-in-the-background client of the paho library (1.x and 2.x)."""
    import paho.mqtt.client as mqtt  # only needed with the switch on

    if hasattr(mqtt, "CallbackAPIVersion"):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, client_id=client_id)
    else:
        client = mqtt.Client(client_id=client_id)
    if broker.get("username"):
        client.username_pw_set(broker["username"], broker.get("password") or None)
    if broker.get("ssl"):
        client.tls_set()
    client.on_connect = lambda _client, _userdata, _flags, code, *_more: on_connect(code == 0)
    client.connect_async(broker["host"], int(broker.get("port") or 1883), keepalive=60)
    client.loop_start()
    return client


class Mirror:
    """Mirrors the sensors of one meter to MQTT while the switch is on."""

    def __init__(self, store=STORE, find_broker=broker_from_supervisor, make_client=paho_client,
                 clock=None, version=""):
        import time
        self._store, self._find_broker, self._make_client = store, find_broker, make_client
        self._clock = clock or time.monotonic
        self._version = version
        self._lock = Lock()
        self._enabled = None  # unknown until the settings are read
        self._client = None
        self._connected = False
        self._retry_at = 0.0
        self._sent = {}  # topic -> last body
        self._said = set()
        self._announced = self._load()

    # -- memory of what was announced, so switching off also works after a restart ----------
    def _load(self):
        try:
            with open(self._store, encoding="utf-8") as handle:
                saved = json.load(handle)
        except (OSError, ValueError):
            return set()
        return {item for item in saved if isinstance(item, str)} if isinstance(saved, list) else set()

    def _save(self):
        try:
            temporary = f"{self._store}.tmp"
            with open(temporary, "w", encoding="utf-8") as handle:
                json.dump(sorted(self._announced), handle)
            os.replace(temporary, self._store)
        except OSError as error:
            self._say(f"MQTT-Sensoren: Merkliste nicht gespeichert ({type(error).__name__})")

    def _say(self, text):
        if text not in self._said:
            self._said.add(text)
            print(text)

    # -- connection -------------------------------------------------------------------------
    def _on_connect(self, ok):
        with self._lock:
            self._connected = ok
            # The service may have lost everything (restart without memory): send all again.
            self._sent.clear()
        if ok:
            self._said.discard("MQTT-Sensoren: Anmeldung am MQTT-Dienst abgelehnt")
        else:
            self._say("MQTT-Sensoren: Anmeldung am MQTT-Dienst abgelehnt")

    def _ready(self, token):
        """True when messages can be sent; starts the connection when needed. Lock held."""
        if self._client is not None:
            return self._connected
        now = self._clock()
        if now < self._retry_at:
            return False
        self._retry_at = now + RETRY_SECONDS
        try:
            broker = self._find_broker(token)
            if broker is None:
                self._say("MQTT-Sensoren: Home Assistant bietet keinen MQTT-Dienst an – "
                          "die Sensoren bleiben wie bisher")
                return False
            self._client = self._make_client(broker, f"{TOPIC_ROOT}_{NAMESPACE}", self._on_connect)
        except Exception as error:  # noqa: BLE001 - this way must never disturb the readings
            self._say(f"MQTT-Sensoren: keine Verbindung ({type(error).__name__})")
            return False
        return self._connected

    def _send(self, topic, body):
        if self._sent.get(topic) == body:
            return
        self._client.publish(topic, body, qos=1, retain=True)
        self._sent[topic] = body

    def _withdraw(self):
        """Take all announced sensors back out of Home Assistant. Lock held, connection ready."""
        for entity in sorted(self._announced):
            config_topic, state_topic = topics(entity)
            self._client.publish(config_topic, "", qos=1, retain=True)
            self._client.publish(state_topic, "", qos=1, retain=True)
        self._announced.clear()
        self._sent.clear()
        self._save()
        print("MQTT-Sensoren: ausgeschaltet, die zusätzlichen Sensoren wurden entfernt")

    # -- used by the app --------------------------------------------------------------------
    def set_enabled(self, enabled):
        with self._lock:
            self._enabled = enabled is True

    def status(self):
        with self._lock:
            return {"enabled": self._enabled is True, "connected": self._connected,
                    "sensors": len(self._announced)}

    def mirror(self, url, payload, token):
        """Send one state also over MQTT; True when it went out. Never raises."""
        try:
            return self._mirror(url, payload, token)
        except Exception as error:  # noqa: BLE001 - this way must never disturb the readings
            self._say(f"MQTT-Sensoren: Fehler beim Senden ({type(error).__name__})")
            return False

    def _mirror(self, url, payload, token):
        with self._lock:
            if self._enabled is None or (self._enabled is False and not self._announced):
                return False
            if not self._ready(token):
                return False
            if self._enabled is False:
                self._withdraw()
                return False
            entity = entity_of(url)
            if not entity or not isinstance(payload, dict):
                return False
            attributes = payload.get("attributes") if isinstance(payload.get("attributes"), dict) else {}
            config_topic, state_topic = topics(entity)
            self._send(config_topic, json.dumps(announcement(entity, attributes, self._version),
                                                ensure_ascii=False, sort_keys=True))
            if entity not in self._announced:
                self._announced.add(entity)
                self._save()
                if len(self._announced) == 1:
                    print("MQTT-Sensoren: eingeschaltet, die Sensoren werden zusätzlich mit "
                          "eindeutiger ID angelegt")
            self._send(state_topic, json.dumps(value_message(payload), ensure_ascii=False, sort_keys=True))
            return True


MIRROR = Mirror(version=os.environ.get("BUILD_VERSION", ""))
