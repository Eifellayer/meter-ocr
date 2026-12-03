"""Camera diagnosis for the app (0.5.42): is the picture of the image source good enough to read?

Looks only at what the app already has: the picture of the last check, the cut-out counter of
that check and the debug log of the last 24 hours. Nothing is fetched and no light is switched.
Returns plain values with a verdict per line, so the page can show them without own logic.
"""

from datetime import datetime, timedelta
import io
import json

from PIL import Image, ImageChops, ImageStat

# Thresholds as for the first-frame assessment of the setup (calibration.image_quality_hints).
DARK, BRIGHT, LOW_CONTRAST = 45, 215, 32
# Stricter than the setup (0.065): a counter cut-out with flat areas must not count as blurred.
SOFT_RATIO = 0.04
OLD_PICTURE = 30 * 60
FAILED_OUTCOMES = ("capture_unavailable", "stale_sample")
# 0.5.43: below this share of successful checks (with enough checks) the page says so.
LOW_SUCCESS_SHARE, LOW_SUCCESS_CHECKS = 0.5, 10
SUCCESS_OUTCOMES = ("match", "match_with_warning", "ocr_only")
WAITING_FOR_SECOND = "standalone_pending"

TEXTS = {
    "picture_missing": ("Noch kein Bild einer Prüfung vorhanden.", "No picture of a check yet."),
    "picture_old": ("Das letzte Prüfbild ist älter als 30 Minuten.", "The last check picture is older than 30 minutes."),
    "dark": ("Zählwerk sehr dunkel: Licht oder Belichtung der Kamera prüfen.",
             "Counter very dark: check the light or the exposure of the camera."),
    "bright": ("Zählwerk überstrahlt: Licht schwächer stellen oder anders ausrichten.",
               "Counter washed out: dim the light or turn it a little."),
    "low_contrast": ("Zählwerk kontrastarm: Ziffern heben sich kaum vom Hintergrund ab.",
                     "Counter low in contrast: the digits barely stand out."),
    "soft": ("Zählwerk unscharf: Fokus der Kamera oder Abstand prüfen.",
             "Counter blurred: check the focus or the distance of the camera."),
    "capture_failures": ("Die Bildquelle lieferte in den letzten 24 Stunden {count}-mal kein neues Bild.",
                         "The image source delivered no new picture {count} times in the last 24 hours."),
    "dark_pictures": ("{count}-mal war das Bild trotz Licht zu dunkel.", "{count} times the picture was too dark despite the light."),
    "low_success": ("Nur {successful} von {checks} Prüfungen der letzten 24 Stunden waren erfolgreich. Die Leseversuche "
                    "unter „Automatische Prüfung“ zeigen, welche Stellen unklar bleiben.",
                    "Only {successful} of {checks} checks of the last 24 hours succeeded. The reading attempts under "
                    "“Automatic check” show which digits stay unclear."),
    "ok": ("Keine Auffälligkeiten.", "Nothing unusual."),
    # 0.6.1: two values of the meter camera itself (ESP), read from its Home Assistant device.
    "wifi_weak": ("WLAN der Kamera schwach ({signal} dBm): Bilder können ausfallen. Kamera näher an den Router "
                  "oder einen Repeater in die Nähe setzen.",
                  "Wi-Fi of the camera is weak ({signal} dBm): pictures may fail. Move the camera closer to the "
                  "router or place a repeater nearby."),
    "wifi_fair": ("WLAN-Signal der Kamera: {signal} dBm (ausreichend).", "Wi-Fi signal of the camera: {signal} dBm (fair)."),
    "wifi_good": ("WLAN-Signal der Kamera: {signal} dBm (gut).", "Wi-Fi signal of the camera: {signal} dBm (good)."),
    "restart_power": ("Letzter Neustart der Kamera: Spannungseinbruch. Netzteil zu schwach oder Kabel zu lang/dünn?",
                      "Last restart of the camera: voltage drop. Power supply too weak or cable too long/thin?"),
    "restart_crash": ("Letzter Neustart der Kamera: Absturz ({reason}). Kommt das öfter vor, Firmware aktualisieren "
                      "und Stromversorgung prüfen.",
                      "Last restart of the camera: crash ({reason}). If it happens often, update the firmware and "
                      "check the power supply."),
    "restart_normal": ("Letzter Neustart der Kamera: {reason} (normal).", "Last restart of the camera: {reason} (normal)."),
}
WEAK_WIFI, FAIR_WIFI = -75, -67  # dBm
POWER_RESTARTS = ("brown",)
CRASH_RESTARTS = ("panic", "exception", "watchdog", "wdt", "crash")
NORMAL_RESTARTS = {"power": ("Einschalten", "power-on"), "software": ("Neustart per Software oder Update", "software restart or update"),
                   "sw": ("Neustart per Software oder Update", "software restart or update"),
                   "deep": ("Aufwachen aus dem Tiefschlaf", "wake-up from deep sleep"),
                   "external": ("Reset-Taste", "reset button"), "ext": ("Reset-Taste", "reset button")}


