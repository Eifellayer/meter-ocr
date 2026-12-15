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


def red_mask(image, strict=1.0):
    """Pixels that are clearly red against the light of the picture, as rows of 0/1.

    ``strict`` scales how much red must stand out (1 = the usual measure).
    """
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
            if red >= green * (1 + .45 * strict) and red >= blue * (1 + .2 * strict):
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

# 0.7.17: the dials of one meter stand in a row or on an arc, equally far apart. Each dial is
# then read on its own, against the light and colour of its own face.
LOCAL_WIDTH = 800
MAX_CANDIDATES = 40
# Distance between two dials in pointer sizes (square root of the red area).
MIN_SPACING, MAX_SPACING = 2.0, 7.0
SPACING_SPREAD = .25
MAX_TURN, TURN_SPREAD = 75.0, 35.0
CHAIN_SIZES = 2.5
# Radius of one dial as a share of the distance to the next dial.
PLACE_RADIUS = .43
# How clearly the pointer must be redder than its dial face (logarithm of red to green).
MIN_CONTRAST = .18
MIN_SHARE, MAX_SHARE = .02, .34
# The hub of the pointer sits on the axis of its dial (distance in dial radii).
MAX_OFFSET = .4
# The measures of red tried in the search: the usual one, a looser one for pale pointers in
# the reflection of the light and a stricter one for a reddish picture.
SEARCH_LEVELS = (1.0, .55, 1.6)
# Radius of a dial in pointer sizes (square root of the red area), before the distance to
# the next dial is known.
OWN_RADIUS = 1.6
# Bends of the row tried when only two dials are known.
PAIR_TURNS = (0.0, 45.0, -45.0, 25.0, -25.0, 65.0, -65.0)


def candidates(image, levels=(1.0,)):
    """Red areas of the whole picture that are shaped like a pointer: ``(shapes, scale)``.

    ``levels`` are the measures of red tried one after the other; an area found at an earlier
    level is not taken again.
    """
    width, height = image.size
    scale = min(1.0, WORK_WIDTH / width)
    small = image.convert("RGB")
    if scale != 1.0:
        small = small.resize((max(1, round(width * scale)), max(1, round(height * scale))), Image.Resampling.BILINEAR)
    shapes = []
    for level in levels:
        rows = red_mask(small, level)
        areas = [points for points in components(rows) if len(points) >= 30]
        areas.sort(key=len, reverse=True)
        for points in areas[:MAX_CANDIDATES]:
            shape = pointer(points)
            # A pointer is a drop on the lit dial face, not a red reflection at the dark rim.
            lit = surroundings(small, rows, points)
            # 0.7.15: a pointer is at most about twice as long as wide; longer red areas are
            # reflections at the rim.
            if not (1.15 <= shape["elongation"] <= MAX_ELONGATION and shape["asymmetry"] >= 1.08 and lit >= .08):
                continue
            near = .5 * math.sqrt(shape["area"])
            if any(math.dist(shape["centre"], other["centre"]) <= near for other in shapes):
                continue
            shape["lit"] = lit
            shapes.append(shape)
    return shapes, scale


def same_size_group(shapes):
    """0.7.15: the largest group of red areas of about the same size standing close together."""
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
    return sorted(best, key=lambda shape: shape["area"], reverse=True)


def turn_between(first, second, third):
    """Signed change of direction in degrees on the way first -> second -> third."""
    one = math.atan2(second[1] - first[1], second[0] - first[0])
    two = math.atan2(third[1] - second[1], third[0] - second[0])
    return (math.degrees(two - one) + 180) % 360 - 180


MAX_CHAINS = 6


