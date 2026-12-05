"""0.7.7: find a digit row lying at any angle, for the setup with an entered reading.

The usual search looks for a counter that lies roughly straight. A round water meter is often
mounted turned by any angle, and its small counter sits among much other print. Here the
picture is tried in every direction: where a row of digits shows up in several neighbouring
directions, the counter lies that way. The small pointer dials of a water meter say where the
meter's face is; without them the middle of the picture is searched.
"""

import math

from PIL import Image, ImageDraw

import pointer_dials
from calibration import glyph_register_layout
from layout import turn_crop


STEP = 4          # degrees between two directions tried
FACE_REACH = 1.15  # face of the meter around the circle of its dials, in radii of that circle
MAX_PLACES = 2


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
        result.append((box, rotation, row))
        if len(result) >= MAX_PLACES:
            break
    return result
