"""0.7.20: the reading with pointers no longer sinks by fractions of a litre while no water runs."""

import io
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CENTRES = [(10, 10), (30, 10), (50, 10), (70, 10)]


def picture():
    content = io.BytesIO()
    Image.new("RGB", (80, 40), (200, 200, 200)).save(content, "JPEG")
    return content.getvalue()


class ReadingWithPointersDoesNotSink(TestCase):
    def setUp(self):
        self.history = {}
        self.sent = []
        self.clock = 1000.0

    def read(self, total):
        """One check whose pointers give ``total`` (whole part from the rollers)."""
        fraction = round(total % 1, 4)
        digits = [int(character) for character in f"{fraction:.4f}"[2:]]
        result = {"digits": digits, "values": [0.0] * 4, "mismatch": 0.0, "fraction": fraction,
                  "centres": CENTRES, "layout": {"reversed": False, "turn": "clockwise"}}
        self.clock += 600
        self.sent.clear()
        with patch.object(run.debug_log, "record"), \
                patch.object(run.pointer_dials, "find_pointers", return_value=[{"centre": c, "angle": 0} for c in CENTRES]), \
                patch.object(run.pointer_dials, "read_pointers", return_value=result), \
                patch.object(run.pointer_dials, "picture", return_value=None), \
                patch.object(run.time, "time", return_value=self.clock):
            note = run.pointer_reading(self.history, picture(), {"meter_kind": "water"}, f"{int(total):05d}", "T",
                                       self.clock, publish=lambda url, payload, token: self.sent.append(
                                           (url.rsplit("/", 1)[1], payload["state"])))
        return note, dict(self.sent).get(run.PRECISE_ENTITY)

    def test_small_steps_back_are_not_shown(self):
        self.assertEqual(self.read(502.5973)[1], "502.5973")
        # Read a little lower: nothing waits for a confirmation, the reading stays.
        for lower in (502.5971, 502.5970, 502.5971):
            note, shown = self.read(lower)
            self.assertEqual(shown, "502.5973")
            self.assertEqual(note, "Mit Zeigern: 502.5973 m³.")
        self.assertEqual(self.history["pointer_reading"]["total"], 502.5973)
        self.assertNotIn("pending", self.history["pointer_reading"])
        # Water runs again: the reading goes on from the shown value.
        self.assertEqual(self.read(502.5972)[1], "502.5973")
        self.assertEqual(self.read(502.6010)[1], "502.6010")

    def test_reading_published_before_the_update_does_not_sink_either(self):
        self.read(502.5973)
        self.history["pointer_reading"].update(total=502.5960, published=502.5973)
        self.assertEqual(self.read(502.5961)[1], "502.5973")
        self.assertEqual(self.read(502.5980)[1], "502.5980")

    def test_corrected_misread_is_shown(self):
        self.assertEqual(self.read(502.5973)[1], "502.5973")
        self.assertEqual(self.read(502.6400)[1], "502.6400")
        # 502,64 was a misread pointer: two readings at 502,60 take it back.
        self.read(502.6000)
        self.assertEqual(self.read(502.6001)[1], "502.6001")

    def test_changelog(self):
        self.assertIn("## 0.7.20", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
