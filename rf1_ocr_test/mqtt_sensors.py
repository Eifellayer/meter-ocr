"""0.7.38: optional way to Home Assistant over MQTT, so the sensors get a unique ID.

The app writes its sensors straight into Home Assistant. Sensors made that way have no unique
ID, so they cannot be renamed or assigned to an area there. With the switch on, the MQTT service
takes the sensors over under their present names (discovery): each one gets a unique ID and
belongs to one device per meter; statistics go on under the same name.

A sensor has exactly one owner at a time. It is handed over only when the direct sensor could be
removed first, and a handed-over sensor is never written directly again, because a directly
written state can make Home Assistant refuse the MQTT sensor of the same name. If Home Assistant
does not show a handed-over sensor, everything is taken back and the direct way is used again.
"""
import json
import os
import time
from threading import Lock
from urllib.error import HTTPError
from urllib.request import Request

from app_channel import APP_NAME, DATA_ROOT, LABEL_SUFFIX, NAMESPACE
from transport import open_core

SERVICE_URL = "http://supervisor/services/mqtt"
STATE_URL_PREFIX = "http://supervisor/core/api/states/"
DISCOVERY_PREFIX = "homeassistant"
TOPIC_ROOT = "ai_meter_reader"
DOMAINS = ("sensor", "binary_sensor")
# The picture sensor carries a whole image in its attributes and stays on the direct way.
SKIPPED = (f"sensor.{NAMESPACE}_kontrollbild",)
# These attributes describe the sensor and belong to its announcement, not to every value.
DESCRIBING = ("unit_of_measurement", "device_class", "state_class", "icon")
NO_VALUE = ("unknown", "unavailable", "")
STORE = os.path.join(DATA_ROOT, "mqtt_sensors.json")
RETRY_SECONDS = 300
# After a handover Home Assistant is asked whether the sensor is there: this often, this far apart.
CHECK_SECONDS = 60
CHECK_MISSES = 3
# After taking sensors back, the direct way waits until Home Assistant has removed them.
HANDBACK_SECONDS = 15
# Switched off but the service unreachable: after this time the direct way is used again anyway.
OFF_GIVE_UP_SECONDS = 600


def entity_of(url):
    """Entity behind a state address of Home Assistant, or '' when it stays on the direct way."""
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
    """Discovery message for one sensor: unique ID, the present entity name, device of the meter."""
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
        "default_entity_id": entity,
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


def core_state(method, entity, token):
    """Ask Home Assistant for the state of one entity (GET) or remove it (DELETE): HTTP status."""
    request = Request(STATE_URL_PREFIX + entity, method=method,
                      headers={"Authorization": f"Bearer {token}"})
    try:
        with open_core(request, timeout=5) as response:
            return response.status
    except HTTPError as error:
        return error.code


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


