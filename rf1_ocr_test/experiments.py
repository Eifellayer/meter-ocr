"""Experimental functions in shadow mode (off by default).

With "Experimentelle Funktionen testen" switched on, each automatic check additionally reads the
same image with every ticked experiment, but only when the host has spare capacity. Only the
stable result counts; the debug log keeps both (field ``experiment``) so a later review can tell
whether an experiment is better and never wrong. An experiment becomes standard only after that.
"""

import os
import re
import time

from PIL import Image

from layout import bright_glyphs, digit_components, glare_slots

EXPERIMENTS = {
    "perspective": "Perspektivkorrektur (Kippung)",
    "seven_segment": "Digitalanzeige: Segmente direkt lesen",
    "wheel_reader": "Rollen-Leser: Stellung jeder Rolle (Modell von VisionState)",
    "paddle_reader": "Zeilen-Leser: ganze Ziffernreihe mit PP-OCR lesen",
    "straighten": "Schräge Ziffernreihe begradigen (Perspektive aus den Ziffern)",
}
# 0.5.45: procedures that only run beside the established ones and write the shadow log, each
# selectable like the experiments. Unlike those they are on by default once experimental functions
# are switched on (as they ran since 0.5.36).
SHADOW_PROCEDURES = {
    "decimal_estimate": "Unklare Nachkommastellen schätzen",
    "standstill": "Stillstand per Bildvergleich erkennen",
    "orientation": "Ausrichtung des Kamerabilds erkennen",
    "presort": "Rahmen nach Feldern mit Ziffer vorsortieren",
    "digit_fill": "Unklare Stellen einzeln aus Rollen- und Zeilen-Leser ergänzen",
}
SHADOW_PROCEDURES_EN = {
    "decimal_estimate": "Estimate unclear decimals",
    "standstill": "Detect standstill by picture comparison",
    "orientation": "Detect the orientation of the camera picture",
    "presort": "Presort frames by fields with a digit",
    "digit_fill": "Fill unclear digits one by one from the roller and row reader",
}


def shadow_active(rules, name):
    """Whether one shadow procedure or experiment runs: experimental functions on and it chosen."""
    if not isinstance(rules, dict) or not rules.get("experiments_enabled"):
        return False
    value = (rules.get("experiments") or {}).get(name)
    return value is not False if name in SHADOW_PROCEDURES else value is True


# A trapezoid below this difference in glyph height is treated as level.
MIN_KEYSTONE = 0.03
MAX_KEYSTONE = 0.35


def extra_readers_active(rules):
    """0.6.8: the roller and row reader fill unclear digits for everyone unless switched off.

    Was the experiment "reader_fill" (0.6.7); it does not depend on experimental functions.
    """
    return isinstance(rules, dict) and rules.get("extra_readers_enabled") is not False


def enabled_experiments(rules):
    if not rules.get("experiments_enabled"):
        return []
    chosen = rules.get("experiments") or {}
    return [name for name in EXPERIMENTS if chosen.get(name)]


def host_load():
    try:
        return round(os.getloadavg()[0] / (os.cpu_count() or 1), 2)
    except (AttributeError, OSError):
        return None


def glyph_heights(register, boxes):
    """Return (x centre, top, bottom) of the tallest bright glyph in each frame."""
    gray = register.convert("L")
    strokes = bright_glyphs(gray, max(3, round(gray.height * .25)))
    parts = []
    for threshold in (80, 110):
        parts += digit_components(strokes, threshold, True)
    found = []
    for left, top, right, bottom in boxes:
        inside = [part for part in parts
                  if left <= (part[0] + part[2]) / 2 <= right and top <= (part[1] + part[3]) / 2 <= bottom
                  and part[3] - part[1] >= (bottom - top) * .3]
        if inside:
            part = max(inside, key=lambda box: box[3] - box[1])
            found.append(((left + right) / 2, part[1], part[3]))
    return found


