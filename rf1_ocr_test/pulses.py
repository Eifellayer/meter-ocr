"""Optional pulse counter (reed contact or pulse sensor) next to the camera (0.5.62).

0.5.64: also for electricity meters, whose LED blinks e.g. 1000 or 10000 times per kWh.

The photo stays the main source of the meter reading. A pulse counter in Home Assistant,
for example the ``pulse_meter`` of the meter camera firmware with a reed contact on the
meter's magnet, adds two things:

* every confirmed reading is checked against the pulses counted since the previous one;
* between two photos the reading is carried forward pulse by pulse in its own sensor.

The counter needs no starting value: every confirmed photo reading sets the anchor
(reading, pulse count). The value of one pulse is set by hand or learned by comparing the
pulses with the readings (0.001, 0.01, 0.1 or 1 m³ per pulse). A counter that restarts
(the ESP rebooted) simply sets a new anchor.
"""

import json
import math
import re
from pathlib import Path

from app_channel import DATA_ROOT

PULSE_SETTINGS = Path(f"{DATA_ROOT}/impulszaehler.json")
ENTITY = re.compile(r"sensor\.[a-z0-9_]+")
# Cubic metres per pulse (gas, water) or kWh per pulse (electricity: 1000 to 10000 imp/kWh).
PULSE_VALUES = (0.0001, 0.0002, 0.0005, 0.001, 0.002, 0.01, 0.1, 1.0)
SETTING_VALUES = ("auto", "0.0001", "0.0002", "0.0005", "0.001", "0.002", "0.01", "0.1", "1")
# Pulses needed between two readings before the ratio counts for learning the pulse value.
LEARN_MIN_PULSES = 5
# A learned ratio may differ this much from the nearest pulse value.
LEARN_TOLERANCE = 0.25
# Consecutive agreeing ratios before a pulse value counts as learned.
LEARN_AGREEING = 3
# Readings are compared with two decimals; the last shown digit may be cut off.
READING_SLACK = 0.011
# A counter that already reports the meter unit needs no pulse value.
M3_UNITS = ("m³", "m3", "kWh", "kwh")


def load_settings(path=PULSE_SETTINGS):
    """The configured counter entity and pulse value ("auto" = learned)."""
    try:
        values = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        values = {}
    entity = str(values.get("entity") or "").strip()
    value = str(values.get("value") or "auto").strip()
    return {"entity": entity if ENTITY.fullmatch(entity) else "",
            "value": value if value in SETTING_VALUES else "auto"}


def validated_settings(entity, value):
    entity = (entity or "").strip()
    value = (value or "auto").strip().replace(",", ".")
    if entity and not ENTITY.fullmatch(entity):
        raise ValueError("Der Impulszähler muss ein Sensor sein, z. B. sensor.gaszaehler_impulse.")
    if value not in SETTING_VALUES:
        raise ValueError("Ungültiger Wert je Impuls.")
    return {"entity": entity, "value": value}


def read_count(entity, token, fetch, timeout=5):
    """(count, unit) of the counter entity, or None when Home Assistant has no number for it."""
    if not entity:
        return None
    try:
        state = json.loads(fetch(f"http://supervisor/core/api/states/{entity}", token, timeout=timeout))
        count = float(state["state"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    if not math.isfinite(count) or count < 0:
        return None
    unit = str((state.get("attributes") or {}).get("unit_of_measurement") or "").strip()
    return count, unit


def pulse_value(state, setting, unit=""):
    """Cubic metres per counted step, or None while the value is still being learned."""
    if unit in M3_UNITS:
        return 1.0  # the counter already reports cubic metres or kWh
    if setting != "auto":
        return float(setting)
    learned = (state or {}).get("learned")
    return float(learned) if learned in PULSE_VALUES else None


def nearest_value(ratio):
    if ratio <= 0:
        return None
    best = min(PULSE_VALUES, key=lambda value: abs(math.log(ratio / value)))
    return best if abs(ratio / best - 1) <= LEARN_TOLERANCE else None


def tolerance(value, step=0.01):
    # 1.5 pulses plus the last shown digit: a reading with one decimal (common on electricity
    # meters) may lag a whole tenth behind the pulses (0.5.64).
    return 1.5 * value + step + READING_SLACK - 0.01


def on_reading(state, entity, reading, count, unit, now, setting, step=0.01):
    """Check a confirmed reading against the pulses and set the new anchor.

    Returns (new_state, verdict). The verdict is None when nothing could be compared, else a
    dict with the expected reading, the difference and whether both agree.
    """
    state = dict(state or {})
    if state.get("entity") != entity:
        state = {"entity": entity}
    verdict = None
    anchor_value, anchor_count = state.get("anchor_value"), state.get("anchor_count")
    if isinstance(anchor_value, (int, float)) and isinstance(anchor_count, (int, float)) and count >= anchor_count:
        pulses = count - anchor_count
        change = reading - anchor_value
        value = pulse_value(state, setting, unit)
        if value is not None:
            expected = anchor_value + pulses * value
            difference = reading - expected
            verdict = {"expected": round(expected, 3), "difference": round(difference, 3),
                       "pulses": round(pulses, 3), "agrees": abs(difference) <= tolerance(value, step)}
        if setting == "auto" and unit not in M3_UNITS and pulses >= LEARN_MIN_PULSES and change > 0:
            candidate = nearest_value(change / pulses)
            ratios = [*state.get("candidates", []), candidate][-LEARN_AGREEING:]
            state["candidates"] = ratios
            if (candidate is not None and len(ratios) == LEARN_AGREEING
                    and all(item == candidate for item in ratios)):
                state["learned"] = candidate
    state.update(anchor_value=round(reading, 3), anchor_count=count, anchor_time=now)
    if verdict is not None:
        state["last_check"] = {**verdict, "time": now}
    return state, verdict


def live_reading(state, count, unit, setting):
    """The reading carried forward from the last anchor, or None."""
    state = state or {}
    anchor_value, anchor_count = state.get("anchor_value"), state.get("anchor_count")
    value = pulse_value(state, setting, unit)
    if (value is None or not isinstance(anchor_value, (int, float))
            or not isinstance(anchor_count, (int, float)) or count < anchor_count):
        return None
    live = anchor_value + (count - anchor_count) * value
    # The published reading never steps back: a statistic would read that as a meter reset.
    return round(max(live, state.get("published") or 0.0, anchor_value), 3)


def verdict_text(verdict, unit="m³"):
    if verdict is None:
        return ""
    if verdict["agrees"]:
        return "Der Impulszähler bestätigt den Stand."
    return (f"Der Impulszähler erwartet {verdict['expected']:.3f} {unit} "
            f"({verdict['difference']:+.3f} Abweichung).").replace(".", ",", 2)