def device_hints(device):
    """Verdict keys for the Wi-Fi signal and the last restart reason of the camera device.

    Returns (problems, notes): lists of (key, values). A missing or unreadable value gives no line
    (a camera of another make, an extra switched off).
    """
    problems, notes = [], []
    device = device or {}
    try:
        signal = round(float(device.get("signal")))
    except (TypeError, ValueError):
        signal = None
    if signal is not None and -120 <= signal <= 0:
        if signal < WEAK_WIFI:
            problems.append(("wifi_weak", {"signal": signal}))
        else:
            notes.append(("wifi_fair" if signal < FAIR_WIFI else "wifi_good", {"signal": signal}))
    reason = str(device.get("reason") or "").strip()
    lowered = reason.lower()
    if reason and lowered not in ("unknown", "unavailable", "none"):
        if any(word in lowered for word in POWER_RESTARTS):
            problems.append(("restart_power", {}))
        elif any(word in lowered for word in CRASH_RESTARTS):
            problems.append(("restart_crash", {"reason": reason[:40]}))
        else:
            for word, names in NORMAL_RESTARTS.items():
                if word in lowered:
                    notes.append(("restart_normal", {"names": names}))
                    break
    return problems, notes


def picture_values(content):
    """Size, brightness, contrast and sharpness of a JPEG/PNG picture, or None."""
    try:
        with Image.open(io.BytesIO(content)) as image:
            image.load()
            size = image.size
            gray = image.convert("L")
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    small = gray.resize((160, max(8, round(160 * gray.height / max(1, gray.width)))), Image.Resampling.LANCZOS)
    levels = sorted(small.tobytes())
    low, high = levels[len(levels) // 10], levels[len(levels) * 9 // 10]
    width, height = small.size
    across = ImageChops.difference(small.crop((0, 0, width - 2, height)), small.crop((2, 0, width, height)))
    down = ImageChops.difference(small.crop((0, 0, width, height - 2)), small.crop((0, 2, width, height)))
    sharpness = (ImageStat.Stat(across).mean[0] + ImageStat.Stat(down).mean[0]) / 2
    return {"width": size[0], "height": size[1], "brightness": round(ImageStat.Stat(small).mean[0]),
            "low": low, "high": high, "contrast": high - low, "sharpness": round(sharpness, 1)}


def counter_hints(values):
    if not values:
        return []
    hints = []
    if values["high"] < DARK:
        hints.append("dark")
    elif values["low"] > BRIGHT:
        hints.append("bright")
    if values["contrast"] < LOW_CONTRAST:
        hints.append("low_contrast")
    elif values["sharpness"] < SOFT_RATIO * values["contrast"]:
        hints.append("soft")
    return hints


def log_counts(text, now):
    """Checks of the last 24 hours from the debug log: total, successful, failed captures, dark pictures."""
    since = now - timedelta(hours=24)
    counts = {"checks": 0, "successful": 0, "capture_failures": 0, "dark_pictures": 0, "exposure_changes": 0,
              "waiting": 0}
    for line in str(text or "").splitlines():
        try:
            entry = json.loads(line)
            stamp = datetime.fromisoformat(str(entry.get("time")))
        except (ValueError, AttributeError):
            continue
        if stamp.tzinfo is None:
            stamp = stamp.astimezone()
        if stamp < since:
            continue
        kind = entry.get("kind")
        if kind == "automatic":
            if entry.get("outcome") == WAITING_FOR_SECOND:
                # 0.5.44: the first picture of a cross-check, waiting for the second one: no result yet.
                counts["waiting"] += 1
                continue
            counts["checks"] += 1
            counts["successful"] += entry.get("outcome") in SUCCESS_OUTCOMES
            counts["capture_failures"] += entry.get("outcome") in FAILED_OUTCOMES
        elif kind == "dark_picture":
            counts["dark_pictures"] += 1
        elif kind == "exposure_adjust":
            counts["exposure_changes"] += 1
    return counts


def diagnose(picture, picture_time, counter, log_text, now=None, language="de", device=None):
    """Everything the page shows: values of picture and counter, counts and the verdict lines."""
    now = now or datetime.now().astimezone()
    index = 1 if language == "en" else 0
    whole = picture_values(picture) if picture else None
    cut_out = picture_values(counter) if counter else None
    counts = log_counts(log_text, now)
    keys = []
    if whole is None:
        keys.append(("picture_missing", {}))
    elif picture_time is not None and (now.timestamp() - picture_time) > OLD_PICTURE:
        keys.append(("picture_old", {}))
    keys += [(hint, {}) for hint in counter_hints(cut_out)]
    if counts["capture_failures"]:
        keys.append(("capture_failures", {"count": counts["capture_failures"]}))
    if counts["dark_pictures"]:
        keys.append(("dark_pictures", {"count": counts["dark_pictures"]}))
    if counts["checks"] >= LOW_SUCCESS_CHECKS and counts["successful"] < LOW_SUCCESS_SHARE * counts["checks"]:
        keys.append(("low_success", {"successful": counts["successful"], "checks": counts["checks"]}))
    device_problems, device_notes = device_hints(device)
    keys += device_problems
    hints = [TEXTS[key][index].format(**values) for key, values in keys] or [TEXTS["ok"][index]]
    for key, values in device_notes:
        if "names" in values:
            values = {"reason": values["names"][index]}
        hints.append(TEXTS[key][index].format(**values))
    return {"picture": whole, "picture_time": picture_time, "counter": cut_out, "counts": counts,
            "hints": hints, "problems": [key for key, _ in keys]}