def measure_keystone(register, boxes):
    """Measure how much smaller the glyphs on one side are (perspective tilt of the camera).

    Returns a dict with glyph height left/right, edge angles and the height ratio right/left,
    or None when too few glyphs are visible.
    """
    glyphs = glyph_heights(register, boxes)
    if len(glyphs) < 4:
        return None
    count = len(glyphs)
    xs = [x for x, _, _ in glyphs]
    mean_x = sum(xs) / count
    spread = sum((x - mean_x) ** 2 for x in xs)
    if spread <= 0:
        return None

    def slope(values):
        mean = sum(values) / count
        return sum((x - mean_x) * (v - mean) for x, v in zip(xs, values)) / spread, mean

    top_slope, top_mean = slope([top for _, top, _ in glyphs])
    bottom_slope, bottom_mean = slope([bottom for _, _, bottom in glyphs])
    first, last = min(xs), max(xs)
    left_height = (bottom_mean + bottom_slope * (first - mean_x)) - (top_mean + top_slope * (first - mean_x))
    right_height = (bottom_mean + bottom_slope * (last - mean_x)) - (top_mean + top_slope * (last - mean_x))
    if left_height <= 0 or right_height <= 0:
        return None
    from math import atan, degrees
    return {"left_height": round(left_height, 1), "right_height": round(right_height, 1),
            "top_angle": round(degrees(atan(top_slope)), 2), "bottom_angle": round(degrees(atan(bottom_slope)), 2),
            "ratio": round(right_height / left_height, 3)}


def correct_keystone(register, ratio):
    """Stretch the smaller side so all glyphs get the same height (horizontal trapezoid)."""
    if ratio is None or abs(1 - ratio) < MIN_KEYSTONE or abs(1 - ratio) > MAX_KEYSTONE:
        return register
    width, height = register.size
    centre = height / 2
    if ratio < 1:   # right side smaller: take a shorter strip on the right
        left_half, right_half = centre, centre * ratio
    else:           # left side smaller
        left_half, right_half = centre / ratio, centre
    quad = (0, centre - left_half, 0, centre + left_half,
            width, centre + right_half, width, centre - right_half)
    return register.transform(register.size, Image.Transform.QUAD, quad, resample=Image.Resampling.BICUBIC)


FILL_MIN_CONFIDENCE = 0.85


def reader_fill(reading, register, boxes, decimals, integer_digits, readers, seen=None):
    """Fill unclear compared digits from two independent readers (0.6.7, standard since 0.6.8), or None.

    ``reading`` is the established reading with "?" for unclear digits. A digit is filled only
    when both readers read the whole compared part alike, the row reader is sure of its line and
    neither contradicts a digit the established reading is sure of. Digits that are not compared
    stay as they are. The caller still checks the result like any other reading.

    ``seen`` (0.7.30), when given, receives what each reader returned, so a shadow procedure can
    use the same readings without reading the picture again.
    """
    digits = re.sub(r"[^0-9?]", "", str(reading or ""))
    compared = integer_digits + decimals
    if len(digits) < compared or "?" not in digits[:compared] or len(boxes) < compared or len(readers) != 2:
        return None
    texts = []
    for reader in readers:
        result = reader(register, boxes)
        if seen is not None:
            seen.append(result if isinstance(result, dict) else {})
        text = result.get("reading") if isinstance(result, dict) else None
        if (not text or len(text) != len(boxes) or not text.isdigit() or result.get("digits_missing")
                or ("confidence" in result and len(texts) == 1 and result["confidence"] < FILL_MIN_CONFIDENCE)):
            return None
        texts.append(text)
    first, second = texts
    if first[:compared] != second[:compared]:
        return None
    if any(known != "?" and known != read for known, read in zip(digits[:compared], first)):
        return None
    filled = first[:compared] + digits[compared:]
    return filled[:integer_digits] + ("." + filled[integer_digits:] if len(filled) > integer_digits else "")


