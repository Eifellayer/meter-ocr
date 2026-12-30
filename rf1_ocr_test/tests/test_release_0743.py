"""0.7.43: a Tesseract run that ends by a signal is repeated with a wider white margin."""

import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import checks  # noqa: E402
import debug_log  # noqa: E402


def png_of(picture):
    with io.BytesIO() as out:
        picture.save(out, "PNG")
        return out.getvalue()


def digit_crop():
    picture = Image.new("L", (40, 60), 255)
    picture.paste(0, (16, 10, 24, 50))
    return picture


class CrashRetryTests(TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.log = folder / "debug.jsonl"
        self.enterContext(patch.object(debug_log, "DEBUG_LOG", self.log))
        checks._crash_notes.update(hour=None, count=0)
        checks._cell_row_cache.clear()

    def entries(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines() if line]

    def test_crash_is_read_again_with_a_wider_margin(self):
        sizes = []

        def fake_run(command, *, input, **options):
            with Image.open(io.BytesIO(input)) as picture:
                sizes.append(picture.size)
            if len(sizes) == 1:
                raise subprocess.CalledProcessError(-8, command)
            return subprocess.CompletedProcess(command, 0, stdout=b"7\n", stderr=b"")

        with patch.object(checks.subprocess, "run", fake_run):
            text = checks.run_tesseract(png_of(digit_crop()), (40, 60), 10, 5)
        self.assertEqual("7", text)
        self.assertEqual([(40, 60), (56, 76)], sizes)
        crash, = self.entries()
        self.assertEqual("ocr_crash", crash["kind"])
        self.assertEqual("ok", crash["retry"])
        self.assertEqual(8, crash["signal"])

    def test_every_margin_crashing_counts_as_unread(self):
        calls = []

        def fake_run(command, **options):
            calls.append(command)
            raise subprocess.CalledProcessError(-8, command)

        with patch.object(checks.subprocess, "run", fake_run):
            text = checks.run_tesseract(png_of(digit_crop()), (40, 60), 7, 5)
        self.assertEqual("", text)
        self.assertEqual(1 + len(checks.CRASH_RETRY_MARGINS), len(calls))
        crash, = self.entries()
        self.assertEqual("crash", crash["retry"])

    def test_undecodable_picture_is_not_retried(self):
        calls = []

        def fake_run(command, **options):
            calls.append(command)
            raise subprocess.CalledProcessError(-8, command)

        with patch.object(checks.subprocess, "run", fake_run):
            self.assertEqual("", checks.run_tesseract(b"not a png", (10, 10), 7, 5))
        self.assertEqual(1, len(calls))
        self.assertEqual("crash", self.entries()[0]["retry"])

    def test_error_exit_during_retry_still_raises(self):
        answers = iter([-8, 1])

        def fake_run(command, **options):
            raise subprocess.CalledProcessError(next(answers), command)

        with patch.object(checks.subprocess, "run", fake_run):
            with self.assertRaises(subprocess.CalledProcessError):
                checks.run_tesseract(png_of(digit_crop()), (40, 60), 7, 5)

    def test_margin_is_white_and_keeps_the_mode(self):
        for mode in ("L", "RGB"):
            wider = checks.with_margin(png_of(digit_crop().convert(mode)), 8)
            with Image.open(io.BytesIO(wider)) as picture:
                self.assertEqual((56, 76), picture.size)
                self.assertEqual(mode, picture.mode)
                corner = picture.getpixel((0, 0))
                self.assertEqual(255 if mode == "L" else (255, 255, 255), corner)
