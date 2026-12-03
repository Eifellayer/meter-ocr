"""Find and read the digit row of a digital (LCD / seven-segment) meter display (0.5.63).

Text recognition does not read seven-segment digits, and the counter search for mechanical
rollers looks for printed digits in windows. A digital display needs its own way:

1. Thin dark strokes against their surroundings (black top-hat), measured against the strongest
   strokes nearby: an LCD has far less contrast than the print around it.
2. Blobs of about the same height on one line give candidate rows (the print on the meter
   gives rows as well).
3. In each candidate band the slant of the digits is measured and straightened, then a row of
   evenly spaced cells is fitted (spacing from the column profile) so that as many cells as
   possible show a clear seven-segment pattern; each cell may then move a little on its own.
4. The band with the most readable digits wins. A cell is read from its seven segment fields.

Pure image arithmetic with PIL, no text recognition.
"""

from collections import namedtuple

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat

import seven_segment

Row = namedtuple("Row", "box slant boxes score")

WORK_WIDTH = 480           # the search runs on a picture of this width
MIN_HEIGHT_SHARE = 1 / 25  # digits are at least this share of the picture height
MAX_HEIGHT_SHARE = 1 / 2.2
SLANTS = (0.0, .05, .1, .15, .2, .25)


def ink(picture, light_digits=False, contrast=None, stroke=7):
    """Mask (255 = ink) of thin strokes darker (or lighter) than their surroundings.

    A black top-hat (closing minus picture) keeps only structures thinner than ``stroke``:
    large shadows, glare and the dark frame of the display do not count as ink.
    """
    gray = ImageOps.grayscale(picture)
    if light_digits:
        gray = ImageOps.invert(gray)
    closed = gray.filter(ImageFilter.MaxFilter(stroke)).filter(ImageFilter.MinFilter(stroke))
    hat = ImageChops.subtract(closed, gray)
    # An LCD has far less contrast than the print around it: each part of the picture is
    # measured against the strongest strokes nearby, not against the whole picture.
    window = max(3, min(hat.size) // 5) | 1
    small = hat.resize((max(1, hat.width // 4), max(1, hat.height // 4)), Image.Resampling.BOX)
    nearby = small.filter(ImageFilter.MaxFilter(max(3, window // 4) | 1)).resize(hat.size, Image.Resampling.BILINEAR)
    hat = Image.merge("L", [ImageChops.multiply(hat, Image.new("L", hat.size, 255))])  # copy
    pixels, strongest = hat.load(), nearby.load()
    for y in range(hat.height):
        for x in range(hat.width):
            top = max(strongest[x, y], 8)
            pixels[x, y] = min(255, pixels[x, y] * 255 // top)
    if contrast is None:
        histogram = hat.histogram()
        total = sum(histogram)
        # Ink is the strongest few percent of the top-hat, but at least a clear step.
        seen, contrast = 0, 255
        for value in range(255, -1, -1):
            seen += histogram[value]
            if seen >= total * .25:
                contrast = value
                break
        contrast = max(10, contrast)
    return hat.point(lambda value: 255 if value >= contrast else 0)


def components(mask):
    """Connected ink: (left, top, right, bottom, pixels) per component, pixels as a list."""
    pixels = mask.load()
    width, height = mask.size
    seen = bytearray(width * height)
    found = []
    for start_y in range(height):
        for start_x in range(width):
            index = start_y * width + start_x
            if seen[index] or not pixels[start_x, start_y]:
                continue
            stack = [(start_x, start_y)]
            seen[index] = 1
            points = []
            while stack:
                x, y = stack.pop()
                points.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < width and 0 <= ny < height:
                        neighbour = ny * width + nx
                        if not seen[neighbour] and pixels[nx, ny]:
                            seen[neighbour] = 1
                            stack.append((nx, ny))
            xs = [point[0] for point in points]
            ys = [point[1] for point in points]
            found.append((min(xs), min(ys), max(xs) + 1, max(ys) + 1, points))
    return found


def blobs(mask, reach=1):
    """One box per digit: segments joined, frames and long lines left out."""
    width, height = mask.size
    cleaned = Image.new("L", mask.size, 0)
    out = cleaned.load()
    for left, top, right, bottom, points in components(mask):
        # The frame of the display and long printed lines are no digit segments.
        if right - left > width * .2 or bottom - top > height * .4 or len(points) < 4:
            continue
        for x, y in points:
            out[x, y] = 255
    joined = cleaned
    # Upper and lower segments of a digit are a little apart: grow upwards and downwards only,
    # so neighbouring digits stay apart.
    grown = joined
    for shift in range(1, reach + 1):
        for offset in (shift, -shift):
            moved = Image.new("L", joined.size, 0)
            moved.paste(joined, (0, offset))
            grown = ImageChops.lighter(grown, moved)
    return [(left, top, right, bottom, len(points)) for left, top, right, bottom, points in components(grown)]


def rows(found, picture_height, expected):
    """Candidate digit rows: blobs of about the same height on one line, about evenly spaced."""
    low, high = picture_height * MIN_HEIGHT_SHARE, picture_height * MAX_HEIGHT_SHARE
    digits = [box for box in found
              if low <= box[3] - box[1] <= high and (box[2] - box[0]) <= 1.1 * (box[3] - box[1])]
    candidates = []
    for seed in digits:
        height = seed[3] - seed[1]
        middle = (seed[1] + seed[3]) / 2
        line = sorted((box for box in digits
                       if abs((box[1] + box[3]) / 2 - middle) <= .2 * height
                       and .75 <= (box[3] - box[1]) / height <= 1.33), key=lambda box: box[0])
        # Keep a run without big gaps (no more than about two digit widths of space).
        run = [line[0]] if line else []
        for box in line[1:]:
            if box[0] - run[-1][2] <= 1.6 * height:
                run.append(box)
            elif len(run) < 3:
                run = [box]
            else:
                break
        if len(run) >= 3:
            count = len(run)
            score = -abs(count - expected) * 2 + min(count, expected) + height / picture_height
            candidates.append((score, tuple(run)))
    return [run for _, run in sorted(set(candidates), reverse=True)]


def measured_slant(strip):
    """Shear (x shift per pixel of height) that makes the strokes of the row most upright."""
    best, best_value = 0.0, -1.0
    for slant in SLANTS:
        sheared = straighten(strip, slant)
        mask = ink(sheared)
        histogram = [0] * mask.width
        pixels = mask.load()
        for x in range(mask.width):
            histogram[x] = sum(1 for y in range(mask.height) if pixels[x, y])
        value = sum(count * count for count in histogram)
        if value > best_value:
            best, best_value = slant, value
    return best


def straighten(picture, slant):
    """Undo a forward slant: the top of each digit moves left by slant × height."""
    if not slant:
        return picture
    height = picture.height
    width = picture.width + round(slant * height)
    fill = tuple(round(value) for value in ImageStat.Stat(picture.convert("RGB")).mean)
    return picture.convert("RGB").transform((width, height), Image.Transform.AFFINE,
                                            (1, -slant, slant * height, 0, 1, 0),
                                            Image.Resampling.BICUBIC, fillcolor=fill)


def otsu(histogram):
    total = sum(histogram)
    weighted = sum(index * count for index, count in enumerate(histogram))
    below = below_weighted = 0
    best, threshold = -1.0, 128
    for index, count in enumerate(histogram):
        below += count
        if not below:
            continue
        above = total - below
        if not above:
            break
        below_weighted += index * count
        difference = below_weighted / below - (weighted - below_weighted) / above
        spread = below * above * difference * difference
        if spread > best:
            best, threshold = spread, index
    return threshold


def strip_ink(strip, light_digits=False, stroke=13, floor=6):
    """Ink of one straightened row strip, thresholded tile by tile.

    The display, glare and the print beside it differ a lot in contrast; a threshold per
    tile of about one and a half digit heights keeps faint LCD segments and drops noise.
    """
    gray = ImageOps.grayscale(strip).filter(ImageFilter.GaussianBlur(1.2))
    if light_digits:
        gray = ImageOps.invert(gray)
    closed = gray.filter(ImageFilter.MaxFilter(stroke)).filter(ImageFilter.MinFilter(stroke))
    hat = ImageChops.subtract(closed, gray)
    height = hat.height
    step = max(4, round(height * .75))
    mask = Image.new("L", hat.size, 0)
    for x in range(0, hat.width, step):
        around = (max(0, x - step // 2), 0, min(hat.width, x + step + step // 2), height)
        threshold = max(otsu(hat.crop(around).histogram()), floor)
        inner = (x, 0, min(hat.width, x + step), height)
        if inner[2] > inner[0]:
            mask.paste(hat.crop(inner).point(lambda value, limit=threshold: 255 if value > limit else 0), inner[:2])
    return mask


LIT_SHARE = .28    # a segment field with at least this share of ink is lit
HOLLOW_SHARE = .2  # the empty middle of a digit has at most this share of ink


class Sums:
    """Summed-area table of a mask for fast ink counts in rectangles."""

    def __init__(self, mask):
        width, height = mask.size
        pixels = mask.load()
        self.width, self.height = width, height
        table = [[0] * (width + 1) for _ in range(height + 1)]
        for y in range(height):
            row, above, running = table[y + 1], table[y], 0
            for x in range(width):
                running += 1 if pixels[x, y] else 0
                row[x + 1] = above[x + 1] + running
        self.table = table

    def share(self, left, top, right, bottom):
        left, right = max(0, min(self.width, left)), max(0, min(self.width, right))
        top, bottom = max(0, min(self.height, top)), max(0, min(self.height, bottom))
        area = (right - left) * (bottom - top)
        if area <= 0:
            return 0.0
        table = self.table
        return (table[bottom][right] - table[top][right] - table[bottom][left] + table[top][left]) / area


PATTERNS = {"".join(sorted(lit)): digit for lit, digit in seven_segment.DIGITS.items()}
PATTERNS.update({"bc": "1"})  # a seven-segment "1" is lit on the right (b, c)


def cell_reading(sums, box):
    """(digit, certainty) of one cell from its seven segment fields; (None, 0) when unclear.

    A field counts as lit from LIT_SHARE ink. When the pattern fits no digit, the one field
    closest to that limit (glare, a faint segment) may flip; such a digit counts less.
    """
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    if width < 3 or height < 6:
        return None, 0.0
    # The middle of a digit is empty between its segments; texture (a QR code, print) is not.
    hollow = (sums.share(round(left + .25 * width), round(top + .17 * height),
                         round(left + .75 * width), round(top + .4 * height))
              + sums.share(round(left + .25 * width), round(top + .6 * height),
                           round(left + .75 * width), round(top + .83 * height))) / 2
    if hollow > HOLLOW_SHARE:
        return None, 0.0
    shares = {}
    for name, (x0, y0, x1, y1) in seven_segment.FIELDS.items():
        shares[name] = sums.share(round(left + x0 * width), round(top + y0 * height),
                                  round(left + x1 * width), round(top + y1 * height))
    lit = "".join(sorted(name for name, share in shares.items() if share >= LIT_SHARE))
    if lit in PATTERNS:
        doubtful = min(abs(share - LIT_SHARE) for share in shares.values())
        return PATTERNS[lit], 1.0 if doubtful >= .08 else .8
    closest = min(shares, key=lambda name: abs(shares[name] - LIT_SHARE))
    flipped = "".join(sorted(set(lit) ^ {closest}))
    if flipped in PATTERNS and abs(shares[closest] - LIT_SHARE) < .15:
        return PATTERNS[flipped], .5
    return None, 0.0


def cell_digit(sums, box):
    """The digit in one cell, or None when not clear enough."""
    digit, certainty = cell_reading(sums, box)
    return digit if certainty >= .8 else None


def digit_score(readings):
    """Readable cells weighted by certainty; a lone stroke ("1") is also what edges look like."""
    return sum(certainty * (.3 if digit == "1" else 1) for digit, certainty in readings if digit is not None)


def gap_penalty(sums, boxes):
    """Ink in the gaps between the cells: a misplaced row cuts through digits."""
    penalty = 0.0
    for left_box, right_box in zip(boxes, boxes[1:]):
        top, bottom = left_box[1], left_box[3]
        height = bottom - top
        penalty += sums.share(left_box[2], round(top + .15 * height), max(left_box[2] + 1, right_box[0]),
                              round(bottom - .15 * height))
    return 2 * penalty


def column_profile(mask, top, bottom):
    pixels = mask.load()
    return [sum(1 for y in range(top, bottom) if pixels[x, y]) for x in range(mask.width)]


def pitch_candidates(profile, low, high, count=3):
    """Digit spacings that repeat in the column profile (autocorrelation peaks)."""
    mean = sum(profile) / max(1, len(profile))
    centred = [value - mean for value in profile]
    scores = []
    for lag in range(max(2, low), min(high, len(profile) // 2) + 1):
        scores.append((sum(a * b for a, b in zip(centred, centred[lag:])), lag))
    scores.sort(reverse=True)
    chosen = []
    for _, lag in scores:
        if all(abs(lag - other) > 1 for other in chosen):
            chosen.append(lag)
        if len(chosen) >= count:
            break
    return chosen


def vertical_options(mask):
    """Likely top and bottom of the digits inside a strip (rows full of ink mark their edges)."""
    pixels = mask.load()
    width, height = mask.size
    counts = [sum(1 for x in range(width) if pixels[x, y]) for y in range(height)]
    tops, bottoms = {0}, {height}
    for limit in (.04, .08, .13):
        tops.add(min(height // 3, round(height * limit)))
        bottoms.add(max(2 * height // 3, round(height * (1 - limit))))
    return sorted((top, bottom) for top in tops for bottom in bottoms if bottom - top >= height * .6)


def fit_cells(mask, expected):
    """Best row of ``expected`` cells in a straightened strip: (score, boxes, digits)."""
    sums = Sums(mask)
    best = (-1, [], "")
    for top, bottom in vertical_options(mask):
        height = bottom - top
        profile = column_profile(mask, top, bottom)
        for pitch in pitch_candidates(profile, round(height * .45), round(height * .95)):
            inset = max(1, round(pitch * .1))
            last_start = mask.width - pitch * expected
            # One reading per cell position, shared by all rows that use it.
            cells = {}
            for start in range(0, max(1, last_start + 1)):
                boxes = [(start + index * pitch + inset, top, start + (index + 1) * pitch - inset, bottom)
                         for index in range(expected)]
                readings = []
                for box in boxes:
                    if box[0] not in cells:
                        cells[box[0]] = cell_reading(sums, box)
                    readings.append(cells[box[0]])
                score = digit_score(readings) - gap_penalty(sums, boxes)
                if score > best[0]:
                    best = (score, boxes, "".join(digit or "?" for digit, _ in readings))
    if not best[1]:
        return best
    # Second pass: the gaps between digits are not always even (a wider gap before the decimals,
    # glare). Each cell may move by up to a third of the pitch, and the whole row by one pitch.
    first = best[1]
    pitch = first[1][0] - first[0][0] if len(first) > 1 else first[0][2] - first[0][0]
    for row_shift in (-pitch, 0, pitch):
        boxes, digits = [], []
        for left, top, right, bottom in first:
            options = []
            for shift in range(-pitch // 3, pitch // 3 + 1):
                cell = (left + row_shift + shift, top, right + row_shift + shift, bottom)
                if cell[0] < 0 or cell[2] > mask.width:
                    continue
                reading = cell_reading(sums, cell)
                options.append((digit_score([reading]), -abs(shift), cell, reading))
            if not options:
                boxes, digits = [], []
                break
            _, _, cell, reading = max(options, key=lambda option: option[:2])
            boxes.append(cell)
            digits.append(reading)
        score = digit_score(digits) - gap_penalty(sums, boxes)
        if boxes and score > best[0]:
            best = (score, boxes, "".join(digit or "?" for digit, _ in digits))
    return best


def band_candidates(picture, expected, light_digits, tries):
    """Horizontal bands (top, bottom) in picture coordinates where a digit row may sit."""
    scale = WORK_WIDTH / picture.width if picture.width > WORK_WIDTH else 1.0
    small = picture.resize((max(1, round(picture.width * scale)),
                            max(1, round(picture.height * scale))), Image.Resampling.BILINEAR)
    bands = []
    for run in rows(blobs(ink(small, light_digits)), small.height, expected):
        tops = sorted(box[1] for box in run)
        bottoms = sorted(box[3] for box in run)
        band = (round(tops[len(tops) // 2] / scale), round(bottoms[len(bottoms) // 2] / scale))
        if all(abs(band[0] - other[0]) > (band[1] - band[0]) * .3 for other in bands):
            bands.append(band)
        if len(bands) >= tries:
            break
    return bands


def find_row(picture, expected=8, light_digits=False, tries=4):
    """The digit row of a digital display: Row(box, slant, digit boxes inside the box, score) or None.

    Rows of blobs give the height of candidate rows (print on the meter forms rows as well).
    In each band the slant is straightened and an evenly spaced row of cells is fitted so that
    as many cells as possible show a clear seven-segment digit; the best band wins.
    """
    picture = picture.convert("RGB")
    best = None
    variants = []
    for top, bottom in band_candidates(picture, expected, light_digits, tries):
        # The blobs of a row rarely reach the very top and bottom of the digits (glare, faint
        # segments): the band is also tried a little higher and taller.
        height = bottom - top
        # The cell fit trims the band again (vertical_options), so one generous band is enough.
        variants.append((round(top - .16 * height), round(bottom + .12 * height)))
    for top, bottom in variants:
        box = (0, max(0, top), picture.width, min(picture.height, bottom))
        strip = picture.crop(box)
        # Work on a strip about 80 pixels high: fast and enough for seven segments.
        factor = min(1.0, 80 / max(1, strip.height))
        if factor < 1:
            strip = strip.resize((max(1, round(strip.width * factor)), 80), Image.Resampling.BILINEAR)
        slant = measured_slant(strip)
        straight = straighten(strip, slant)
        score, boxes, digits = fit_cells(strip_ink(straight, light_digits), expected)
        if best is None or score > best[0]:
            best = (score, Row(box, slant, [scale_box(cell, 1 / factor) for cell in boxes], score), digits)
    return best[1] if best else None


def scale_box(box, factor):
    return tuple(round(value * factor) for value in box)


def read_row(picture, row, light_digits=False):
    """The digits of a found row ("?" where a cell is unclear)."""
    strip = picture.convert("RGB").crop(row.box)
    factor = min(1.0, 80 / max(1, strip.height))
    if factor < 1:
        strip = strip.resize((max(1, round(strip.width * factor)), 80), Image.Resampling.BILINEAR)
    sums = Sums(strip_ink(straighten(strip, row.slant), light_digits))
    return "".join(cell_digit(sums, scale_box(box, factor)) or "?" for box in row.boxes)


def row_strip(picture, row):
    """The straightened strip of a found row (original resolution) with its digit boxes."""
    strip = straighten(picture.convert("RGB").crop(row.box), row.slant)
    return strip, [tuple(box) for box in row.boxes]


def read_strip(strip, boxes, whole_digits, light_digits=False):
    """Reading of a straightened strip as "1234567.8" ("?" for unclear digits)."""
    factor = min(1.0, 80 / max(1, strip.height))
    if factor < 1:
        strip = strip.resize((max(1, round(strip.width * factor)), 80), Image.Resampling.BILINEAR)
    sums = Sums(strip_ink(strip, light_digits))
    digits = "".join(cell_digit(sums, scale_box(box, factor)) or "?" for box in boxes)
    return digits[:whole_digits] + "." + digits[whole_digits:] if len(digits) > whole_digits else digits
