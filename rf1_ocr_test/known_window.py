"""Find the digit row with the entered reading as a guide (0.7.2).

A register without decimals (the rollers of a water meter) gives the setup little to hold on
to: no digit changes between two pictures. But the user has entered the reading, so the app
knows which digits stand there. Around a frame the search has already found, this module moves
and resizes a row of equally wide digit cells until the digits read from the picture are the
entered reading. Every digit must really be read; nothing is filled in from the entered value.
"""
from __future__ import annotations

import math
import time
from dataclasses import replace

from PIL import Image, ImageChops, ImageFilter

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
    """The picture shows the entered reading: at most one digit unread, none contradicting.

    The unread digit may be the first one, or (0.7.8) the last one when every digit before it
    was read: the last roller of a counter with pointer dials turns all the time and often
    stands between two digits.
    """
    whole = str(text or "").split(".")[0]
    for known in wanted:
        matches, wrong = agreement(text, known)
        if wrong or matches < len(known) - 1:
            continue
        if whole[-2:] == known[-2:] or (whole[-1:] == "?" and whole[:-1] == known[:-1]):
            return True
    return False


def trace(text, wanted):
    """How much of the entered reading a text shows: matching digits count, contradicting ones against."""
    matches, wrong = best_agreement(text, wanted)
    return matches * 2 - wrong * 3


ROOM = .25  # of the shorter side of a frame, added on every side


def turned_size(width, height, rotation):
    """Size of a cut of ``width`` x ``height`` after turning it by ``rotation`` degrees."""
    angle = math.radians(rotation)
    return (abs(width * math.cos(angle)) + abs(height * math.sin(angle)),
            abs(width * math.sin(angle)) + abs(height * math.cos(angle)))


def roomy(layout, picture_size, room=ROOM):
    """The same digit cells in a frame with room around it.

    0.7.11: the frames of the roller search often end right at the first or last digit. Such a
    digit is cut or stands at the very edge and is not read, however the row is moved.
    """
    if not layout.digit_boxes:
        return layout
    left, top, right, bottom = layout.box
    margin = round(room * min(right - left, bottom - top))
    box = (max(0, left - margin), max(0, top - margin),
           min(picture_size[0], right + margin), min(picture_size[1], bottom + margin))
    if box == tuple(layout.box):
        return layout
    old = turned_size(right - left, bottom - top, layout.rotation)
    new = turned_size(box[2] - box[0], box[3] - box[1], layout.rotation)
    # Turning keeps the middle of a cut in the middle; a frame grown unevenly at the edge of
    # the picture moves its middle, which is carried along the turned axes.
    shift_x = ((left + right) - (box[0] + box[2])) / 2
    shift_y = ((top + bottom) - (box[1] + box[3])) / 2
    angle = math.radians(layout.rotation)
    move_x = shift_x * math.cos(angle) - shift_y * math.sin(angle)
    move_y = shift_x * math.sin(angle) + shift_y * math.cos(angle)
    offset_x = (new[0] - old[0]) / 2 + move_x
    offset_y = (new[1] - old[1]) / 2 + move_y

    def place(cell):
        return (max(0, round((offset_x + cell[0] / FULL * old[0]) * FULL / new[0])),
                max(0, round((offset_y + cell[1] / FULL * old[1]) * FULL / new[1])),
                min(FULL, round((offset_x + cell[2] / FULL * old[0]) * FULL / new[0])),
                min(FULL, round((offset_y + cell[3] / FULL * old[1]) * FULL / new[1])))

    return replace(layout, box=box, width=max(1, round(new[0])), digit_boxes=tuple(place(cell) for cell in layout.digit_boxes))


def upside_down(layout):
    """The same place read the other way up: turned by half a turn, its digit cells mirrored."""
    rotation = layout.rotation + 180 if layout.rotation <= 0 else layout.rotation - 180
    cells = tuple((FULL - right, FULL - bottom, FULL - left, FULL - top)
                  for left, top, right, bottom in reversed(layout.digit_boxes))
    return replace(layout, rotation=rotation, digit_boxes=cells)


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


TURNS = (0, -4, 4)


