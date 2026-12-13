"""Leckwarnung für Wasserzähler (0.7.25).

Zwei Muster werden aus dem litergenauen Verbrauch erkannt:

* Dauerverbrauch: In 24 Stunden gab es keine einzige Stunde, in der der Zähler stillstand.
  Typisch für einen tropfenden Hahn, eine nachlaufende Toilettenspülung oder ein undichtes
  Ventil. In einem normalen Haushalt steht der Zähler nachts mindestens eine Stunde still.
* Hoher Dauerdurchfluss: Zwei Stunden lang läuft ohne Pause viel Wasser (im Mittel mindestens
  ``FLOW_LPH`` Liter pro Stunde). Typisch für einen geplatzten Schlauch oder Rohrbruch, aber
  auch für Gartenbewässerung; die Meldung sagt das dazu.

Gearbeitet wird nur mit Werten, die die App ohnehin gebucht hat. Fehlen Ablesungen (Lücke über
``MAX_GAP_SECONDS``), wird kein Dauerdurchfluss gemeldet, weil eine Pause in der Lücke liegen
könnte. Ein Stillstand über eine Lücke hinweg zählt dagegen: Steht der Zähler vor und nach der
Lücke auf demselben Liter, ist in der Zeit kein Wasser gelaufen.
"""

DAY_SECONDS = 24 * 60 * 60
QUIET_SECONDS = 60 * 60          # Eine Stunde ohne Verbrauch beweist: keine Dauerleckage.
KEEP_SECONDS = 26 * 60 * 60
MAX_SAMPLES = 400
FLOW_SECONDS = 2 * 60 * 60
FLOW_LPH = 300
FLOW_PAUSE_SECONDS = 20 * 60     # So lange Stillstand unterbricht einen Dauerdurchfluss.
MAX_GAP_SECONDS = 30 * 60

DRIP = "dauerverbrauch"
FLOW = "dauerdurchfluss"
TITLES = {
    DRIP: "Wasser läuft seit 24 Stunden ununterbrochen",
    FLOW: "Seit zwei Stunden läuft ohne Pause viel Wasser",
}


def _empty(now):
    return {"since": now, "last_quiet": now, "samples": [], "alert": None, "alert_since": None}


def _thin(samples):
    """Hält die Liste klein: bei zu vielen Werten jeden zweiten der älteren Hälfte weglassen."""
    if len(samples) <= MAX_SAMPLES:
        return samples
    half = len(samples) // 2
    return samples[:half:2] + samples[half:]


def _quiet_until(samples, length):
    """Ende des letzten Stillstands von mindestens ``length`` Sekunden, sonst None."""
    end = None
    start = 0
    for index in range(1, len(samples) + 1):
        if index == len(samples) or samples[index][1] != samples[start][1]:
            last = samples[index - 1]
            if last[0] - samples[start][0] >= length:
                end = last[0]
            start = index
    return end


def _flowing(samples, now):
    """Mittlerer Durchfluss in L/h, wenn die letzten zwei Stunden ohne Pause Wasser lief."""
    window = [sample for sample in samples if sample[0] >= now - FLOW_SECONDS]
    before = [sample for sample in samples if sample[0] < now - FLOW_SECONDS]
    if not before or not window:
        return None
    points = [before[-1]] + window
    if now - points[-1][0] > MAX_GAP_SECONDS:
        return None
    for earlier, later in zip(points, points[1:]):
        if later[0] - earlier[0] > MAX_GAP_SECONDS:
            return None
    if _quiet_until(points, FLOW_PAUSE_SECONDS) is not None:
        return None
    hours = (points[-1][0] - points[0][0]) / 3600
    if hours <= 0:
        return None
    rate = (points[-1][1] - points[0][1]) / hours
    return rate if rate >= FLOW_LPH else None