def dial_chains(shapes):
    """Rows of red areas standing equally far apart on a line or an even arc, the best first.

    Each row is a list of shapes in their order along the row; rows of fewer than three are
    left out, and of rows made of the same areas only the most even one is kept.
    """
    found = {}
    count = len(shapes)
    centres = [shape["centre"] for shape in shapes]
    sizes = [math.sqrt(shape["area"]) for shape in shapes]
    spread = math.sqrt(CHAIN_SIZES)

    def grow(chain, spacing, turn, flaw):
        if len(chain) >= 3:
            key = frozenset(chain)
            score = (len(chain), -flaw / (len(chain) - 2))
            if key not in found or score > found[key][0]:
                found[key] = (score, list(chain))
        if len(chain) >= MAX_DIALS:
            return
        last, before = chain[-1], chain[-2]
        for index in range(count):
            if index in chain:
                continue
            distance = math.dist(centres[last], centres[index])
            if abs(distance - spacing) > SPACING_SPREAD * spacing:
                continue
            if not sizes[chain[0]] / spread <= sizes[index] <= sizes[chain[0]] * spread:
                continue
            bend = turn_between(centres[before], centres[last], centres[index])
            if abs(bend) > MAX_TURN or (turn is not None and abs(bend - turn) > TURN_SPREAD):
                continue
            step = abs(distance - spacing) / spacing + (abs(bend - turn) / 90 if turn is not None else 0)
            grow(chain + [index], spacing, bend if turn is None else turn, flaw + step)

    for first in range(count):
        for second in range(count):
            if first == second:
                continue
            spacing = math.dist(centres[first], centres[second])
            if not MIN_SPACING * sizes[first] <= spacing <= MAX_SPACING * sizes[first]:
                continue
            if not sizes[first] / spread <= sizes[second] <= sizes[first] * spread:
                continue
            grow([first, second], spacing, None, 0.0)
    ranked = sorted(found.values(), key=lambda entry: entry[0], reverse=True)
    # A row that is only a part of a longer row adds nothing.
    kept = []
    for _, chain in ranked:
        if any(set(chain) < set(other) for other in kept):
            continue
        kept.append(chain)
        if len(kept) >= MAX_CHAINS:
            break
    return [[shapes[index] for index in chain] for chain in kept]


def otsu(values, bins=64):
    """The threshold that parts ``values`` best into two groups."""
    low, high = min(values), max(values)
    if high - low < 1e-6:
        return high
    counts = [0] * bins
    for value in values:
        counts[min(bins - 1, int((value - low) / (high - low) * bins))] += 1
    total = len(values)
    everything = sum(index * amount for index, amount in enumerate(counts))
    below = weight = 0
    best = (-1.0, 0)
    for index, amount in enumerate(counts):
        weight += amount
        if not weight or weight == total:
            continue
        below += index * amount
        spread = weight * (total - weight) * (below / weight - (everything - below) / (total - weight)) ** 2
        if spread > best[0]:
            best = (spread, index)
    return low + (best[1] + 1) / bins * (high - low)


def redness(image, centre, radius, blur):
    """How red every pixel of one dial is against green: ``({(x, y): value}, left, top)``."""
    reach = max(4, int(round(radius)))
    left, top = int(round(centre[0])) - reach, int(round(centre[1])) - reach
    crop = image.crop((left, top, left + 2 * reach + 1, top + 2 * reach + 1)).filter(ImageFilter.GaussianBlur(blur))
    data = crop.tobytes()
    side = 2 * reach + 1
    values = {}
    for y in range(side):
        for x in range(side):
            if (x - reach) ** 2 + (y - reach) ** 2 > reach * reach:
                continue
            if not (0 <= left + x < image.width and 0 <= top + y < image.height):
                continue
            index = (y * side + x) * 3
            values[(x, y)] = math.log((data[index] + 8) / (data[index + 1] + 8))
    return values, left, top


def red_part(values, threshold):
    """The largest connected area redder than ``threshold``: ``(points, all red pixels)``."""
    if not values:
        return [], 0
    side = max(max(x, y) for x, y in values) + 1
    rows = [bytearray(side) for _ in range(side)]
    amount = 0
    for (x, y), value in values.items():
        if value > threshold:
            rows[y][x] = 1
            amount += 1
    found = components(rows)
    if not found:
        return [], amount
    # The pointer sits on the axis of the dial: the area with the most red around the middle.
    middle = (side - 1) / 2
    near = (side * .28) ** 2

    def central(points):
        return sum(1 for x, y in points if (x - middle) ** 2 + (y - middle) ** 2 <= near), len(points)

    return max(found, key=central), amount


