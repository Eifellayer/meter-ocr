"""0.7.7: find a digit row lying at any angle, for the setup with an entered reading.

The usual search looks for a counter that lies roughly straight. A round water meter is often
mounted turned by any angle, and its small counter sits among much other print. Here the
picture is tried in every direction: where a row of digits shows up in several neighbouring
directions, the counter lies that way. The small pointer dials of a water meter say where the
meter's face is; without them the middle of the picture is searched.
"""

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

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
LADDER_WINDOW = 25        # so viel heller als die Stege sind die Fenster mindestens
LADDER_TURN = 10          # Abstand der zusätzlich geprüften Richtungen in Grad
# 0.7.33: Suche nach einer Reihe gleich großer dunkler Ziffern in gleichem Abstand, für Zählwerke
# ohne oder mit sehr dünnen Stegen und für klein abgebildete Zählwerke.
ROW_CONTRAST = (26, 14)
ROW_GLYPH = (8, .2)       # Ziffernhöhe: mindestens so viele Punkte, höchstens dieser Anteil der kurzen Bildseite
# Je Art: helle Zeichen?, Abstand in Zeichenhöhen von/bis (enger steht nur Aufdruck), größte
# Zeichenbreite in Abständen (Aufdruck steht dichter). Dunkle Zeichen sind Ziffern auf hellen
# Rollen; helle Zeichen sind Ziffern auf dunklen Rollen oder die hellen Fenster selbst.
ROW_KINDS = ((False, .75, 1.7, .7), (True, .5, 1.7, 1.05))
ROW_SIZE = .3             # erlaubter Größenunterschied der Ziffern einer Reihe
ROW_THIN = .25            # schmaler als dieser Anteil der Höhe: Striche eines Strichcodes
ROW_OFF = .3              # erlaubte Abweichung vom erwarteten Platz in Abständen
ROW_LONGEST = 5           # so viele Zeichen mehr als erwartet: eine Textzeile, kein Zählwerk
ROW_EDGE = (12, .4, 1.3)  # Fensterkante über und unter den Ziffern: Helligkeitssprung, Anteil der Reihe je Seite, beide zusammen
MAX_ROWS = 3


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
    # 0.7.33: danach Reihen gleich großer Ziffern oder Fenster in gleichem Abstand - auch ohne
    # Stege, klein abgebildet oder mit hellen Ziffern auf dunklen Rollen.
    for place in row_places(picture, digits, stopped):
        if not any(same_place(place[0], other[0]) for other in ladder_found):
            ladder_found.append(place)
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
        if any(same_place(box, other) for other, _turn, _row in ladder_found):
            continue
        result.append((box, rotation, row))
        if len(result) >= MAX_PLACES:
            break
    return [*ladder_found, *result]


def same_place(box, other):
    """Zwei Ausschnitte zeigen dieselbe Stelle: ihre Mitten liegen nah beieinander."""
    return math.dist(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2),
                     ((other[0] + other[2]) / 2, (other[1] + other[3]) / 2)) < .25 * (box[2] - box[0])


