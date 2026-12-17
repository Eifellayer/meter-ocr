"""0.7.7: find a digit row lying at any angle, for the setup with an entered reading.

The usual search looks for a counter that lies roughly straight. A round water meter is often
mounted turned by any angle, and its small counter sits among much other print. Here the
picture is tried in every direction: where a row of digits shows up in several neighbouring
directions, the counter lies that way. The small pointer dials of a water meter say where the
meter's face is; without them the middle of the picture is searched.
"""

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import pointer_dials
from calibration import glyph_register_layout
from layout import turn_crop


STEP = 4          # degrees between two directions tried
FACE_REACH = 1.15  # face of the meter around the circle of its dials, in radii of that circle
MAX_PLACES = 2
# 0.7.31: Suche nach einer Leiste aus gleich breiten hellen Fenstern mit dunklen Stegen.
LADDER_SIDE = 1280       # Arbeitsgröße der längeren Bildseite
LADDER_CONTRAST = (14, 26)  # so viel dunkler als die Umgebung gilt als Steg oder Rahmen
LADDER_BAR = .6          # Anteil der Höhe, den ein Steg mindestens dunkel ist
LADDER_SPREAD = .3       # erlaubte Streuung der Fensterbreiten
MAX_LADDERS = 2


def face_box(frame):
    """The meter's face: around the circle its pointer dials lie on, else the middle of the picture."""
    centres = [shape["centre"] for shape in pointer_dials.find_pointers(frame)]
    centre = pointer_dials.circle_centre(centres) if len(centres) >= 3 else None
    if centre is not None:
        radius = sum(math.dist(centre, point) for point in centres) / len(centres)
        half = FACE_REACH * radius
        box = (max(0, int(centre[0] - half)), max(0, int(centre[1] - half)),
               min(frame.width, int(centre[0] + half)), min(frame.height, int(centre[1] + half)))
        if box[2] - box[0] >= 80 and box[3] - box[1] >= 80:
            return box
    side = min(frame.size)
    left, top = (frame.width - side) // 2, (frame.height - side) // 2
    return left, top, left + side, top + side


def groups(hits, step=STEP):
    """Hits of neighbouring directions belong together; the largest groups first."""
    found = []
    for hit in sorted(hits, key=lambda item: item[0]):
        if found and hit[0] - found[-1][-1][0] <= 2 * step:
            found[-1].append(hit)
        else:
            found.append([hit])
    if len(found) > 1 and found[0][0][0] + 360 - found[-1][-1][0] <= 2 * step:
        found[0] = found.pop() + found[0]
    return sorted(found, key=len, reverse=True)


def around(frame, outer, rotation, window):
    """Picture box around ``window``, given in the cut ``outer`` turned by ``rotation``.

    Returns the box and the size of that box turned the same way; the window lies in its middle.
    """
    face = frame.crop(outer)
    turned_size = turn_crop(face, rotation).size
    mask = Image.new("L", turned_size, 0)
    ImageDraw.Draw(mask).rectangle(window, fill=255)
    back = mask.rotate(rotation, expand=True)
    left, top = (back.width - face.width) // 2, (back.height - face.height) // 2
    bounds = back.crop((left, top, left + face.width, top + face.height)).point(
        lambda value: 255 if value > 127 else 0).getbbox()
    if bounds is None:
        return None
    box = (max(0, outer[0] + bounds[0]), max(0, outer[1] + bounds[1]),
           min(frame.width, outer[0] + bounds[2]), min(frame.height, outer[1] + bounds[3]))
    if box[2] - box[0] < 16 or box[3] - box[1] < 16:
        return None
    return box, turn_crop(frame.crop(box), rotation).size