def update(state, litres, now):
    """Neuen Verbrauch eintragen. Gibt ``(state, event)`` zurück.

    ``litres`` ist der gebuchte Gesamtverbrauch in Litern (oder None, dann bleibt alles, wie es
    ist). ``event`` ist ``("start", alert)``, wenn eine Warnung neu beginnt, ``("end", alert)``,
    wenn sie endet, sonst None.
    """
    known = state if isinstance(state, dict) and isinstance(state.get("samples"), list) else _empty(now)
    if type(litres) is not int:
        return known, None
    samples = [list(sample) for sample in known["samples"]
               if isinstance(sample, (list, tuple)) and len(sample) == 2]
    if samples and (litres < samples[-1][1] or now < samples[-1][0]):
        # Der Stand wurde zurückgenommen (Lesefehler korrigiert): neu anfangen, ohne Warnung zu
        # verlieren oder zu erfinden.
        samples = []
    if len(samples) >= 2 and samples[-1][1] == litres and samples[-2][1] == litres:
        samples[-1][0] = now            # Stillstand: nur das Ende der Ruhezeit verschieben.
    else:
        samples.append([now, litres])
    samples = _thin([sample for sample in samples if sample[0] >= now - KEEP_SECONDS])

    result = {**known, "samples": samples}
    quiet = _quiet_until(samples, QUIET_SECONDS)
    if quiet is not None and quiet > result.get("last_quiet", 0):
        result["last_quiet"] = quiet
    used = samples[-1][1] - next((sample[1] for sample in samples if sample[0] >= now - DAY_SECONDS),
                                 samples[-1][1])
    result["day_litres"] = used

    alert = result.get("alert")
    flow = _flowing(samples, now)
    result["flow_lph"] = round(flow) if flow is not None else None
    drip = (now - result.get("since", now) >= DAY_SECONDS
            and now - result.get("last_quiet", now) >= DAY_SECONDS and used > 0)
    wanted = FLOW if flow is not None else DRIP if drip else None
    if alert == FLOW and wanted is None:
        since = result.get("alert_since") or now
        if _quiet_until([sample for sample in samples if sample[0] >= since], FLOW_PAUSE_SECONDS) is None:
            wanted = FLOW   # Noch keine Pause seit Beginn der Warnung (z. B. fehlen Ablesungen).
    if wanted == alert:
        return result, None
    if wanted is None:
        result.update(alert=None, alert_since=None)
        return result, ("end", alert)
    result.update(alert=wanted, alert_since=now)
    return result, ("start", wanted)


def message(state):
    """Text der Benachrichtigung zur aktuellen Warnung."""
    alert = state.get("alert") if isinstance(state, dict) else None
    if alert == DRIP:
        return (f"Der Wasserzähler hat in den letzten 24 Stunden keine einzige Stunde stillgestanden "
                f"({state.get('day_litres', 0)} Liter in 24 Stunden). Das spricht für einen tropfenden Hahn, "
                "eine nachlaufende Toilettenspülung oder eine Undichtigkeit. Sobald der Zähler wieder eine "
                "Stunde stillsteht, verschwindet die Warnung von selbst.")
    if alert == FLOW:
        return (f"Seit mindestens zwei Stunden läuft ohne Pause Wasser, im Mittel etwa {state.get('flow_lph')} "
                "Liter pro Stunde. Wenn gerade niemand den Garten wässert oder einen Pool füllt, bitte "
                "Leitungen, Schläuche und Geräte prüfen.")
    return ""


def payload(state, label_suffix=""):
    """Zustand für den Sensor ``binary_sensor.<namespace>_leckverdacht``."""
    known = state if isinstance(state, dict) else {}
    alert = known.get("alert")
    since = known.get("since")
    ready = isinstance(since, (int, float)) and known.get("samples")
    return {
        "state": "on" if alert else "off",
        "attributes": {
            "friendly_name": "Meter OCR Leckverdacht" + label_suffix,
            "device_class": "moisture",
            "art": TITLES.get(alert, "kein Verdacht"),
            "liter_letzte_24_stunden": known.get("day_litres"),
            "durchfluss_l_h": known.get("flow_lph"),
            "letzte_ruhestunde_ende": known.get("last_quiet") if ready else None,
            "beobachtet_seit": since if ready else None,
        },
    }
