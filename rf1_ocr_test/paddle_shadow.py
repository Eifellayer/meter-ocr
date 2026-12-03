"""Shadow text reader for roller counters: PP-OCRv6 tiny reads the whole digit row (0.6.2).

Runs only beside the established reading and writes the shadow log; it decides nothing.

The way the row is prepared and read follows VisionState (https://github.com/oleost/VisionState,
Apache License 2.0, see SOURCES.md): ``counter_line``, ``Reader.preprocess``, ``Reader.read_counter``
and ``decode`` of visionstate/backend/visionstate/readers.py, changed for this app (the rollers are
cut from this app's own digit frames; numpy and onnxruntime are optional). The model is
PP-OCRv6_tiny_rec of PaddleOCR (Apache License 2.0), fetched unchanged while the image is built.
"""

import math
from pathlib import Path
from threading import Lock

from PIL import Image, ImageOps

from wheel_shadow import darkest_channel

MODEL = Path("/ppocrv6-tiny-rec.onnx")
INPUT_HEIGHT = 48
# Class index of each allowed character in the model's output (index 0 is the CTC blank).
CLASSES = {"0": 33, "1": 34, "2": 35, "3": 36, "4": 37, "5": 38, "6": 39, "7": 40, "8": 41, "9": 42}
CELL_SHARE = 0.7  # the middle of each roller is kept: a divider between rollers reads as a "1"
BAND_TOPS = (0.0, 0.08, 0.16, 0.24)
BAND_BOTTOMS = (1.0, 0.92, 0.84, 0.76, 0.68, 0.6)
BAND_MIN_HEIGHT = 0.5

_lock = Lock()
_state = {"session": None, "failed": None}


def counter_line(register, boxes):
    """The rollers side by side without the dividers between them, grey with full contrast."""
    height = max(1, round(sum(box[3] - box[1] for box in boxes) / len(boxes)))
    parts = []
    for left, top, right, bottom in boxes:
        width = right - left
        keep = max(1, round(width * CELL_SHARE))
        start = round(left + (width - keep) / 2)
        part = register.crop((start, round(top), start + keep, max(round(top) + 1, round(bottom))))
        parts.append(part.resize((keep, height), Image.Resampling.BILINEAR))
    line = Image.new("RGB", (sum(part.width for part in parts), height))
    x = 0
    for part in parts:
        line.paste(part, (x, 0))
        x += part.width
    return ImageOps.autocontrast(darkest_channel(line), cutoff=1).convert("RGB")


def decode(probabilities, characters):
    """Greedy CTC decoding: best class per time step, repeats merged, blanks dropped."""
    text, scores, previous = [], [], -1
    for step in probabilities:
        index = max(range(len(step)), key=step.__getitem__)
        if index != previous and index != 0:
            text.append(characters[index])
            scores.append(float(step[index]))
        previous = index
    return "".join(text), (sum(scores) / len(scores) if scores else 0.0)


def session():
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
        except Exception as error:  # noqa: BLE001 - the optional runtime only switches this reader off
            _state["failed"] = type(error).__name__
        return _state["session"]


def read(register, boxes, *, run=None):
    """Read the digit row. Returns {"reading", "confidence"} or {"unavailable": reason}.

    Several row bands are read; the most confident read with as many digits as rollers wins,
    otherwise the read of the whole height is returned with "digits_missing": True.
    ``run`` replaces the model in tests: batch (1 x 3 x 48 x width) -> time steps x classes.
    """
    if len(boxes) < 2:
        return {"unavailable": "too_few_digits"}
    if run is None:
        model = session()
        if model is None:
            return {"unavailable": _state["failed"]}
        name = model.get_inputs()[0].name
        run = lambda batch: model.run(None, {name: batch})[0][0]  # noqa: E731
    import numpy
    characters = ["", *CLASSES]
    classes = [0, *CLASSES.values()]
    line = counter_line(register, boxes)
    best = whole = None
    for top in BAND_TOPS:
        for bottom in BAND_BOTTOMS:
            if bottom - top < BAND_MIN_HEIGHT:
                continue
            band = line.crop((0, round(top * line.height), line.width, max(1, round(bottom * line.height))))
            width = max(INPUT_HEIGHT // 3, min(1600, math.ceil(INPUT_HEIGHT * band.width / max(1, band.height))))
            rgb = numpy.asarray(band.resize((width, INPUT_HEIGHT), Image.Resampling.BILINEAR), dtype=numpy.float32)
            batch = ((rgb[:, :, ::-1] / 255.0 - 0.5) / 0.5).transpose(2, 0, 1)[None].astype(numpy.float32)
            output = numpy.asarray(run(batch))
            if output.ndim != 2 or output.shape[1] <= max(classes):
                return {"unavailable": "unexpected_output"}
            result = decode(output[:, classes].tolist(), characters)
            whole = whole or result
            if len(result[0]) == len(boxes) and (best is None or result[1] > best[1]):
                best = result
    text, score = best or whole
    found = {"reading": text, "confidence": round(score, 3)}
    if best is None:
        found["digits_missing"] = True
    return found