def search(start, wanted, read, deadline, *, clock=time.monotonic, turns=TURNS):
    """Move, resize and turn the row until the read digits are the entered reading.

    ``start``: rectangle to begin with. ``wanted``: the digit strings that may stand there (the
    entered reading and the next number). ``read(rect, turn)`` returns the digits read from
    equally wide cells across ``rect`` with the register turned by ``turn`` degrees more ("?" for
    an unread digit). Returns ``(rect, turn, text, best)`` with ``rect`` None when nothing
    fitted; ``best`` is the highest number of matching digits seen.
    """
    count = len(wanted[0])
    seen = {}

    def score(rect, turn=0):
        rect = tuple(int(round(value)) for value in rect)
        key = (rect, turn)
        if key not in seen:
            if not valid(rect, count) or clock() >= deadline:
                return None
            text = read(rect, turn)
            matches, wrong = best_agreement(text, wanted)
            seen[key] = (matches * 2 - wrong * 3, matches, text)
        return seen[key]

    def moved(rect, shift=0.0, widen=1.0, lift=0.0, heighten=1.0):
        left, top, right, bottom = rect
        cell, height = (right - left) / count, bottom - top
        centre_x = (left + right) / 2 + shift * cell
        centre_y = (top + bottom) / 2 + lift * height
        half_width, half_height = (right - left) * widen / 2, height * heighten / 2
        return (max(0, centre_x - half_width), max(0, centre_y - half_height),
                min(FULL, centre_x + half_width), min(FULL, centre_y + half_height))

    def done(rect, turn, text):
        return tuple(int(round(part)) for part in rect), turn, text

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

    def tighten(rect, text):
        """A row that is nearly right: wider, flatter, lower and higher rows, each a little turned.

        0.7.5: on small digits a thin 1 at the end of the row only reads from a row that fits
        its height closely and lies straight. 0.7.8: digits unread at an end of the row mean a
        row that is too narrow, so wider rows come first then. No single step shows the way
        there, so the few likely rows are simply tried.
        """
        nonlocal best_seen
        widths = (1.15, 1.3, 1.0) if text[:1] == "?" or text[-1:] == "?" else (1.0, 1.15)
        trials = [(widen, heighten, 0.0, 0) for widen in widths for heighten in (.8, 1.0)]
        trials += [(widen, heighten, lift, turn) for heighten in (.8, 1.0, .65) for lift in (0.0, .12, -.12)
                   for turn in turns for widen in widths[:2]]
        tried = {(1.0, 1.0, 0.0, 0)}
        for trial in trials:
            if trial in tried:
                continue
            tried.add(trial)
            if clock() >= deadline:
                return None
            widen, heighten, lift, turn = trial
            place = moved(rect, lift=lift, heighten=heighten, widen=widen)
            result = score(place, turn)
            if result is None:
                continue
            best_seen = max(best_seen, result[1])
            if accepts(result[2], wanted):
                return done(place, turn, result[2])
        return None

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
                    return done(trial, 0, result[2])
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
            return (*done(rect, 0, result[2]), best_seen)
        if result[1] >= max(2, count - 3) and result[0] == result[1] * 2:
            # Nearly there (no digit contradicts): adjust this row before trying others.
            found = tighten(rect, result[2]) or refine(result[0], rect)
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
    return None, 0, None, best_seen


def stroke_rows(gray, left, right, top, bottom):
    """Strength of upright strokes per picture row: digits change between dark and light along a row."""
    region = gray.crop((left, top, right, bottom))
    edges = ImageChops.difference(region, ImageChops.offset(region, 3, 0)).crop((3, 0, region.width, region.height))
    return list(edges.resize((1, edges.height), Image.Resampling.BOX).getdata())


