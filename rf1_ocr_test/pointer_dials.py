"""Read the small red pointer dials of a water meter (0.7.0).

Many water meters show whole cubic metres on rollers and the decimals on three or four small
dials with a red pointer each (x0.1, x0.01, ...). This module finds the red pointers in the
camera picture, measures where each one points and puts the dials into their order.

Nothing has to be set up for the order: every dial repeats the next finer one - when the
x0.01 dial shows 7.3, the x0.1 dial stands three tenths of the way to its next number. The
order and turning direction that fit this rule best are taken, and the same rule corrects
small errors of a single pointer.
"""
from __future__ import annotations

import math

from PIL import Image, ImageFilter

WORK_WIDTH = 640
MIN_DIALS, MAX_DIALS = 2, 5
# How well the dials must repeat each other (mean distance in dial numbers, 0 to 5).
MAX_MISMATCH = 2.0


def light_colour(image):
    """Colour of the lit dial face: per channel the median of the brighter half of the picture.

    The light of the camera is rarely white; red is judged against this colour.
    """
    small = image.convert("RGB").resize((64, 48), Image.Resampling.BILINEAR)
    data = small.tobytes()
    pixels = [(data[i], data[i + 1], data[i + 2]) for i in range(0, len(data), 3)]
    pixels.sort(key=sum)
    bright = pixels[len(pixels) // 2:]
    middle = len(bright) // 2
    return tuple(max(8, sorted(pixel[channel] for pixel in bright)[middle]) for channel in range(3))


def red_mask(image):
    """Pixels that are clearly red against the light of the picture, as rows of 0/1."""
    width, height = image.size
    light_r, light_g, light_b = light_colour(image)
    # A light blur keeps single noisy pixels of dark areas out of the mask.
    rgb = image.convert("RGB").filter(ImageFilter.BoxBlur(1))
    data = rgb.tobytes()
    rows = []
    for y in range(height):
        base = y * width * 3
        row = bytearray(width)
        for x in range(width):
            r, g, b = data[base + x * 3], data[base + x * 3 + 1], data[base + x * 3 + 2]
            # Also in the shadow at the edge of the light: judged by the share of red, not by brightness.
            if r < 9 or r - g < 4:
                continue
            red, green, blue = r / light_r, g / light_g, b / light_b
            if red >= green * 1.45 and red >= blue * 1.2:
                row[x] = 1
        rows.append(row)
    return rows


def components(rows):
    """Connected red areas as lists of (x, y)."""
    height = len(rows)
    width = len(rows[0]) if rows else 0
    seen = [bytearray(width) for _ in range(height)]
    found = []
    for y in range(height):
        row = rows[y]
        for x in range(width):
            if not row[x] or seen[y][x]:
                continue
            seen[y][x] = 1
            stack, points = [(x, y)], []
            while stack:
                cx, cy = stack.pop()
                points.append((cx, cy))
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1),
                               (cx - 1, cy - 1), (cx + 1, cy - 1), (cx - 1, cy + 1), (cx + 1, cy + 1)):
                    if 0 <= nx < width and 0 <= ny < height and rows[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = 1
                        stack.append((nx, ny))
            found.append(points)
    return found


def pointer(points):
    """Where one red pointer sits and points: dict with centre, angle (clockwise from up) and shape values.

    A pointer is a drop: a round hub on the axis of the dial and a tip towards the number.
    """
    count = len(points)
    mean_x = sum(x for x, _ in points) / count
    mean_y = sum(y for _, y in points) / count
    sxx = sum((x - mean_x) ** 2 for x, _ in points) / count
    syy = sum((y - mean_y) ** 2 for _, y in points) / count
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in points) / count
    theta = .5 * math.atan2(2 * sxy, sxx - syy)
    ax, ay = math.cos(theta), math.sin(theta)
    spread = math.sqrt(max(0.0, (sxx - syy) ** 2 + 4 * sxy * sxy))
    major, minor = (sxx + syy + spread) / 2, max(1e-6, (sxx + syy - spread) / 2)
    along = [(x - mean_x) * ax + (y - mean_y) * ay for x, y in points]
    low, high = min(along), max(along)
    # The hub is the heavy end: the centre of mass lies nearer to it than to the tip.
    if high > -low:
        tip_sign, tip_reach, hub_reach = 1, high, -low
    else:
        tip_sign, tip_reach, hub_reach = -1, -low, high
    dx, dy = ax * tip_sign, ay * tip_sign
    hub = [(x, y) for (x, y), t in zip(points, along) if t * tip_sign <= 0]
    hub_x = sum(x for x, _ in hub) / len(hub)
    hub_y = sum(y for _, y in hub) / len(hub)
    return {
        "centre": (hub_x, hub_y), "area": count,
        "angle": math.degrees(math.atan2(dx, -dy)) % 360,
        "elongation": math.sqrt(major / minor),
        "asymmetry": tip_reach / max(1e-6, hub_reach),
    }