def dark_parts(gray, contrast, smallest=None):
    """Zusammenhängende Flächen, die deutlich dunkler als ihre Umgebung sind, als Punktlisten."""
    width, height = gray.size
    radius = max(4, min(width, height) // 25)
    surrounding = gray.filter(ImageFilter.BoxBlur(radius))
    mask = bytearray(ImageChops.subtract(surrounding, gray).point(lambda value: int(value >= contrast)).tobytes())
    if smallest is None:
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

    Rückgabe: (Güte, Winkel in Grad, Mitte, Länge, Höhe, Stegpositionen) oder None. Stege sind
    Spalten entlang einer Richtung, die über die Höhe des Zählwerks dunkel sind und gleich weit
    auseinanderstehen. Hängt anderes Dunkles an der Fläche (Rand, Kabel, Schatten), zählen nur
    die gleichmäßigen Stege; geprüft werden die Hauptachse der Fläche und Richtungen im Abstand
    von LADDER_TURN Grad.
    """
    count = len(points)
    cx = sum(x for x, _ in points) / count
    cy = sum(y for _, y in points) / count
    sxx = sum((x - cx) ** 2 for x, _ in points) / count
    syy = sum((y - cy) ** 2 for _, y in points) / count
    sxy = sum((x - cx) * (y - cy) for x, y in points) / count
    main = math.degrees(.5 * math.atan2(2 * sxy, sxx - syy))
    angles = [main] + [turn for turn in range(-90, 90, LADDER_TURN)
                       if min(abs(turn - main) % 180, 180 - abs(turn - main) % 180) > LADDER_TURN / 2]
    best = None
    for angle in angles:
        shape = ladder_at(points, cx, cy, math.radians(angle), digits, short_side)
        if shape is not None and (best is None or shape[0] > best[0]):
            best = shape
    return best


def ladder_at(points, cx, cy, angle, digits, short_side):
    """Stegsuche entlang einer Richtung; Ergebnis wie ``ladder``."""
    ux, uy = math.cos(angle), math.sin(angle)
    along = [round((x - cx) * ux + (y - cy) * uy) for x, y in points]
    across = [round((y - cy) * ux - (x - cx) * uy) for x, y in points]
    low_u, low_v = min(along), min(across)
    columns = {}
    for u, v in zip(along, across):
        columns.setdefault(u - low_u, set()).add(v - low_v)
    runs = {}
    for u, column in columns.items():
        best_start, best_length, start, last = 0, 0, None, None
        for v in sorted(column):
            if last is None or v - last > 2:
                start = v
            last = v
            if last - start + 1 > best_length:
                best_start, best_length = start, last - start + 1
        runs[u] = (best_start, best_length)
    lengths = sorted(length for _start, length in runs.values())
    tall = lengths[int(.9 * (len(lengths) - 1))]
    if not short_side / 30 <= tall <= short_side / 2:
        return None
    bars, inside = [], False
    for u in range(max(columns) + 1):
        start, length = runs.get(u, (0, 0))
        if length >= LADDER_BAR * tall:
            if inside:
                bars[-1][1] = u
                bars[-1][2].append(start)
            else:
                bars.append([u, u, [start]])
            inside = True
        else:
            inside = False
    if len(bars) < digits + 1:
        return None
    tops = sorted(sorted(bar[2])[len(bar[2]) // 2] for bar in bars)
    top = tops[len(tops) // 2]
    centres = [(first + last) / 2 for first, last, starts in bars
               if abs(sorted(starts)[len(starts) // 2] - top) <= .25 * tall]
    if len(centres) < digits + 1:
        return None
    # Längste Kette gleich weit auseinanderliegender Stege.
    chain = []
    for index in range(len(centres)):
        for following in range(index + 1, len(centres)):
            pitch = centres[following] - centres[index]
            if not .35 * tall <= pitch <= 1.3 * tall:
                continue
            found = [centres[index], centres[following]]
            for centre in centres[following + 1:]:
                step = centre - found[-1]
                if abs(step - pitch) <= LADDER_SPREAD * pitch:
                    found.append(centre)
                elif step > (1 + LADDER_SPREAD) * pitch:
                    break
            if len(found) > len(chain):
                chain = found
    gaps = [b - a for a, b in zip(chain, chain[1:])]
    if not digits <= len(gaps) <= digits + 3:
        return None
    mean = sum(gaps) / len(gaps)
    spread = math.sqrt(sum((gap - mean) ** 2 for gap in gaps) / len(gaps)) / mean
    if spread > LADDER_SPREAD:
        return None
    # Rahmen oben und unten: zwischen den äußeren Stegen ist die Fläche dort meist dunkel.
    first, last = round(chain[0]), round(chain[-1])
    span = range(first, last + 1)
    edge = sum(1 for u in span if any(abs(v - top) <= 2 or abs(v - top - tall + 1) <= 2
                                      for v in columns.get(u, ()))) / max(1, len(span))
    quality = (1 - spread) + edge - .1 * (len(gaps) - digits)
    middle_u = (chain[0] + chain[-1]) / 2 + low_u
    middle_v = top + tall / 2 + low_v
    centre = (cx + middle_u * ux - middle_v * uy, cy + middle_u * uy + middle_v * ux)
    return (quality, math.degrees(angle), centre, chain[-1] - chain[0], tall,
            [position + low_u - middle_u for position in chain])


def windows_light(gray, angle, centre, height, bars):
    """Die Fenster zwischen den Stegen sind heller als die Stege und untereinander ähnlich hell."""
    ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))

    def level(u_from, u_to):
        values = []
        steps = max(2, round(u_to - u_from))
        for i in range(steps + 1):
            u = u_from + (u_to - u_from) * i / steps
            for k in range(-3, 4):
                v = .1 * k * height
                x, y = round(centre[0] + u * ux - v * uy), round(centre[1] + u * uy + v * ux)
                if 0 <= x < gray.width and 0 <= y < gray.height:
                    values.append(gray.getpixel((x, y)))
        return sum(values) / len(values) if values else None

    cells, steps = [], []
    for first, last in zip(bars, bars[1:]):
        pitch = last - first
        cells.append(level(first + .25 * pitch, last - .25 * pitch))
        steps.append(level(first - .05 * pitch, first + .05 * pitch))
    steps.append(level(bars[-1] - .05 * (bars[-1] - bars[-2]), bars[-1] + .05 * (bars[-1] - bars[-2])))
    if None in cells or None in steps:
        return False
    light = sorted(cells)[len(cells) // 2]
    dark = sorted(steps)[len(steps) // 2]
    if light - dark < LADDER_WINDOW:
        return False
    # Höchstens ein Fenster darf deutlich abweichen (Nachkommarolle in anderer Farbe).
    return sum(1 for cell in cells if abs(cell - light) > .35 * (light - dark) + 12) <= 1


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
            if not windows_light(gray, angle, centre, height, bars[:digits + 1]):
                continue
            # Stehende Zählwerke: Winkel zwischen -90° und 90°, die Fenster laufen von links nach rechts.
            first, last = bars[0], bars[digits]
            ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            middle = (first + last) / 2
            spot = ((centre[0] + middle * ux) / scale, (centre[1] + middle * uy) / scale)
            if any(math.dist(spot, other[2]) < .5 * height / scale for other in found):
                continue
            found.append((quality, angle, spot, (last - first) / scale, height / scale))
    return sorted(found, key=lambda item: item[0], reverse=True)[:MAX_LADDERS]


def glyph_rows(frame, digits, stopped=lambda: False):
    """Reihen gleich großer dunkler Ziffern in gleichem Abstand, die besten zuerst.

    Rückgabe wie ``ladders``: (Güte, Winkel, Mitte, Breite, Höhe) der ersten ``digits`` Plätze
    von links. Gesucht wird ohne Rahmen und Stege: zusammenhängende dunkle Zeichen, deren
    Mittelpunkte auf einer Geraden in gleichem Abstand liegen. Eng gesetzter Aufdruck und lange
    Textzeilen zählen nicht.
    """
    gray = frame.convert("L")
    scale = min(1.0, LADDER_SIDE / max(gray.size))
    if scale < 1:
        gray = gray.resize((max(1, round(gray.width * scale)), max(1, round(gray.height * scale))),
                           Image.Resampling.BILINEAR)
    short_side = min(gray.size)
    lowest, highest = ROW_GLYPH[0], ROW_GLYPH[1] * short_side
    found = []
    for bright, closest, widest, broadest in ROW_KINDS:
        source = ImageOps.invert(gray) if bright else gray
        for contrast in ROW_CONTRAST:
            if stopped():
                return []
            glyphs = []
            for points in dark_parts(source, contrast, smallest=lowest):
                xs, ys = [x for x, _ in points], [y for _, y in points]
                wide, high = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
                size = max(wide, high)
                if not lowest <= size <= highest or len(points) < .12 * wide * high:
                    continue
                glyphs.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, size, points))
            for chain, pitch in glyph_chains(glyphs, digits):
                if stopped():
                    return []
                first, last = chain[0], chain[-1]
                angle = math.atan2(last[1] - first[1], last[0] - first[0])
                ux, uy = math.cos(angle), math.sin(angle)
                if ux < 0:
                    chain, ux, uy = chain[::-1], -ux, -uy
                    first, angle = chain[0], math.atan2(uy, ux)
                # Höhe der Ziffern quer zur Reihe; die Reihe läuft durch ihre Mitten.
                spans, widths = [], []
                for _x, _y, _size, points in chain:
                    across = [(y - first[1]) * ux - (x - first[0]) * uy for x, y in points]
                    along = [(x - first[0]) * ux + (y - first[1]) * uy for x, y in points]
                    spans.append((min(across), max(across)))
                    widths.append(max(along) - min(along))
                if sorted(widths)[len(widths) // 2] > broadest * pitch:
                    continue
                heights = sorted(high - low for low, high in spans)
                height = heights[len(heights) // 2]
                if sorted(widths)[len(widths) // 2] < ROW_THIN * height:
                    continue
                # Ein abweichendes Zeichen am Ende (Nachbar des Zählwerks) fällt weg; mittendrin
                # verwirft es die Reihe.
                fits = [abs(high - low - height) <= ROW_SIZE * height for low, high in spans]
                while len(fits) > max(4, digits - 1) and not fits[-1]:
                    chain, spans, widths, fits = chain[:-1], spans[:-1], widths[:-1], fits[:-1]
                if not all(fits):
                    continue
                if not closest * height <= pitch <= widest * height:
                    continue
                middles = sorted((low + high) / 2 for low, high in spans)
                lift = middles[len(middles) // 2]
                half = (digits - 1) * pitch / 2
                spot = ((first[0] + half * ux - lift * uy) / scale, (first[1] + half * uy + lift * ux) / scale)
                edges = window_edges(gray, (first[0] - lift * uy, first[1] + lift * ux), (ux, uy),
                                     math.dist(first[:2], chain[-1][:2]), height)
                if min(edges) < ROW_EDGE[1] or sum(edges) < ROW_EDGE[2]:
                    continue
                spread = sum(abs(high - low - height) for low, high in spans) / (len(spans) * height)
                quality = sum(edges) + .1 * len(chain) - spread + 4 * height / short_side
                # Ziffern stehen mit Luft in ihrem Fenster; ein breites Zeichen ist das Fenster selbst.
                room = 1.5 if sorted(widths)[len(widths) // 2] <= .7 * pitch else 1.1
                found.append((quality, math.degrees(angle), spot, digits * pitch / scale, room * height / scale))
    result = []
    for shape in sorted(found, key=lambda item: item[0], reverse=True):
        if not any(math.dist(shape[2], other[2]) < other[3] / digits for other in result):
            result.append(shape)
    return result[:MAX_ROWS]


def window_edges(gray, start, direction, length, height):
    """Wie durchgehend über und unter einer Ziffernreihe eine Kante läuft (Anteil 0 bis 1, je Seite).

    Ziffern eines Zählwerks stehen in einem Fenster oder Rahmen: gleich über und unter ihnen
    wechselt die Helligkeit entlang der ganzen Reihe. Um Aufdruck herum ist die Fläche glatt.
    """
    ux, uy = direction
    pixels, (width, tall) = gray.load(), gray.size
    steps = max(8, round(length))
    result = []
    for side in (-1, 1):
        best = 0.0
        for offset in range(round(.55 * height), round(1.5 * height) + 1):
            hits = total = 0
            for index in range(steps + 1):
                u = length * index / steps
                values = []
                for v in (side * (offset - 2), side * (offset + 2)):
                    x, y = round(start[0] + u * ux - v * uy), round(start[1] + u * uy + v * ux)
                    if 0 <= x < width and 0 <= y < tall:
                        values.append(pixels[x, y])
                if len(values) == 2:
                    total += 1
                    hits += abs(values[0] - values[1]) >= ROW_EDGE[0]
            if total > steps // 2:
                best = max(best, hits / total)
        result.append(best)
    return result


def glyph_chains(glyphs, digits):
    """Ketten von mindestens ``digits`` Zeichen ähnlicher Größe auf einer Geraden in gleichem Abstand.

    Ein Platz in der Kette darf leer sein (eine Ziffer, die am Rahmen hängt oder zwischen zwei
    Stellungen steht). Rückgabe: Liste aus (Zeichen der Kette in Reihenfolge, Abstand).
    """
    chains, used = [], set()
    order = sorted(range(len(glyphs)), key=lambda index: glyphs[index][0])
    for a in order:
        ax, ay, size_a, _ = glyphs[a]
        for b in order:
            bx, by, size_b, _ = glyphs[b]
            if b == a or bx < ax or (a, b) in used:
                continue
            pitch = math.hypot(bx - ax, by - ay)
            size = (size_a + size_b) / 2
            if abs(size_a - size_b) > ROW_SIZE * size or not .4 * size <= pitch <= 2 * size:
                continue
            # Plätze der Kette: (Platznummer, Zeichen). Der nächste Platz wird aus allen bisherigen
            # vorhergesagt, damit eine schmale, in ihrem Fenster verschobene Ziffer nichts verzieht.
            slots, missing = [(0, a), (1, b)], 0
            for forward in (True, False):
                while True:
                    (low, start), (high, end) = slots[0], slots[-1]
                    span = math.dist(glyphs[start][:2], glyphs[end][:2])
                    ux = (glyphs[end][0] - glyphs[start][0]) / span
                    uy = (glyphs[end][1] - glyphs[start][1]) / span
                    step = span / (high - low)
                    base_x = sum(glyphs[index][0] - slot * step * ux for slot, index in slots) / len(slots)
                    base_y = sum(glyphs[index][1] - slot * step * uy for slot, index in slots) / len(slots)
                    members = {index for _slot, index in slots}
                    nearest = None
                    for skip in (1, 2):
                        if skip == 2 and missing:
                            break
                        slot = high + skip if forward else low - skip
                        tx, ty = base_x + slot * step * ux, base_y + slot * step * uy
                        # Zweite Vorhersage vom letzten Zeichen aus: folgt einer Reihe, deren
                        # Abstand sich über die Länge ändert (schräger Blick).
                        edge = glyphs[end if forward else start]
                        way = skip if forward else -skip
                        nx, ny = edge[0] + way * step * ux, edge[1] + way * step * uy
                        for c in order:
                            cx, cy, size_c, _ = glyphs[c]
                            if c in members or abs(size_c - size) > ROW_SIZE * size:
                                continue
                            off = min(math.hypot(cx - tx, cy - ty), math.hypot(cx - nx, cy - ny))
                            if off <= ROW_OFF * pitch and (nearest is None or off < nearest[0]):
                                nearest = (off, c, skip, slot)
                        if nearest is not None:
                            break
                    if nearest is None:
                        break
                    missing += nearest[2] - 1
                    if forward:
                        slots.append((nearest[3], nearest[1]))
                    else:
                        slots.insert(0, (nearest[3], nearest[1]))
            chain = [index for _slot, index in slots]
            # Stehen zwischen den Plätzen weitere gleich große Zeichen, ist es eine dichtere Zeile,
            # aus der nur jedes zweite Zeichen getroffen wurde.
            (low, start), (high, end) = slots[0], slots[-1]
            span = math.dist(glyphs[start][:2], glyphs[end][:2])
            ux, uy = (glyphs[end][0] - glyphs[start][0]) / span, (glyphs[end][1] - glyphs[start][1]) / span
            between = 0
            for c in order:
                cx, cy, size_c, _ = glyphs[c]
                if c in chain or abs(size_c - size) > ROW_SIZE * size:
                    continue
                along = (cx - glyphs[start][0]) * ux + (cy - glyphs[start][1]) * uy
                across = (cy - glyphs[start][1]) * ux - (cx - glyphs[start][0]) * uy
                between += 0 < along < span and abs(across) <= ROW_OFF * pitch
            for one, two in zip(chain, chain[1:]):
                used.add((one, two))
            places = len(chain) + missing
            if (len(chain) >= digits - (1 if missing else 0) and len(chain) >= 4
                    and places <= digits + ROW_LONGEST and between < len(chain) / 2):
                members = [glyphs[index] for index in chain]
                span = math.dist(members[0][:2], members[-1][:2])
                chains.append((members, span / (places - 1)))
    return chains


def row_places(frame, digits, stopped=lambda: False):
    """Orte von Reihen dunkler Ziffern im Format von ``places``."""
    return shaped_places(frame, glyph_rows(frame, digits, stopped))


def ladder_places(frame, digits, stopped=lambda: False):
    """Orte von Zählwerken mit hellen Fenstern im Format von ``places``: (box, rotation, row)."""
    return shaped_places(frame, ladders(frame, digits, stopped))


def shaped_places(frame, shapes):
    """Macht aus (Güte, Winkel, Mitte, Breite, Höhe) die Orte im Format von ``places``."""
    result = []
    for _quality, angle, (cx, cy), length, height in shapes:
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