def dark_columns(gray, left, right, top, bottom):
    """Darkness per picture column of a band, above the lightest column nearby (uneven light taken out)."""
    band = gray.crop((left, top, right, bottom)).resize((right - left, 1), Image.Resampling.BOX)
    values = [255 - value for value in band.getdata()]
    span = max(3, (right - left) // 6)
    return [value - min(values[max(0, index - span):index + span + 1]) for index, value in enumerate(values)]


def comb(profile, count, low, high):
    """``(score, pitch, start)`` of ``count`` evenly spaced dark digits in a darkness profile, or None."""
    size = len(profile)
    sums = [0]
    for value in profile:
        sums.append(sums[-1] + value)

    def mean(first, last):
        first, last = max(0, int(round(first))), min(size, int(round(last)))
        return (sums[last] - sums[first]) / (last - first) if last > first else 0

    best = None
    pitch = low
    while pitch <= high:
        for start in range(0, int(size - count * pitch) + 1):
            cores = [mean(start + (place + .2) * pitch, start + (place + .8) * pitch) for place in range(count)]
            gaps = [mean(start + (place - .1) * pitch, start + (place + .1) * pitch) for place in range(count + 1)]
            score = sum(cores) / count - sum(gaps) / (count + 1) - .3 * (max(cores) - min(cores))
            if best is None or score > best[0]:
                best = (score, pitch, start)
        pitch += max(1, low / 30)
    return best


def fit_row(register, row, count):
    """The digit row near ``row``, laid onto the digits themselves (thousandths of ``register``), or None.

    0.7.12: a row moved and resized by trial misses the digits by a little too often. The digits
    show where they are: the picture rows with the most upright strokes are the height of the
    digits, and along them the digits are dark at an even distance.
    """
    gray = register.convert("L").filter(ImageFilter.GaussianBlur(max(1, register.width // 250)))
    width, height = gray.size
    left, top, right, bottom = (row[0] * width // FULL, row[1] * height // FULL,
                                row[2] * width // FULL, row[3] * height // FULL)
    if right - left < count * 4 or bottom - top < 8:
        return None
    cell = (right - left) / count
    first, last = max(0, int(left - cell)), min(width, int(right + cell))
    rows = stroke_rows(gray, first, last, top, bottom)
    best = None
    for share in (.25, .33, .42, .55):
        tall = max(4, int((bottom - top) * share))
        if tall > len(rows):
            continue
        total = sum(rows[:tall])
        for start in range(0, len(rows) - tall + 1):
            if start:
                total += rows[start + tall - 1] - rows[start - 1]
            value = total / tall * share ** .35
            if best is None or value > best[0]:
                best = (value, start, tall)
    if best is None:
        return None
    band_top, band_bottom = top + best[1], top + best[1] + best[2]
    found = comb(dark_columns(gray, first, last, band_top, band_bottom), count, cell * .6, cell * 1.25)
    if found is None or found[0] <= 0:
        return None
    _score, pitch, start = found
    pad = .3 * best[2]
    return (max(0, round((first + start) * FULL / width)), max(0, round((band_top - pad) * FULL / height)),
            min(FULL, round((first + start + count * pitch) * FULL / width)),
            min(FULL, round((band_bottom + pad) * FULL / height)))


def grown(rect, wider=1.0, taller=1.0):
    """``rect`` made wider and taller around its middle."""
    left, top, right, bottom = rect
    middle_x, middle_y = (left + right) / 2, (top + bottom) / 2
    half_width, half_height = (right - left) * wider / 2, (bottom - top) * taller / 2
    return (max(0, round(middle_x - half_width)), max(0, round(middle_y - half_height)),
            min(FULL, round(middle_x + half_width)), min(FULL, round(middle_y + half_height)))


def vote(texts, wanted):
    """Several readings of the same row taken together: ``(shown, text)``.

    A blurred digit is read in one attempt and not in the next. A place counts as read when the
    entered digit was read there at least as often as any other digit. ``shown`` is True when at
    most one place stays open and one single reading showed three places without a contradiction.
    """
    best = None
    for known in wanted:
        merged = []
        for place, digit in enumerate(known):
            seen = [text[place] for text in texts if place < len(text) and text[place].isdigit()]
            right = seen.count(digit)
            merged.append(digit if right and right >= len(seen) - right else "?")
        text = "".join(merged)
        clear = any(agreement(single, known)[0] >= 3 and not agreement(single, known)[1] for single in texts)
        result = (clear and text.count("?") <= 1, -text.count("?"), text)
        if best is None or result[:2] > best[:2]:
            best = result
    return (best[0], best[2]) if best else (False, "")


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