def surroundings(small, rows, points):
    """Brightness around a red area, as a share of the light of the picture (0 to about 1)."""
    width, height = small.size
    xs, ys = [x for x, _ in points], [y for _, y in points]
    grow = max(4, (max(xs) - min(xs) + max(ys) - min(ys)) // 4)
    left, right = max(0, min(xs) - grow), min(width - 1, max(xs) + grow)
    top, bottom = max(0, min(ys) - grow), min(height - 1, max(ys) + grow)
    data = small.tobytes()
    total = count = 0
    for y in range(top, bottom + 1):
        row = rows[y]
        for x in range(left, right + 1):
            if not row[x]:
                index = (y * width + x) * 3
                total += data[index] + data[index + 1] + data[index + 2]
                count += 1
    return (total / count) / sum(light_colour(small)) if count else 0.0


SIZE_SPREAD = 1.7
MAX_ELONGATION = 2.6
NEIGHBOUR_REACH = 7.0


def find_pointers(image):
    """The red pointers of the picture with their positions in picture pixels."""
    width, height = image.size
    scale = min(1.0, WORK_WIDTH / width)
    small = image.convert("RGB")
    if scale != 1.0:
        small = small.resize((max(1, round(width * scale)), max(1, round(height * scale))), Image.Resampling.BILINEAR)
    rows = red_mask(small)
    areas = [points for points in components(rows) if len(points) >= 30]
    areas.sort(key=len, reverse=True)
    shapes = []
    for points in areas[:12]:
        shape = pointer(points)
        # A pointer is a drop on the lit dial face, not a red reflection at the dark rim.
        lit = surroundings(small, rows, points)
        # 0.7.15: a pointer is at most about twice as long as wide; longer red areas are
        # reflections at the rim.
        if 1.15 <= shape["elongation"] <= MAX_ELONGATION and shape["asymmetry"] >= 1.08 and lit >= .08:
            shape["lit"] = lit
            shapes.append(shape)
    if not shapes:
        return []
    # 0.7.15: the pointers of one meter are equally large. Among the red areas shaped like a
    # pointer, the largest group of about the same size is the pointers; with equal groups the
    # one standing in the best light. Reddish shadows around the meter are much larger, and they
    # no longer push out a pointer standing in the dark part of the face.
    # The dials also stand close together: within a group of equal size only areas count that
    # have a neighbour a few pointer lengths away.
    best = []
    for base in shapes:
        same = [shape for shape in shapes if base["area"] / SIZE_SPREAD <= shape["area"] <= base["area"] * SIZE_SPREAD]
        reach = NEIGHBOUR_REACH * math.sqrt(base["area"])
        group, waiting = [base], [base]
        while waiting:
            current = waiting.pop()
            for shape in same:
                if shape not in group and math.dist(shape["centre"], current["centre"]) <= reach:
                    group.append(shape)
                    waiting.append(shape)
        if (len(group), sum(shape["lit"] for shape in group)) > (len(best), sum(shape["lit"] for shape in best)):
            best = group
    shapes = sorted(best, key=lambda shape: shape["area"], reverse=True)
    for shape in shapes:
        shape["centre"] = (shape["centre"][0] / scale, shape["centre"][1] / scale)
        shape["area"] = shape["area"] / (scale * scale)
    return shapes[:MAX_DIALS]


def circle_centre(points):
    """Centre of the circle through the dial centres (least squares), or None for a straight row."""
    count = len(points)
    if count < 3:
        return None
    mean_x = sum(x for x, _ in points) / count
    mean_y = sum(y for _, y in points) / count
    suu = suv = svv = suuu = svvv = suvv = svuu = 0.0
    for x, y in points:
        u, v = x - mean_x, y - mean_y
        suu += u * u
        suv += u * v
        svv += v * v
        suuu += u * u * u
        svvv += v * v * v
        suvv += u * v * v
        svuu += v * u * u
    determinant = suu * svv - suv * suv
    if abs(determinant) < 1e-6:
        return None
    right_u, right_v = (suuu + suvv) / 2, (svvv + svuu) / 2
    centre_u = (right_u * svv - right_v * suv) / determinant
    centre_v = (right_v * suu - right_u * suv) / determinant
    radius = math.sqrt(centre_u ** 2 + centre_v ** 2 + (suu + svv) / count)
    extent = max(math.dist(a, b) for a in points for b in points)
    if radius > extent * 4:
        return None
    return mean_x + centre_u, mean_y + centre_v


def arc_order(shapes):
    """The pointers in their order along the arc (or row) they sit on."""
    centres = [shape["centre"] for shape in shapes]
    middle = circle_centre(centres)
    if middle is None:
        # A straight row: order along its longest direction.
        first = max(centres, key=lambda point: max(math.dist(point, other) for other in centres))
        return sorted(shapes, key=lambda shape: math.dist(shape["centre"], first))
    angles = sorted(((math.degrees(math.atan2(shape["centre"][1] - middle[1], shape["centre"][0] - middle[0])) % 360, index)
                     for index, shape in enumerate(shapes)))
    gaps = [((angles[(position + 1) % len(angles)][0] - angles[position][0]) % 360, position)
            for position in range(len(angles))]
    start = (max(gaps)[1] + 1) % len(angles)
    return [shapes[angles[(start + step) % len(angles)][1]] for step in range(len(angles))]


def circular_distance(first, second, size=10.0):
    distance = abs(first - second) % size
    return min(distance, size - distance)


def dial_values(angles, upright, directions):
    return [((direction * (angle + upright)) % 360) / 36 for angle, direction in zip(angles, directions)]


def mismatch(values):
    """How badly each dial repeats the next finer one (0 = perfectly)."""
    if len(values) < 2:
        return 0.0
    return sum(circular_distance((coarse % 1) * 10, fine) for coarse, fine in zip(values, values[1:])) / (len(values) - 1)


def digits_of(values):
    """Digits from the coarsest to the finest dial; the finer dial decides between two numbers."""
    digits = []
    for index, value in enumerate(values):
        if index + 1 < len(values):
            digits.append(int(math.floor(value - values[index + 1] / 10 + .5)) % 10)
        else:
            digits.append(int(math.floor(value)) % 10)
    return digits


TURNS = ("clockwise", "alternating", "alternating_back")


def turn_directions(turn, count):
    if turn == "alternating":
        return [1 if step % 2 == 0 else -1 for step in range(count)]
    if turn == "alternating_back":
        return [-1 if step % 2 == 0 else 1 for step in range(count)]
    return [1] * count


def read_pointers(shapes, upright=0.0, mirrored=False, layout=None):
    """Decimals from the pointers.

    ``upright`` is the clockwise turn in degrees that makes the numbers of the meter stand
    upright (the turn the app already uses for the digit row). ``layout`` fixes the order and
    turning direction once they are known for this meter (``{"reversed": bool, "turn": name}``);
    without it the best fitting one is taken. Returns None when no reading fits, else a dict with
    ``digits`` (coarsest first), ``fraction`` (e.g. 0.1292), ``mismatch``, the single ``values``
    and the ``layout`` used.
    """
    if not MIN_DIALS <= len(shapes) <= MAX_DIALS:
        return None
    ordered = arc_order(shapes)
    count = len(ordered)
    if layout is not None:
        choices = [(bool(layout.get("reversed")), layout.get("turn") if layout.get("turn") in TURNS else TURNS[0])]
    else:
        choices = [(reverse, turn) for reverse in (False, True) for turn in TURNS]
    best = None
    for reverse, turn in choices:
        sequence = ordered[::-1] if reverse else ordered
        angles = [(-shape["angle"]) % 360 if mirrored else shape["angle"] for shape in sequence]
        values = dial_values(angles, upright, turn_directions(turn, count))
        # The usual build: the coarsest dial next to the end of the rollers, all turning
        # clockwise. Another order or direction must fit clearly better to be taken.
        score = mismatch(values) + (.5 if reverse else 0) + (.5 if turn != TURNS[0] else 0)
        if best is None or score < best[0]:
            best = (score, values, sequence, reverse, turn)
    score, values, sequence, reverse, turn = best
    if layout is None and score > MAX_MISMATCH:
        return None
    digits = digits_of(values)
    fraction = sum(digit / 10 ** (place + 1) for place, digit in enumerate(digits))
    return {
        "digits": digits, "fraction": round(fraction, len(digits)), "mismatch": round(score, 2),
        "values": [round(value, 2) for value in values],
        "centres": [tuple(round(part) for part in shape["centre"]) for shape in sequence],
        "clockwise": turn == TURNS[0], "layout": {"reversed": reverse, "turn": turn},
    }


def leading_dials(centres, known):
    """True when ``centres`` are the first (coarsest) of the ``known`` dial places, in order."""
    if not known or not centres or len(centres) > len(known) or len(known) < 2:
        return False
    spacing = min(math.dist(a, b) for index, a in enumerate(known) for b in known[index + 1:])
    return all(math.dist(found, place) <= spacing * .4 for found, place in zip(centres, known))


def read(image, upright=0.0, mirrored=False, layout=None):
    """Decimals of a water meter from its red pointers, or None."""
    return read_pointers(find_pointers(image), upright, mirrored, layout)


# A jump of more than this many cubic metres between two checks waits for the next reading.
SMALL_STEP = .1
# Largest believable flow of a household water meter in cubic metres per hour.
MAX_FLOW = 1.0


def settle(total, known, now):
    """Decide whether a new total is taken over: ``(accepted, known)``.

    Small steps forward are taken at once. Anything else - a large jump or a value below the
    last one - waits: when the next reading continues from it, both are right and the stored
    total was the wrong one. One misread pointer can therefore neither run ahead nor block the
    readings after it.
    """
    known = dict(known or {})
    previous = known.get("total")
    if type(previous) not in (int, float):
        known.update(total=total, at=now)
        known.pop("pending", None)
        return True, known
    if -1e-9 <= total - previous <= SMALL_STEP:
        known.update(total=max(total, previous), at=now)
        known.pop("pending", None)
        return True, known
    pending = known.get("pending") if isinstance(known.get("pending"), dict) else None
    if pending and type(pending.get("total")) in (int, float):
        hours = max(0.0, now - (pending.get("at") or now)) / 3600
        if -1e-9 <= total - pending["total"] <= SMALL_STEP + hours * MAX_FLOW:
            known.update(total=total, at=now)
            known.pop("pending", None)
            return True, known
    known["pending"] = {"total": total, "at": now}
    return False, known


def combine(whole, reading, previous=None):
    """Whole cubic metres from the rollers plus the decimals from the pointers.

    While the first dial passes 9 the last roller is already turning and may be read one too
    high or too low; a known earlier total decides then.
    """
    if reading is None or whole is None:
        return None
    fraction = reading["fraction"]
    total = whole + fraction
    if previous is not None:
        if fraction >= .8 and total - previous > .9 and total - 1 >= previous - 1e-9:
            total -= 1  # the roller already shows the next number, the dial has not passed 0 yet
        elif (fraction <= .2 and previous % 1 >= .8 and total < previous - 1e-9
              and total + 1 >= previous - 1e-9):
            total += 1  # the dial has passed 0, the roller still shows the old number
    return round(total, len(reading["digits"]))


def picture(image, shapes, result=None, size=480):
    """The dials cut from the picture with every pointer found drawn in, as a JPEG (0.7.14).

    Shown in the overview so that it can be seen what the app takes for the pointers. ``result``
    of ``read_pointers`` adds the digit read from each dial.
    """
    import io
    from PIL import ImageDraw

    if not shapes:
        return None
    xs = [shape["centre"][0] for shape in shapes]
    ys = [shape["centre"][1] for shape in shapes]
    spread = max(max(xs) - min(xs), max(ys) - min(ys), 60)
    margin = spread * .35
    box = (max(0, int(min(xs) - margin)), max(0, int(min(ys) - margin)),
           min(image.width, int(max(xs) + margin)), min(image.height, int(max(ys) + margin)))
    cut = image.crop(box).convert("RGB")
    scale = size / max(cut.size)
    cut = cut.resize((max(1, round(cut.width * scale)), max(1, round(cut.height * scale))))
    draw = ImageDraw.Draw(cut)
    digits = {}
    if result:
        for place, (centre, value) in enumerate(zip(result["centres"], result["values"])):
            digits[tuple(centre)] = (place, value)
    reach = spread * scale * .13
    for shape in shapes:
        x, y = (shape["centre"][0] - box[0]) * scale, (shape["centre"][1] - box[1]) * scale
        angle = math.radians(shape["angle"])
        tip = (x + reach * math.sin(angle), y - reach * math.cos(angle))
        draw.ellipse((x - reach, y - reach, x + reach, y + reach), outline=(60, 220, 120), width=2)
        draw.line((x, y, *tip), fill=(60, 220, 120), width=3)
        known = digits.get(tuple(round(part) for part in shape["centre"]))
        if known is not None:
            # 0.7.15: where the pointer stands, with one decimal ("3,9" is just before the 4).
            # Cut off, not rounded: 3.96 is shown as 3,9 - the pointer has not reached the 4 yet.
            label = f"{math.floor(known[1] * 10) / 10:.1f}".replace(".", ",")
            draw.rectangle((x + reach * .7, y - reach - 16, x + reach * .7 + 30, y - reach + 2), fill=(0, 0, 0))
            draw.text((x + reach * .7 + 4, y - reach - 14), label, fill=(255, 255, 255))
    with io.BytesIO() as buffer:
        cut.save(buffer, "JPEG", quality=85)
        return buffer.getvalue()