class Bridge:
    """Owns the sensors of one meter over MQTT while the switch is on."""

    def __init__(self, store=STORE, find_broker=broker_from_supervisor, make_client=paho_client,
                 core=core_state, clock=None, version=""):
        self._store, self._find_broker, self._make_client = store, find_broker, make_client
        self._core = core
        self._clock = clock or time.monotonic
        self._version = version
        self._lock = Lock()
        self._enabled = None  # unknown until the settings are read
        self._client = None
        self._connected = False
        self._retry_at = 0.0
        self._handover_at = 0.0
        self._handback_until = 0.0
        self._off_since = None
        self._sent = {}  # topic -> last body
        self._said = set()
        self._moving = ""  # entity that is being handed over right now
        self._handed, verified, self._failed = self._load()
        # Sensors handed over shortly before a restart are checked again.
        self._pending = {entity: {"next": 0.0, "misses": 0} for entity in self._handed - verified}
        self._verified = verified & self._handed

    # -- memory, so the owner of every sensor is known after a restart ------------------------
    def _load(self):
        try:
            with open(self._store, encoding="utf-8") as handle:
                saved = json.load(handle)
        except (OSError, ValueError):
            return set(), set(), False
        if not isinstance(saved, dict):
            return set(), set(), False

        def names(key):
            items = saved.get(key)
            return {item for item in items if isinstance(item, str)} if isinstance(items, list) else set()
        return names("handed"), names("verified"), saved.get("failed") is True

    def _save(self):
        try:
            temporary = f"{self._store}.tmp"
            with open(temporary, "w", encoding="utf-8") as handle:
                json.dump({"handed": sorted(self._handed), "verified": sorted(self._verified),
                           "failed": self._failed}, handle)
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
        if not ok:
            self._say("MQTT-Sensoren: Anmeldung am MQTT-Dienst abgelehnt")

    def _start(self, token):
        """True when there is a client (messages wait in it until the service answers). Lock held."""
        if self._client is not None:
            return True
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
        return True

    def _send(self, topic, body):
        if self._sent.get(topic) == body:
            return
        self._client.publish(topic, body, qos=1, retain=True)
        self._sent[topic] = body

    def _take_back(self, reason):
        """Remove all handed-over sensors from Home Assistant; the direct way owns them again."""
        if self._client is not None:
            for entity in sorted(self._handed):
                config_topic, state_topic = topics(entity)
                self._client.publish(config_topic, "", qos=1, retain=True)
                self._client.publish(state_topic, "", qos=1, retain=True)
        self._handed.clear()
        self._verified.clear()
        self._pending.clear()
        self._sent.clear()
        self._handback_until = self._clock() + HANDBACK_SECONDS
        self._save()
        print(f"MQTT-Sensoren: {reason} – die Sensoren werden wieder direkt geschrieben")

    # -- handover and its check -------------------------------------------------------------
    def _hand_over(self, entity, token, now):
        """Remove the direct sensor so MQTT can create one of the same name. True when done."""
        if now < self._handover_at:
            return False
        self._moving = entity
        try:
            removed = self._core("DELETE", entity, token)
            left = self._core("GET", entity, token) if removed in (200, 404) else removed
        except OSError:
            removed = left = 0
        finally:
            self._moving = ""
        if left != 404:
            self._handover_at = now + RETRY_SECONDS
            self._say("MQTT-Sensoren: Home Assistant gibt die bisherigen Sensoren nicht frei "
                      f"(Antwort {left or 'keine'}) – sie bleiben wie bisher")
            return False
        self._handed.add(entity)
        self._pending[entity] = {"next": now + CHECK_SECONDS, "misses": 0}
        self._save()
        if len(self._handed) == 1:
            print("MQTT-Sensoren: eingeschaltet, die Sensoren gehen an den MQTT-Dienst über")
        return True

    def _check(self, token, now):
        """Ask Home Assistant for one freshly handed-over sensor. False when all were taken back."""
        if not self._connected:
            return True
        for entity, watch in self._pending.items():
            if now >= watch["next"]:
                break
        else:
            return True
        watch["next"] = now + CHECK_SECONDS
        try:
            answer = self._core("GET", entity, token)
        except OSError:
            return True
        if answer == 200:
            del self._pending[entity]
            self._verified.add(entity)
            self._save()
        elif answer == 404:
            watch["misses"] += 1
            if watch["misses"] >= CHECK_MISSES:
                self._failed = True
                self._take_back("Home Assistant zeigt die Sensoren über MQTT nicht an "
                                "(ist die Integration MQTT eingerichtet?)")
                return False
        return True

    # -- used by the app --------------------------------------------------------------------
    def set_enabled(self, enabled):
        with self._lock:
            enabled = enabled is True
            if not enabled and self._failed:
                # Switching off and on again starts a new attempt after a failed one.
                self._failed = False
                self._save()
            if enabled != self._enabled:
                self._off_since = None if enabled else self._clock()
            self._enabled = enabled

    def owns(self, url):
        """True while the sensor behind this address must not be written directly."""
        entity = entity_of(url)
        return bool(entity) and (entity in self._handed or entity == self._moving)

    def status(self):
        with self._lock:
            return {"enabled": self._enabled is True, "connected": self._connected,
                    "sensors": len(self._handed), "checked": len(self._verified), "failed": self._failed}

    def deliver(self, url, payload, token):
        """Take one state over MQTT. True: done here, do not write it directly. Never raises."""
        entity = entity_of(url)
        if not entity or not isinstance(payload, dict):
            return False
        with self._lock:
            try:
                return self._deliver(entity, payload, token)
            except Exception as error:  # noqa: BLE001 - this way must never disturb the readings
                self._say(f"MQTT-Sensoren: Fehler beim Senden ({type(error).__name__})")
                # A handed-over sensor stays with MQTT; the next round sends it again.
                return entity in self._handed

    def _deliver(self, entity, payload, token):
        now = self._clock()
        if self._enabled is None:
            return entity in self._handed
        if not self._enabled:
            if self._handed:
                if self._start(token):
                    self._take_back("ausgeschaltet")
                elif self._off_since is not None and now - self._off_since >= OFF_GIVE_UP_SECONDS:
                    self._take_back("ausgeschaltet, MQTT-Dienst nicht erreichbar")
                return True
            return now < self._handback_until
        if self._failed:
            return now < self._handback_until
        if not self._start(token):
            return entity in self._handed
        if entity not in self._handed:
            if not self._connected or now < self._handback_until or not self._hand_over(entity, token, now):
                return False
        attributes = payload.get("attributes") if isinstance(payload.get("attributes"), dict) else {}
        config_topic, state_topic = topics(entity)
        self._send(config_topic, json.dumps(announcement(entity, attributes, self._version),
                                            ensure_ascii=False, sort_keys=True))
        self._send(state_topic, json.dumps(value_message(payload), ensure_ascii=False, sort_keys=True))
        if not self._check(token, now):
            return now < self._handback_until
        return True


BRIDGE = Bridge(version=os.environ.get("BUILD_VERSION", ""))