def read_place(image, centre, radius, size=None, settle=True):
    """The pointer of the dial at ``centre`` (pixels of ``image``), or None.

    The dial is parted into pointer and face by its own colours, so a dial in the shadow or in
    the reflection of the light is read like one in good light. ``size`` is the area of the
    pointers of the other dials: a pointer that does not stand out cleanly is cut to that size.
    """
    values, left, top = redness(image, centre, radius, 1.5)
    if len(values) < 60:
        return None
    points, amount = red_part(values, otsu(list(values.values())))
    clean = len(points) >= .9 * amount
    if size and (not clean or not .8 * size <= len(points) <= 1.2 * size):
        # All pointers of a meter are equally large: take the reddest connected area of that size.
        values, left, top = redness(image, centre, radius, 2.5)
        ordered = sorted(values.values())
        low, high = ordered[0], ordered[-1]
        for _ in range(12):
            middle = (low + high) / 2
            if len(red_part(values, middle)[0]) > size:
                low = middle
            else:
                high = middle
        points, amount = red_part(values, (low + high) / 2)
        clean = True
    if len(points) < 20:
        return None
    inside = set(points)
    red = sum(values[point] for point in points) / len(points)
    rest = [value for point, value in values.items() if point not in inside]
    contrast = red - (sum(rest) / len(rest) if rest else 0.0)
    shape = pointer(points)
    share = len(points) / len(values)
    hub = (shape["centre"][0] + left, shape["centre"][1] + top)
    if (contrast < MIN_CONTRAST or not MIN_SHARE <= share <= MAX_SHARE
            or not 1.15 <= shape["elongation"] <= MAX_ELONGATION or shape["asymmetry"] < 1.08
            or math.dist(hub, centre) > radius * MAX_OFFSET):
        return None
    shape.update(centre=hub, contrast=contrast, clean=clean, place=(float(centre[0]), float(centre[1])))
    if settle and math.dist(hub, centre) > 2:
        # Looked at again with the hub in the middle: the same part of the dial every time.
        again = read_place(image, hub, radius, size, settle=False)
        if again is not None:
            again["place"] = shape["place"]
            return again
    return shape


