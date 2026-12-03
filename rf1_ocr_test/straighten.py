"""Straighten a digit row seen at an angle before it is read (shadow mode, 0.6.2).

The idea follows VisionState (https://github.com/oleost/VisionState, Apache License 2.0, see
SOURCES.md; ``imaging.plane``): a four-cornered area is turned into an upright rectangle with one
perspective transform, rotation and perspective undone together. There the user draws the four
corners; here they are measured from the digits themselves (a line through their tops and one
through their bottoms), so nothing has to be set.
"""

from PIL import Image

MARGIN = 0.14      # of the digit height, kept above and below the digits
MIN_CHANGE = 0.02  # corners moving less than this share of the height: already straight


def solve(rows, values):
    """Gaussian elimination with pivoting (8 unknowns of the perspective transform)."""
    size = len(values)
    matrix = [list(map(float, row)) + [float(value)] for row, value in zip(rows, values)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda row: abs(matrix[row][column]))
        if abs(matrix[pivot][column]) < 1e-12:
            return None
        matrix[column], matrix[pivot] = matrix[pivot], matrix[column]
        for row in range(size):
            if row != column:
                factor = matrix[row][column] / matrix[column][column]
                for index in range(column, size + 1):
                    matrix[row][index] -= factor * matrix[column][index]
    return [matrix[row][size] / matrix[row][row] for row in range(size)]


def coefficients(corners, width, height):
    """PIL perspective coefficients taking the rectangle (0, 0)-(width, height) to ``corners``
    (top left, top right, bottom right, bottom left, in picture pixels)."""
    rows, values = [], []
    for (u, v), (x, y) in zip(((0, 0), (width, 0), (width, height), (0, height)), corners):
        rows += [[u, v, 1, 0, 0, 0, -u * x, -v * x], [0, 0, 0, u, v, 1, -u * y, -v * y]]
        values += [x, y]
    return solve(rows, values)


def fitted_line(points):
    """Least squares line y = a + b·x through (x, y) points, or None."""
    count = len(points)
    mean_x = sum(x for x, _ in points) / count
    mean_y = sum(y for _, y in points) / count
    spread = sum((x - mean_x) ** 2 for x, _ in points)
    if spread <= 0:
        return None
    slope = sum((x - mean_x) * (y - mean_y) for x, y in points) / spread
    return mean_y - slope * mean_x, slope


def digit_corners(glyphs, width):
    """The four corners of the digit row from (x centre, top, bottom) of its digits, or None."""
    if len(glyphs) < 4:
        return None
    top = fitted_line([(x, upper) for x, upper, _ in glyphs])
    bottom = fitted_line([(x, lower) for x, _, lower in glyphs])
    if top is None or bottom is None:
        return None
    corners = []
    for x, line, sign in ((0, top, -1), (width, top, -1), (width, bottom, 1), (0, bottom, 1)):
        height = (bottom[0] + bottom[1] * x) - (top[0] + top[1] * x)
        if height <= 2:
            return None
        corners.append((x, line[0] + line[1] * x + sign * MARGIN * height))
    return corners


def straightened(register, boxes, glyphs):
    """(picture, boxes, measured) of the straightened row, or (None, None, measured) when the row
    is straight already or cannot be measured. The boxes are carried into the new picture (their
    edges along its middle line) and span its whole height."""
    corners = digit_corners(glyphs, register.width)
    if corners is None:
        return None, None, None
    left_height = corners[3][1] - corners[0][1]
    right_height = corners[2][1] - corners[1][1]
    measured = {"left_height": round(left_height, 1), "right_height": round(right_height, 1),
                "top_shift": round(corners[1][1] - corners[0][1], 1),
                "bottom_shift": round(corners[2][1] - corners[3][1], 1)}
    height = max(8, round((left_height + right_height) / 2))
    change = max(abs(measured["top_shift"]), abs(measured["bottom_shift"]), abs(left_height - right_height))
    if change < MIN_CHANGE * height:
        return None, None, measured
    values = coefficients(corners, register.width, height)
    if values is None:
        return None, None, measured
    picture = register.convert("RGB").transform((register.width, height), Image.Transform.PERSPECTIVE, values,
                                                Image.Resampling.BICUBIC)
    a, b, c, _, _, _, g, h = values
    middle = height / 2

    def column(x):
        divisor = x * g - a
        if abs(divisor) < 1e-9:
            return x
        return max(0, min(register.width, round((c + b * middle - x * (h * middle + 1)) / divisor)))

    return picture, [(column(box[0]), 0, max(column(box[0]) + 1, column(box[2])), height) for box in boxes], measured
