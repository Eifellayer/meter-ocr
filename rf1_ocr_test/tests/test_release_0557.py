"""0.5.57: figures of every check (OCR starts, processor time, memory); grouped lists in settings and tools."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Thread
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_cost  # noqa: E402
import checks  # noqa: E402
import i18n  # noqa: E402
import panel  # noqa: E402
import system_monitor  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def fake_times(seconds):
    return lambda: SimpleNamespace(user=seconds, system=0.0, children_user=0.0, children_system=0.0)


class CheckCostTests(TestCase):
    def test_counts_starts_and_time_between_begin_and_finish(self):
        with check_cost.ocr_run():
            pass
        start = check_cost.begin(times=fake_times(10.0), clock=lambda: 100.0)
        for _ in range(3):
            with check_cost.ocr_run():
                pass
        with TemporaryDirectory() as folder:
            proc = Path(folder)
            (proc / "self").mkdir()
            (proc / "self" / "status").write_text("Name:\tpython3\nVmHWM:\t  204800 kB\nVmRSS:\t  102400 kB\n")
            (proc / "meminfo").write_text("MemTotal: 4096000 kB\nMemAvailable: 2048000 kB\n")
            (proc / "loadavg").write_text("0.75 0.60 0.50 1/200 1234\n")
            cost = check_cost.finish(start, proc=proc, times=fake_times(14.25), clock=lambda: 112.34)
        self.assertEqual(3, cost["ocr_starts"])
        self.assertEqual(12.3, cost["seconds"])
        self.assertEqual(4.2, cost["processor_seconds"])
        self.assertEqual(1, cost["ocr_parallel"])
        self.assertEqual(100, cost["memory_mb"])
        self.assertEqual(200, cost["memory_peak_mb"])
        self.assertEqual(2000, cost["available_mb"])
        self.assertEqual(0.75, cost["load"])
        self.assertEqual("automatic", check_cost.last()["kind"])
        self.assertEqual(3, check_cost.last()["ocr_starts"])

    def test_a_failed_run_still_counts_and_frees_its_place(self):
        start = check_cost.begin()
        with self.assertRaises(OSError):
            with check_cost.ocr_run():
                raise OSError("engine missing")
        cost = check_cost.finish(start, proc=Path("/nonexistent"))
        self.assertEqual(1, cost["ocr_starts"])
        self.assertEqual(1, cost["ocr_parallel"])
        self.assertNotIn("memory_mb", cost)
        self.assertEqual(0, check_cost.begin()["starts"] - check_cost.total_starts())

    def test_parallel_runs_are_seen_as_parallel(self):
        start = check_cost.begin()
        together = Barrier(3)

        def work():
            with check_cost.ocr_run():
                together.wait(timeout=5)

        threads = [Thread(target=work) for _ in range(3)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(3, check_cost.finish(start)["ocr_parallel"])
        # The next check starts with a fresh peak.
        self.assertEqual(0, check_cost.finish(check_cost.begin())["ocr_parallel"])

    def test_finish_without_a_start_is_harmless(self):
        self.assertIsNone(check_cost.finish(None))

    def test_every_engine_start_of_a_read_is_counted(self):
        calls = []

        def fake_run(command, **options):
            calls.append(command)
            return subprocess.CompletedProcess(command, 0, stdout=b"7\n", stderr=b"")

        start = check_cost.begin()
        with patch.object(checks.subprocess, "run", fake_run):
            digit = Image.new("L", (40, 60), 255)
            digit.paste(0, (16, 10, 24, 50))  # a dark stroke: a flat crop is no longer read (0.7.42)
            value = checks.read_register(digit, False, 1, force_polarity=True)
        self.assertEqual("7", value)
        self.assertEqual(len(calls), check_cost.finish(start)["ocr_starts"])
        self.assertGreaterEqual(len(calls), 3)


class WiringTests(TestCase):
    def test_system_load_reports_the_last_check(self):
        check_cost.finish(check_cost.begin(), kind="manual")
        sample = system_monitor.snapshot()
        self.assertEqual("manual", sample["last_check"]["kind"])
        self.assertIn("ocr_starts_total", sample)

    def test_the_check_writes_its_cost_to_the_debug_log(self):
        source = (ROOT / "run.py").read_text(encoding="utf-8")
        self.assertIn("check_started = check_cost.begin()", source)
        self.assertIn("cost=check_cost.finish(check_started", source)
        self.assertIn("with check_cost.ocr_run():", (ROOT / "orientation_check.py").read_text(encoding="utf-8"))

    def test_the_tools_page_shows_the_last_check_in_both_languages(self):
        self.assertIn('id="system-last-check"', panel.PAGE)
        self.assertIn("function checkCostText(cost)", panel.PAGE)
        self.assertIn("Last check", i18n.translate_page(panel.PAGE))

    def test_new_module_is_in_the_image(self):
        self.assertIn(" check_cost.py ", (ROOT / "Dockerfile").read_text(encoding="utf-8"))


class GroupedListTests(TestCase):
    def test_settings_and_tools_are_lists_with_large_rows(self):
        style = panel.PAGE.split("</style>")[1]
        self.assertIn("#settings > .settings-item > summary{{min-height:3.75rem", style)
        self.assertIn("#tools-panel > details:not(#recognition-tools) > summary{{justify-content:space-between;min-height:3.75rem",
                      style)
        self.assertIn("@media(pointer:coarse)", style)