def read_places(image, centres, radius):
    """Read the dials at ``centres``; one entry per place, None where no pointer shows."""
    first = [read_place(image, centre, radius) for centre in centres]
    sizes = sorted(shape["area"] for shape in first if shape and shape["clean"])
    if not sizes:
        return first
    size = sizes[len(sizes) // 2]
    return [shape if shape and shape["clean"] and .8 * size <= shape["area"] <= 1.2 * size
            else read_place(image, centre, radius, size) for shape, centre in zip(first, centres)]


def next_place(chain, turn=None):
    """Where the next dial after the last of ``chain`` (centres) would stand.

    ``turn`` is the bend of the row in degrees when the row itself does not show it yet.
    """
    spacings = [math.dist(a, b) for a, b in zip(chain, chain[1:])]
    spacing = sorted(spacings)[len(spacings) // 2]
    turns = [turn_between(a, b, c) for a, b, c in zip(chain, chain[1:], chain[2:])]
    turn = math.radians(sum(turns) / len(turns) if turns else (turn or 0.0))
    heading = math.atan2(chain[-1][1] - chain[-2][1], chain[-1][0] - chain[-2][0]) + turn
    return chain[-1][0] + spacing * math.cos(heading), chain[-1][1] + spacing * math.sin(heading)


def find_pointers(image, places=None):
    """The red pointers of the picture with their positions in picture pixels.

    ``places`` are the dials found earlier (``{"centres": [...], "radius": r}`` in pixels of this
    picture): they are read where they stand. Without them, or when nothing shows there any
    more, the picture is searched.
    """
    width, height = image.size
    local_scale = min(1.0, LOCAL_WIDTH / width)
    local = image.convert("RGB")
    if local_scale != 1.0:
        local = local.resize((max(1, round(width * local_scale)), max(1, round(height * local_scale))),
                             Image.Resampling.BILINEAR)

    def finished(shapes, radius):
        result = []
        for shape in shapes:
            shape = dict(shape)
            shape["centre"] = (shape["centre"][0] / local_scale, shape["centre"][1] / local_scale)
            shape["place"] = (shape["place"][0] / local_scale, shape["place"][1] / local_scale)
            shape["area"] = shape["area"] / (local_scale * local_scale)
            shape["radius"] = radius / local_scale
            result.append(shape)
        return result[:MAX_DIALS]

    if isinstance(places, dict) and places.get("centres") and places.get("radius"):
        try:
            centres = [(float(x) * local_scale, float(y) * local_scale) for x, y in places["centres"]]
            radius = float(places["radius"]) * local_scale
        except (TypeError, ValueError):
            centres, radius = [], 0.0
        if centres and radius >= 4:
            read = read_places(local, centres, radius)
            shown = [shape for shape in read if shape]
            # The camera has not moved while most of the dials still show a pointer.
            if len(shown) >= max(2, len(centres) - 1):
                return [dict(shape, stored=True) for shape in finished(shown, radius)]
    shapes, scale = candidates(image, SEARCH_LEVELS)
    if not shapes:
        return []
    to_local = local_scale / scale
    # Every red area is looked at on its own first: is it a pointer on a dial face?
    confirmed = []
    for shape in shapes:
        centre = (shape["centre"][0] * to_local, shape["centre"][1] * to_local)
        own = read_place(local, centre, OWN_RADIUS * math.sqrt(shape["area"]) * to_local)
        if own is not None and not any(
                math.dist(own["centre"], other["centre"]) <= .5 * math.sqrt(own["area"]) for other in confirmed):
            confirmed.append(own)
    if len(confirmed) < MIN_DIALS:
        return []

    def reread(row):
        """The dials of a row read again with the radius that fits their distance."""
        centres = [shape["centre"] for shape in row]
        spacings = sorted(math.dist(a, b) for a, b in zip(centres, centres[1:]))
        radius = PLACE_RADIUS * spacings[len(spacings) // 2]
        kept = [shape for shape in read_places(local, centres, radius) if shape]
        if len(kept) < 2:
            return None
        sizes = sorted(shape["area"] for shape in kept)
        size = sizes[len(sizes) // 2]
        # The pointers of one meter are equally large.
        kept = [shape for shape in kept if .6 * size <= shape["area"] <= 1.5 * size]
        return (kept, radius, size) if len(kept) >= 2 else None

    def extended(kept, radius, size, turns=(None,)):
        """Dials at the ends of the row that the search missed: look where they would stand."""
        contrasts = sorted(shape["contrast"] for shape in kept)
        # A dial in the shadow stands out less, but not many times less than the others.
        weakest = .35 * contrasts[len(contrasts) // 2]
        for _ in range(2):
            while len(kept) < MAX_DIALS:
                more = None
                for turn in turns:
                    place = next_place([shape["centre"] for shape in kept], turn)
                    if not (radius <= place[0] < local.width - radius and radius <= place[1] < local.height - radius):
                        continue
                    more = read_place(local, place, radius, size)
                    if more is not None and .6 * size <= more["area"] <= 1.5 * size and more["contrast"] >= weakest \
                            and not any(math.dist(more["centre"], shape["centre"]) <= radius for shape in kept):
                        break
                    more = None
                if more is None:
                    break
                kept.append(more)
                if len(kept) >= 3:
                    turns = (None,)
            kept.reverse()
        return kept

    best = None
    for chain in dial_chains(confirmed):
        row = reread(chain)
        if row is None or len(row[0]) < 3:
            continue
        score = (len(row[0]), sum(shape["contrast"] for shape in row[0]) / len(row[0]))
        if best is None or score > best[0]:
            best = (score, row)
    if best is not None:
        kept, radius, size = best[1]
        return finished(extended(kept, radius, size), radius)
    # No three in a row: two pointers standing as far apart as two dials do, and whatever
    # shows where the row would go on.
    pairs = []
    for index, first in enumerate(confirmed):
        for second in confirmed[index + 1:]:
            spacing = math.dist(first["centre"], second["centre"])
            size = math.sqrt((first["area"] + second["area"]) / 2)
            if (MIN_SPACING * size <= spacing <= MAX_SPACING * size
                    and max(first["area"], second["area"]) <= CHAIN_SIZES * min(first["area"], second["area"])):
                pairs.append((first["contrast"] + second["contrast"], [first, second]))
    pairs.sort(key=lambda entry: entry[0], reverse=True)
    for _, pair in pairs[:4]:
        row = reread(pair)
        if row is None:
            continue
        kept = extended(row[0], row[1], row[2], PAIR_TURNS)
        score = (len(kept), sum(shape["contrast"] for shape in kept) / len(kept))
        if best is None or score > best[0]:
            best = (score, (kept, row[1]))
    if best is None:
        return []
    return finished(best[1][0], best[1][1])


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
    """Digits from the coarsest to the finest dial; the finer dial decides between two numbers.

    0.7.17: worked out from the finest dial upwards, so that a dial corrected by its finer
    neighbour corrects the next coarser one in turn (a pointer just before the 0 no longer
    pulls the dial before it one number down).
    """
    if not values:
        return []
    digits = [int(math.floor(values[-1])) % 10]
    fine = values[-1] % 10
    for value in reversed(values[:-1]):
        digit = int(math.floor(value - fine / 10 + .5)) % 10
        digits.append(digit)
        fine = digit + fine / 10
    return digits[::-1]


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


def trailing_dials(centres, known):
    """True when ``centres`` are all the ``known`` dial places but the first (coarsest), in order."""
    if not known or not centres or len(known) < 3 or len(centres) != len(known) - 1:
        return False
    spacing = min(math.dist(a, b) for index, a in enumerate(known) for b in known[index + 1:])
    return all(math.dist(found, place) <= spacing * .4 for found, place in zip(centres, known[1:]))


# 0.7.29: the coarsest dial often lies in the shadow and is not found, while the finer ones
# are. Its number does not have to be seen: the finer dials say how far the coarsest one has
# moved on, the stored total says where it stood.
COARSEST_TOLERANCE = .01   # the finer dials may read this much (m³) below the stored total


def with_coarsest(result, previous):
    """``result`` of the finer dials with the coarsest dial worked out from ``previous``.

    Taken is the smallest reading that is not below the stored total (less a trace for a
    pointer read a little low): the reading can lag when more than a tenth of a cubic metre
    ran unseen, but it never runs ahead. ``crossed`` tells that the coarsest dial has moved to
    its next number since ``previous`` - one misread finer pointer looks the same, so such a
    reading is to be confirmed by the next one. Returns None when nothing can be worked out.
    """
    if not result or not result.get("digits") or type(previous) not in (int, float) or previous < 0:
        return None
    count = len(result["digits"]) + 1
    tail = sum(digit / 10 ** (place + 2) for place, digit in enumerate(result["digits"]))
    tenths = int(math.ceil((previous - COARSEST_TOLERANCE - tail) * 10 - 1e-9))
    digit = tenths % 10
    fraction = round(digit / 10 + tail, count)
    values = [round(digit + tail * 10, 2)] + list(result.get("values") or [])
    return {**result, "digits": [digit] + list(result["digits"]), "fraction": fraction, "values": values,
            "completed": True, "crossed": tenths > int(math.floor(previous * 10 + 1e-9)),
            "seen": result}


def read(image, upright=0.0, mirrored=False, layout=None):
    """Decimals of a water meter from its red pointers, or None."""
    return read_pointers(find_pointers(image), upright, mirrored, layout)


# A jump of more than this many cubic metres between two checks waits for the next reading.
SMALL_STEP = .1
# Largest believable flow of a household water meter in cubic metres per hour.
MAX_FLOW = 1.0


def settle(total, known, now, step=SMALL_STEP, back=0.0):
    """Decide whether a new total is taken over: ``(accepted, known)``.

    Small steps forward (up to ``step``) are taken at once. Anything else - a large jump or a
    value below the last one - waits: when the next reading continues from it, both are right
    and the stored total was the wrong one. One misread pointer can therefore neither run
    ahead nor block the readings after it. ``back`` is how far the confirming reading may lie
    below the waiting one (a pointer read a trace lower with the water standing still).
    """
    known = dict(known or {})
    previous = known.get("total")
    if type(previous) not in (int, float):
        known.update(total=total, at=now)
        known.pop("pending", None)
        return True, known
    if -1e-9 <= total - previous <= step:
        known.update(total=max(total, previous), at=now)
        known.pop("pending", None)
        return True, known
    pending = known.get("pending") if isinstance(known.get("pending"), dict) else None
    if pending and type(pending.get("total")) in (int, float):
        hours = max(0.0, now - (pending.get("at") or now)) / 3600
        if -1e-9 - back <= total - pending["total"] <= SMALL_STEP + hours * MAX_FLOW:
            known.update(total=max(total, pending["total"]) if back else total, at=now)
            known.pop("pending", None)
            return True, known
    known["pending"] = {"total": total, "at": now}
    return False, known


# 0.7.21: the rollers and the pointers are read together. The last roller turns slowly while
# the first dial runs through its last numbers; at ,93 it stands between two numbers and was
# read one or two too high (a whole cubic metre booked that never ran).
WHOLE_TOLERANCE = .02   # the pointers may read this much (m³) below the stored total


def possible_wholes(previous, fraction, hours, max_flow_m3h):
    """Whole cubic metres that fit the stored total, the pointers now and the time since.

    ``previous`` is the last total taken over (rollers plus pointers), ``fraction`` what the
    pointers show now (0 to below 1), ``hours`` the time since ``previous`` and
    ``max_flow_m3h`` the most this meter can run per hour. A whole number fits when the new
    total lies between a trace below ``previous`` and what can have run since.
    """
    if type(previous) not in (int, float) or type(fraction) not in (int, float) or previous < 0:
        return []
    most = previous + max(0.0, hours) * max(0.0, max_flow_m3h) + WHOLE_TOLERANCE
    first = int(math.floor(previous - WHOLE_TOLERANCE - fraction))
    return [whole for whole in range(max(0, first), int(math.floor(most)) + 1)
            if previous - WHOLE_TOLERANCE <= whole + fraction <= most]


def whole_by_pointers(read, previous, fraction, hours, max_flow_m3h):
    """The whole cubic metres to book for roller reading ``read``: ``(whole, how)``.

    ``how`` is "fits" (the rollers agree with the pointers), "turning" (the last roller was
    read as its neighbour while it turns; the pointers decide), "behind" (the dials have
    passed 0, the roller still shows the old number), "lower" (below the stored total: left to
    the correction of misreads) or "misread" (more than the pointers and the time allow; not
    booked, ``whole`` is None). Without a usable pointer reading ``read`` is returned as it is.
    """
    wholes = possible_wholes(previous, fraction, hours, max_flow_m3h)
    if not wholes or read in wholes:
        return read, "fits"
    if read > wholes[-1]:
        if len(wholes) == 1 and read - wholes[0] == 1 and fraction >= .5:
            return wholes[0], "turning"
        return None, "misread"
    if read == wholes[0] - 1 and fraction <= .2:
        return wholes[0], "behind"
    return read, "lower"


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


def picture(image, shapes, result=None, size=480, whole=None):
    """The dials cut from the picture with every pointer found drawn in, as a JPEG (0.7.14).

    Shown in the overview so that it can be seen what the app takes for the pointers. ``result``
    of ``read_pointers`` adds the position read from each dial, ``whole`` the cubic metres of the
    rollers for the reading written above the dials.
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
    for shape in shapes:
        # 0.7.17: the circle is the dial as the app sees it, the line the pointer in it.
        reach = (shape.get("radius") or spread * .13) * scale
        x, y = (shape["centre"][0] - box[0]) * scale, (shape["centre"][1] - box[1]) * scale
        angle = math.radians(shape["angle"])
        tip = (x + reach * math.sin(angle), y - reach * math.cos(angle))
        draw.ellipse((x - reach, y - reach, x + reach, y + reach), outline=(60, 220, 120), width=2)
        draw.line((x, y, *tip), fill=(60, 220, 120), width=3)
        known = digits.get(tuple(round(part) for part in shape["centre"]))
        if known is not None:
            # 0.7.15: where the pointer stands, with one decimal ("3,9" is just before the 4).
            # Cut off, not rounded: 3.96 is shown as 3,9 - the pointer has not reached the 4 yet.
            label = f"{known[0] + 1}: {math.floor(known[1] * 10) / 10:.1f}".replace(".", ",")
            left, top = x + reach * .72, y - reach * .72 - 16
            draw.rectangle((left, top, left + 44, top + 18), fill=(0, 0, 0))
            draw.text((left + 4, top + 3), label, fill=(255, 255, 255))
    if result:
        # The reading the pointers give, the way it is read off the meter.
        text = "".join(str(digit) for digit in result["digits"])
        text = f"{whole},{text} m3" if whole is not None else f",{text}"
        draw.rectangle((0, 0, 14 + 7 * len(text), 22), fill=(0, 0, 0))
        draw.text((6, 5), text, fill=(120, 255, 170))
    with io.BytesIO() as buffer:
        cut.save(buffer, "JPEG", quality=85)
        return buffer.getvalue()