def places(frame, digits, stopped=lambda: False):
    """Where a row of ``digits`` digits may lie: ``(box, rotation, row)``, the likeliest first.

    ``box`` is cut from the picture and turned by ``rotation``; ``row`` is the digit row in
    thousandths of that turned cut.
    """
    picture = frame.convert("RGB")
    # 0.7.31: Zählwerke mit dunklen Ziffern in hellen Fenstern (viele Wasserzähler) zuerst; die
    # Suche nach hellen Ziffern greift dort auf Aufdruck daneben.
    ladder_found = ladder_places(picture, digits, stopped)
    outer = face_box(picture)
    face = picture.crop(outer)
    hits = []
    for rotation in range(0, 360, STEP):
        if stopped():
            return []
        turned = turn_crop(face, rotation)
        found = glyph_register_layout(turned, digits, 0)
        if found is not None:
            hits.append((rotation, found.box))
    result = []
    for group in groups(hits)[:MAX_PLACES + 1]:
        rotation, window = group[len(group) // 2]
        first = around(picture, outer, rotation, window)
        if first is None:
            continue
        # Looked at again in the straight cut: the row is found more exactly there.
        straight = turn_crop(picture.crop(first[0]), rotation)
        again = glyph_register_layout(straight, digits, 0)
        if again is None:
            continue
        left, top, right, bottom = again.box
        cell, height = (right - left) / digits, bottom - top
        wide = (max(0, round(left - .6 * cell)), max(0, round(top - .2 * height)),
                min(straight.width, round(right + .6 * cell)), min(straight.height, round(bottom + .2 * height)))
        second = around(picture, first[0], rotation, wide)
        if second is None:
            continue
        box, size = second
        x = (size[0] - (wide[2] - wide[0])) / 2 + (left - wide[0])
        y = (size[1] - (wide[3] - wide[1])) / 2 + (top - wide[1])
        row = (max(0, round(x * 1000 / size[0])), max(0, round(y * 1000 / size[1])),
               min(1000, round((x + right - left) * 1000 / size[0])), min(1000, round((y + height) * 1000 / size[1])))
        box_centre = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
        if any(math.dist(box_centre, ((other[0] + other[2]) / 2, (other[1] + other[3]) / 2))
               < .25 * (box[2] - box[0]) for other, _turn, _row in ladder_found):
            continue
        result.append((box, rotation, row))
        if len(result) >= MAX_PLACES:
            break
    return [*ladder_found, *result]


def dark_parts(gray, contrast):
    """Zusammenhängende Flächen, die deutlich dunkler als ihre Umgebung sind, als Punktlisten."""
    width, height = gray.size
    radius = max(4, min(width, height) // 25)
    surrounding = gray.filter(ImageFilter.BoxBlur(radius))
    mask = bytearray(ImageChops.subtract(surrounding, gray).point(lambda value: int(value >= contrast)).tobytes())
    smallest = max(30, (min(width, height) // 40) ** 2)
    parts = []
    for start, present in enumerate(mask):
        if not present:
            continue
        mask[start] = 0
        pending, points = [start], []
        while pending:
            index = pending.pop()
            points.append(index)
            x = index % width
            for neighbour in (index - 1 if x else -1, index + 1 if x + 1 < width else -1,
                              index - width, index + width):
                if 0 <= neighbour < len(mask) and mask[neighbour]:
                    mask[neighbour] = 0
                    pending.append(neighbour)
        if len(points) >= smallest:
            parts.append([(index % width, index // width) for index in points])
    return parts


def ladder(points, digits, short_side):
    """Prüft eine dunkle Fläche auf die Form eines Rollenzählwerks mit Rahmen und Stegen.

    Rückgabe: (Güte, Winkel in Grad, Mitte, Länge, Höhe, Stegpositionen) oder None. Die Stege
    sind Stellen entlang der Längsachse, an denen die Fläche fast über die ganze Höhe dunkel ist;
    dazwischen liegen die Fenster der Rollen.
    """
    count = len(points)
    cx = sum(x for x, _ in points) / count
    cy = sum(y for _, y in points) / count
    sxx = sum((x - cx) ** 2 for x, _ in points) / count
    syy = sum((y - cy) ** 2 for _, y in points) / count
    sxy = sum((x - cx) * (y - cy) for x, y in points) / count
    angle = .5 * math.atan2(2 * sxy, sxx - syy)
    ux, uy = math.cos(angle), math.sin(angle)
    along = [(x - cx) * ux + (y - cy) * uy for x, y in points]
    across = [(y - cy) * ux - (x - cx) * uy for x, y in points]
    low_u, low_v = min(along), min(across)
    length, height = max(along) - low_u + 1, max(across) - low_v + 1
    if not short_side / 30 <= height <= short_side / 2 or not .4 * digits <= length / height <= 1.2 * digits + 1:
        return None
    columns = int(length) + 1
    rows = int(height) + 1
    cells = [set() for _ in range(columns)]
    for u, v in zip(along, across):
        cells[int(u - low_u)].add(int(v - low_v))
    cover = [len(column) / rows for column in cells]
    bars, inside = [], False
    for position, share in enumerate(cover):
        if share >= LADDER_BAR and not inside:
            bars.append([position, position])
            inside = True
        elif share >= LADDER_BAR:
            bars[-1][1] = position
        else:
            inside = False
    centres = [(first + last) / 2 for first, last in bars]
    gaps = [b - a for a, b in zip(centres, centres[1:])]
    if not gaps:
        return None
    wide = sorted(gaps)[len(gaps) // 2]
    # Schmale Lücken (dunkle Ziffer am Steg) werden mit dem Nachbarn zusammengelegt.
    merged = [centres[0]]
    for centre in centres[1:]:
        if centre - merged[-1] >= .55 * wide:
            merged.append(centre)
    gaps = [b - a for a, b in zip(merged, merged[1:])]
    if not digits <= len(gaps) <= digits + 3:
        return None
    mean = sum(gaps) / len(gaps)
    spread = math.sqrt(sum((gap - mean) ** 2 for gap in gaps) / len(gaps)) / mean
    if spread > LADDER_SPREAD or not .35 * height <= mean <= 1.3 * height:
        return None
    # Rahmen oben und unten: die Fläche reicht dort über den größten Teil der Länge.
    top = sum(1 for column in cells if 0 in column or 1 in column) / columns
    bottom = sum(1 for column in cells if rows - 1 in column or rows - 2 in column) / columns
    quality = (1 - spread) + min(top, bottom) - .1 * (len(gaps) - digits)
    middle_u = (max(along) + low_u) / 2
    middle_v = (max(across) + low_v) / 2
    centre = (cx + middle_u * ux - middle_v * uy, cy + middle_u * uy + middle_v * ux)
    return (quality, math.degrees(angle), centre, length, height,
            [position + low_u - middle_u for position in merged])


def ladders(frame, digits, stopped=lambda: False):
    """Rollenzählwerke mit hellen Fenstern und dunklen Stegen im Bild, die besten zuerst.

    Rückgabe je Fund: (Güte, Winkel, Mitte, Fensterbreite, Höhe) in Bildpunkten des Originals;
    Mitte und Breite beschreiben die ersten ``digits`` Fenster von links.
    """
    gray = frame.convert("L")
    scale = min(1.0, LADDER_SIDE / max(gray.size))
    if scale < 1:
        gray = gray.resize((max(1, round(gray.width * scale)), max(1, round(gray.height * scale))),
                           Image.Resampling.BILINEAR)
    short_side = min(gray.size)
    found = []
    for contrast in LADDER_CONTRAST:
        if stopped():
            return []
        for points in dark_parts(gray, contrast):
            shape = ladder(points, digits, short_side)
            if shape is None:
                continue
            quality, angle, centre, length, height, bars = shape
            # Stehende Zählwerke: Winkel zwischen -90° und 90°, die Fenster laufen von links nach rechts.
            first, last = bars[0], bars[digits]
            ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            middle = (first + last) / 2
            spot = ((centre[0] + middle * ux) / scale, (centre[1] + middle * uy) / scale)
            if any(math.dist(spot, other[2]) < .5 * height / scale for other in found):
                continue
            found.append((quality, angle, spot, (last - first) / scale, height / scale))
    return sorted(found, key=lambda item: item[0], reverse=True)[:MAX_LADDERS]


def ladder_places(frame, digits, stopped=lambda: False):
    """Orte von Zählwerken mit hellen Fenstern im Format von ``places``: (box, rotation, row)."""
    result = []
    for _quality, angle, (cx, cy), length, height in ladders(frame, digits, stopped):
        rotation = round(-angle) % 360
        # Ausschnitt mit Rand um die Fenster; nach dem Drehen liegt die Reihe in seiner Mitte.
        half = .5 * math.hypot(1.3 * length, 2.2 * height)
        box = (max(0, round(cx - half)), max(0, round(cy - half)),
               min(frame.width, round(cx + half)), min(frame.height, round(cy + half)))
        if box[2] - box[0] < 16 or box[3] - box[1] < 16:
            continue
        size = turn_crop(frame.crop(box), rotation).size
        ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        dx, dy = cx - (box[0] + box[2]) / 2, cy - (box[1] + box[3]) / 2
        mid_x = size[0] / 2 + dx * ux + dy * uy
        mid_y = size[1] / 2 + dy * ux - dx * uy
        row = (max(0, round((mid_x - .5 * length) * 1000 / size[0])),
               max(0, round((mid_y - .5 * height) * 1000 / size[1])),
               min(1000, round((mid_x + .5 * length) * 1000 / size[0])),
               min(1000, round((mid_y + .5 * height) * 1000 / size[1])))
        if row[2] - row[0] < 20 or row[3] - row[1] < 10:
            continue
        result.append((box, rotation, row))
    return result