def digit_fill(reading, results, decimals, integer_digits):
    """0.7.30, shadow mode only: fill unclear compared digits one by one, or None.

    ``reader_fill`` needs both readers to agree on the whole compared part. The row reader often
    takes a 7 of the whole numbers for a 1 or 2, so on many pictures nothing is filled although
    both readers read the same unclear decimal. Here each unclear compared digit is filled where
    both readers read the same digit at that place. Whole-number digits the established reading
    is sure of stay as they are; a reader that contradicts a decimal the established reading is
    sure of fills nothing. Every unclear compared digit must be filled, otherwise None.
    """
    digits = re.sub(r"[^0-9?]", "", str(reading or ""))
    compared = integer_digits + decimals
    if len(digits) < compared or "?" not in digits[:compared] or len(results) != 2:
        return None
    texts = [result.get("reading") if isinstance(result, dict) else None for result in results]
    if any(not text or not str(text).isdigit() or len(text) != len(digits) for text in texts):
        return None
    first, second = texts
    filled = list(digits)
    for position in range(compared):
        known = digits[position]
        if known != "?":
            if position >= integer_digits and (first[position] != known or second[position] != known):
                return None
            continue
        if first[position] != second[position]:
            return None
        filled[position] = first[position]
    text = "".join(filled)
    return text[:integer_digits] + ("." + text[integer_digits:] if len(text) > integer_digits else "")


def reading_litres(reading, decimals, integer_digits):
    """Litres of a reading whose compared digits are all read (decimals as in m³), else None."""
    digits = re.sub(r"[^0-9?]", "", str(reading or ""))
    compared = integer_digits + decimals
    if len(digits) < compared or not digits[:compared].isdigit() or not 0 <= decimals <= 3:
        return None
    return int(digits[:integer_digits]) * 1000 + int(digits[integer_digits:compared].ljust(3, "0") or 0)


DIGIT_FILL_OPEN = 10
DIGIT_FILL_SLACK = 10


def review_digit_fill(state, outcome, reading, decimals, integer_digits, candidate=None, image=None):
    """0.7.30: keep shadow fills until the next fully confirmed reading shows whether they were right.

    ``state`` holds the last confirmed litres and the open fills between checks. A fill was right
    when its value lies between the confirmed reading before it and the one after it (the meter
    never runs backwards). Returns the finished reviews, one dict per fill.
    """
    finished = []
    if candidate:
        litres = reading_litres(candidate.get("reading"), decimals, integer_digits)
        if litres is not None and state.get("last") is not None:
            state.setdefault("open", []).append({**candidate, "litres": litres, "before": state["last"],
                                                 "image": image})
            del state["open"][:-DIGIT_FILL_OPEN]
    confirmed = (reading_litres(reading, decimals, integer_digits)
                 if outcome in ("ocr_only", "match") else None)
    if confirmed is None:
        return finished
    for item in state.pop("open", []):
        right = item["before"] - DIGIT_FILL_SLACK <= item["litres"] <= confirmed + DIGIT_FILL_SLACK
        finished.append({**item, "after": confirmed, "agree": right})
    state["last"] = confirmed
    return finished


def shadow_straighten(register, boxes, read_box, extra_readers=()):
    """0.6.2: read the row again after straightening it; returns the shadow record part.

    ``extra_readers`` are (name, function(picture, boxes)) of further shadow readers that read the
    straightened row as well.
    """
    import straighten
    started = time.monotonic()
    glared = set(glare_slots(register, boxes))
    glyphs = glyph_heights(register, [box for index, box in enumerate(boxes[:-1]) if index not in glared])
    picture, moved, measured = straighten.straightened(register, boxes, glyphs)
    record = {"measured": measured, "reading": None}
    if picture is not None:
        record["reading"] = "".join(read_box(picture, box) for box in moved)
        for name, reader in extra_readers:
            result = reader(picture, moved)
            if isinstance(result, dict) and result.get("reading"):
                record[name] = result["reading"]
    elif measured is not None:
        record["straight"] = True
    record["seconds"] = round(time.monotonic() - started, 2)
    return record


def shadow_perspective(register, boxes, read_box):
    """Read the register again after the keystone correction; returns the debug record part."""
    started = time.monotonic()
    # The last roller turns continuously; its half digits would distort the height.
    glared = set(glare_slots(register, boxes))
    measured = measure_keystone(register, [box for index, box in enumerate(boxes[:-1]) if index not in glared])
    if measured is None:
        return {"measured": None, "reading": None, "seconds": round(time.monotonic() - started, 2)}
    corrected = correct_keystone(register, measured["ratio"])
    reading = "".join(read_box(corrected, box) for box in boxes)
    return {"measured": measured, "reading": reading, "seconds": round(time.monotonic() - started, 2)}
