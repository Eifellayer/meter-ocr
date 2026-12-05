"""Find the digit row with the entered reading as a guide (0.7.2).

A register without decimals (the rollers of a water meter) gives the setup little to hold on
to: no digit changes between two pictures. But the user has entered the reading, so the app
knows which digits stand there. Around a frame the search has already found, this module moves
and resizes a row of equally wide digit cells until the digits read from the picture are the
entered reading. Every digit must really be read; nothing is filled in from the entered value.
"""
from __future__ import annotations

import time

# Cells are given in thousandths of the turned crop, like the digit frames of the app.
FULL = 1000
MIN_CELL = 12


def uniform_boxes(rect, count):
    """``count`` equally wide digit frames across ``rect`` (left, top, right, bottom)."""
    left, top, right, bottom = rect
    width = (right - left) / count
    return tuple((round(left + index * width), round(top), round(left + (index + 1) * width), round(bottom))
                 for index in range(count))


def row_of(boxes):
    """The rectangle around all digit frames, or None."""
    boxes = [box for box in boxes if box and box[2] > box[0] and box[3] > box[1]]
    if not boxes:
        return None
    return (min(box[0] for box in boxes), min(box[1] for box in boxes),
            max(box[2] for box in boxes), max(box[3] for box in boxes))


def valid(rect, count):
    left, top, right, bottom = rect
    return (0 <= left < right <= FULL and 0 <= top < bottom <= FULL
            and (right - left) / count >= MIN_CELL and bottom - top >= MIN_CELL)


def agreement(text, known):
    """``(matching digits, contradicting digits)`` of a read text against the entered digits."""
    text = str(text or "").split(".")[0]
    if len(text) != len(known):
        return 0, len(known)
    matches = sum(1 for read, wanted in zip(text, known) if read == wanted)
    wrong = sum(1 for read, wanted in zip(text, known) if read.isdigit() and read != wanted)
    return matches, wrong


def best_agreement(text, wanted):
    return max((agreement(text, known) for known in wanted), key=lambda pair: (pair[0], -pair[1]))


def accepts(text, wanted):
    """The picture shows the entered reading: at most the first digit unread, none contradicting."""
    for known in wanted:
        matches, wrong = agreement(text, known)
        tail = str(text or "").split(".")[0][-2:]
        if not wrong and matches >= len(known) - 1 and tail == known[-2:]:
            return True
    return False


def offset(text, wanted):
    """How many cells the row must move so that the read digits fall on the entered ones.

    Positive: to the right. 0 when the digits do not show a shifted copy of the reading.
    """
    text = str(text or "").split(".")[0]
    best = (1, 0)
    for known in wanted:
        if len(text) != len(known):
            continue
        for move in (-2, -1, 1, 2):
            # The row moved by ``move`` cells then shows text[i + move] at place i.
            pairs = [(text[index + move], known[index]) for index in range(len(known))
                     if 0 <= index + move < len(text)]
            if any(read.isdigit() and read != digit for read, digit in pairs):
                continue
            matches = sum(1 for read, digit in pairs if read == digit)
            if matches > best[0]:
                best = (matches, move)
    return best[1]


def search(start, wanted, read, deadline, *, clock=time.monotonic):
    """Move and resize the row until the read digits are the entered reading.

    ``start``: rectangle to begin with. ``wanted``: the digit strings that may stand there (the
    entered reading and the next number). ``read(rect)`` returns the digits read from equally
    wide cells across ``rect`` ("?" for an unread digit). Returns ``(rect, text, best)`` with
    ``rect`` None when nothing fitted; ``best`` is the highest number of matching digits seen.
    """
    count = len(wanted[0])
    seen = {}

    def score(rect):
        rect = tuple(int(round(value)) for value in rect)
        if rect not in seen:
            if not valid(rect, count) or clock() >= deadline:
                return None
            text = read(rect)
            matches, wrong = best_agreement(text, wanted)
            seen[rect] = (matches * 2 - wrong * 3, matches, text)
        return seen[rect]

    def moved(rect, shift=0.0, widen=1.0, lift=0.0, heighten=1.0):
        left, top, right, bottom = rect
        cell, height = (right - left) / count, bottom - top
        centre_x = (left + right) / 2 + shift * cell
        centre_y = (top + bottom) / 2 + lift * height
        half_width, half_height = (right - left) * widen / 2, height * heighten / 2
        return (max(0, centre_x - half_width), max(0, centre_y - half_height),
                min(FULL, centre_x + half_width), min(FULL, centre_y + half_height))

    best_seen = 0
    # First the row as found. Digits that are the entered reading, only one or two places off,
    # say at once how far the row has to move.
    first = score(start)
    order = [0, -.5, .5, -1, 1, -1.5, 1.5, -2, 2]
    if first is not None:
        jump = offset(first[2], wanted)
        if jump:
            order.remove(jump)
            order.insert(1, jump)
    steps = ({"widen": .9}, {"widen": 1.1}, {"shift": -.25}, {"shift": .25}, {"lift": -.15}, {"lift": .15},
             {"heighten": 1.25}, {"heighten": .8})

    def refine(value, rect):
        """Fine steps around a row, one change at a time, keeping what helps."""
        nonlocal best_seen
        for _ in range(3):
            improved = False
            for step in steps:
                trial = moved(rect, **step)
                result = score(trial)
                if result is None:
                    continue
                best_seen = max(best_seen, result[1])
                if accepts(result[2], wanted):
                    return tuple(int(round(part)) for part in trial), result[2]
                if result[0] > value:
                    value, rect, improved = result[0], trial, True
            if not improved or clock() >= deadline:
                break
        return None

    # Then moved sideways in half cells: a row caught one digit off is common.
    seeds = []
    for shift in order:
        rect = moved(start, shift=shift)
        result = score(rect)
        if result is None:
            continue
        best_seen = max(best_seen, result[1])
        if accepts(result[2], wanted):
            return tuple(int(round(value)) for value in rect), result[2], best_seen
        if result[1] >= count - 2 and result[0] == result[1] * 2:
            # Nearly there (no digit contradicts): adjust this row before trying others.
            found = refine(result[0], rect)
            if found is not None:
                return (*found, best_seen)
        seeds.append((result[0], rect))
    seeds.sort(key=lambda item: item[0], reverse=True)
    for value, rect in seeds[:2]:
        if value <= 0:
            break
        found = refine(value, rect)
        if found is not None:
            return (*found, best_seen)
    return None, None, best_seen


def wanted_readings(known, digits, flow_lph, now):
    """Digit strings the rollers may show for the entered reading (``{"value": litres, "time": s}``)."""
    if not isinstance(known, dict) or type(known.get("value")) is not int or known["value"] < 0:
        return ()
    elapsed = max(0.0, (now if type(now) in (int, float) else 0) - (known.get("time") or 0))
    flow = flow_lph if type(flow_lph) in (int, float) and flow_lph > 0 else 0
    low = known["value"] // 1000
    high = (known["value"] + int(flow * elapsed / 3600)) // 1000
    if high - low > 200:
        # The entry is too old to say which digits stand there now.
        return ()
    texts = tuple(str(value).zfill(digits) for value in range(low, high + 2))
    return tuple(text for text in texts if len(text) == digits)
