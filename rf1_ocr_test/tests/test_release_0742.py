"""0.7.42: a Tesseract run that ends by a signal counts as one unread variant; empty crops are not read."""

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
import orientation_check  # noqa: E402


def digit_crop():
    picture = Image.new("L", (40, 60), 255)
    picture.paste(0, (16, 10, 24, 50))
    return picture


class OcrCrashTests(TestCase):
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

    def test_crashed_variant_is_skipped_and_the_others_still_decide(self):
        answers = iter(["crash", "7", "7", "7", "7", "7"])

        def fake_run(command, **options):
            if next(answers) == "crash":
                raise subprocess.CalledProcessError(-8, command)
            return subprocess.CompletedProcess(command, 0, stdout=b"7\n", stderr=b"")

        with patch.object(checks.subprocess, "run", fake_run):
            value = checks.read_register(digit_crop(), False, 1, force_polarity=True)
        self.assertEqual("7", value)
        crashes = [entry for entry in self.entries() if entry.get("kind") == "ocr_crash"]
        self.assertEqual(1, len(crashes))
        self.assertEqual(8, crashes[0]["signal"])
        self.assertEqual(10, crashes[0]["psm"])
        self.assertEqual(2, len(crashes[0]["size"]))

    def test_error_exit_without_signal_still_raises(self):
        def fake_run(command, **options):
            raise subprocess.CalledProcessError(1, command)

        with patch.object(checks.subprocess, "run", fake_run):
            with self.assertRaises(subprocess.CalledProcessError):
                checks.run_tesseract(b"", (10, 10), 7, 5)
        self.assertEqual([], self.entries())

    def test_flat_or_tiny_crops_are_not_handed_to_tesseract(self):
        self.assertFalse(checks.ocr_worth_running(Image.new("L", (40, 60), 255)))
        self.assertFalse(checks.ocr_worth_running(Image.new("L", (3, 60), 0)))
        tiny = Image.new("L", (60, 3), 255)
        tiny.putpixel((5, 1), 0)
        self.assertFalse(checks.ocr_worth_running(tiny))
        self.assertTrue(checks.ocr_worth_running(digit_crop()))
        with patch.object(checks.subprocess, "run") as process:
            self.assertIsNone(checks.read_register(Image.new("L", (40, 60), 128), False, 1))
        process.assert_not_called()

    def test_cell_row_survives_a_crash(self):
        register = Image.new("L", (90, 60), 255)
        for left in (10, 40, 70):
            register.paste(0, (left, 10, left + 6, 50))
        boxes = [(2, 0, 28, 60), (32, 0, 58, 60), (62, 0, 88, 60)]
        answers = iter(["crash", "123", "123"])

        def fake_run(command, **options):
            if next(answers, "123") == "crash":
                raise subprocess.CalledProcessError(-8, command)
            return subprocess.CompletedProcess(command, 0, stdout=b"123\n", stderr=b"")

        with patch.object(checks.subprocess, "run", fake_run):
            row = checks.read_cell_row(register, boxes, False, force_polarity=True)
        self.assertEqual("123", row)
        self.assertEqual(1, sum(entry.get("kind") == "ocr_crash" for entry in self.entries()))

    def test_crash_notes_are_capped_per_hour(self):
        for _ in range(checks.MAX_CRASH_NOTES_PER_HOUR + 5):
            checks.note_ocr_crash(-8, (10, 10), 7, clock=lambda: 7200.0)
        self.assertEqual(checks.MAX_CRASH_NOTES_PER_HOUR, len(self.entries()))
        checks.note_ocr_crash(-8, (10, 10), 7, clock=lambda: 10800.0)
        self.assertEqual(checks.MAX_CRASH_NOTES_PER_HOUR + 1, len(self.entries()))

    def test_orientation_check_reports_a_crash(self):
        def fake_run(command, **options):
            return subprocess.CompletedProcess(command, -8, stdout=b"", stderr=b"")

        with patch.object(orientation_check.subprocess, "run", fake_run):
            self.assertEqual({"error": "crash"}, orientation_check.osd(digit_crop()))
        self.assertEqual(0, self.entries()[0]["psm"])
