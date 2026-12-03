"""Shadow reader for roller counters: how far each roller has turned (0.6.1).

Runs only beside the established reading and writes the shadow log; it decides nothing.

The method and the model come from VisionState (https://github.com/oleost/VisionState,
Apache License 2.0, see SOURCES.md): a small network looks at one roller and gives a
distribution over 100 positions around it (0.0, 0.1, … 9.9). The functions ``cells``,
``with_slack`` and ``decode`` follow ``wheel_cells``, ``WheelReader.with_slack`` and
``wheel_decode`` of visionstate/backend/visionstate/readers.py and were changed for this app:
the cells are cut from this app's own digit frames instead of equal parts of a region, and
numpy and onnxruntime are optional (without them, or without the model file, the reader
reports itself as unavailable).
"""

from pathlib import Path
from threading import Lock

from PIL import Image, ImageChops, ImageOps

MODEL = Path("/wheels-v1.onnx")
CELL_WIDTH, CELL_HEIGHT, BINS = 32, 48, 100
SLACK_BINS = 1  # a roller at rest may sit a little off its digit

_lock = Lock()
_state = {"session": None, "failed": None}


def darkest_channel(image):
    """Grey from each pixel's darkest colour channel: red decimal rollers turn as dark as black ones."""
    red, green, blue = image.convert("RGB").split()
    return ImageChops.darker(ImageChops.darker(red, green), blue)


def cell_images(register, boxes):
    """One picture per roller as the model sees it: grey, 32 x 48, stretched to full contrast."""
    grey = darkest_channel(register)
    cells = []
    for left, top, right, bottom in boxes:
        left, top = max(0, int(left)), max(0, int(top))
        right, bottom = min(grey.width, max(left + 1, int(right))), min(grey.height, max(top + 1, int(bottom)))
        part = grey.crop((left, top, right, bottom)).resize((CELL_WIDTH, CELL_HEIGHT), Image.Resampling.BILINEAR)
        cells.append(ImageOps.autocontrast(part, cutoff=1))
    return cells


def with_slack(probabilities, numpy, slack=SLACK_BINS):
    """Log probabilities for decoding, each bin taking its neighbours within ``slack`` along."""
    near = sum(numpy.roll(probabilities, shift, axis=1) for shift in range(-slack, slack + 1))
    return numpy.log(numpy.maximum(near, 1e-12))


def decode(logp, numpy):
    """The most likely counter value for per-roller position log probabilities (rollers x bins).

    The last roller turns freely; every other roller stands on its digit and turns only while
    the roller to its right goes from 9 to 0, by as much as that roller is past 9. A dynamic
    programme from right to left finds the value whose positions are most likely together.
    Returns (bins of all rollers left to right, log probability).
    """
    rollers, bins = logp.shape
    tenth = bins // 10
    best = logp[-1].copy()
    back = []
    for index in range(rollers - 2, -1, -1):
        rest = int(best[: 9 * tenth + 1].argmax())
        lead = numpy.concatenate([[best[rest]], best[9 * tenth + 1:]])
        lead_bin = numpy.concatenate([[rest], numpy.arange(9 * tenth + 1, bins)])
        best = (logp[index].reshape(10, tenth) + lead[None, :]).reshape(bins)
        back.append(numpy.tile(lead_bin, 10))
    position = int(best.argmax())
    score = float(best[position])
    positions = [position]
    for choice in reversed(back):
        position = int(choice[position])
        positions.append(position)
    return positions, score


def session():
    """The loaded model, or None with the reason kept in ``unavailable()``. Loaded once, on first use."""
    with _lock:
        if _state["session"] is not None or _state["failed"]:
            return _state["session"]
        try:
            import numpy  # noqa: F401
            import onnxruntime
        except ImportError:
            _state["failed"] = "no_runtime"
            return None
        if not MODEL.is_file():
            _state["failed"] = "no_model"
            return None
        try:
            options = onnxruntime.SessionOptions()
            options.intra_op_num_threads = 1
            options.inter_op_num_threads = 1
            _state["session"] = onnxruntime.InferenceSession(str(MODEL), sess_options=options,
                                                             providers=["CPUExecutionProvider"])
        except Exception as error:  # noqa: BLE001 - any failure of the optional runtime only switches the reader off
            _state["failed"] = type(error).__name__
        return _state["session"]


def unavailable():
    return _state["failed"]


def read(register, boxes, *, run=None):
    """Read the rollers in ``boxes`` of ``register``.

    Returns {"reading": digits, "last_position": 0.0–9.9 of the last roller, "confidence": 0–1 of
    the weakest roller} or {"unavailable": reason}. ``run`` replaces the model in tests: it gets
    the cells (rollers x 1 x 48 x 32, 0..1) and returns the logits (rollers x 100).
    """
    if len(boxes) < 2:
        return {"unavailable": "too_few_digits"}
    if run is None:
        model = session()
        if model is None:
            return {"unavailable": unavailable()}
        name = model.get_inputs()[0].name
        output = model.get_outputs()[0].name
        run = lambda cells: model.run([output], {name: cells})[0]  # noqa: E731
    import numpy
    cells = numpy.stack([numpy.asarray(cell, dtype=numpy.float32) / 255.0 for cell in cell_images(register, boxes)])
    logits = numpy.asarray(run(cells[:, None]), dtype=numpy.float64)
    if logits.shape != (len(boxes), BINS):
        return {"unavailable": "unexpected_output"}
    logits -= logits.max(axis=1, keepdims=True)
    probabilities = numpy.exp(logits)
    probabilities /= probabilities.sum(axis=1, keepdims=True)
    positions, _ = decode(with_slack(probabilities, numpy), numpy)
    tenth = BINS // 10
    weakest = min(float(sum(probabilities[index][(position + shift) % BINS]
                            for shift in range(-SLACK_BINS, SLACK_BINS + 1)))
                  for index, position in enumerate(positions))
    return {"reading": "".join(str(position // tenth) for position in positions),
            "last_position": round(positions[-1] / tenth, 1), "confidence": round(weakest, 3)}
