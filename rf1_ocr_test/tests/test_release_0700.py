"""0.7.0: several meters in one app."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app_channel
import meters


class Registry(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "zaehler.json"

    def test_first_meter_always_exists(self):
        self.assertEqual(meters.load(self.path), [{"slot": 1, "name": "Zähler 1"}])

    def test_add_rename_remove(self):
        self.assertEqual(meters.add("Wasser", self.path), 2)
        self.assertEqual(meters.add("  Strom   oben ", self.path), 3)
        self.assertTrue(meters.rename(1, "Gas", self.path))
        self.assertEqual([m["name"] for m in meters.load(self.path)], ["Gas", "Wasser", "Strom oben"])
        (self.root / "zaehler-2").mkdir()
        (self.root / "zaehler-2" / "kontrollmessung.json").write_text("{}")
        self.assertTrue(meters.remove(2, self.path, self.root))
        self.assertEqual([m["slot"] for m in meters.load(self.path)], [1, 3])
        self.assertFalse((self.root / "zaehler-2").exists())
        kept = list(self.root.glob("zaehler-2-entfernt-*"))
        self.assertEqual(len(kept), 1, "the data of a removed meter is kept under another name")
        self.assertEqual(meters.add("Wasser neu", self.path), 2, "a new meter in that place starts empty")

    def test_first_meter_cannot_be_removed_and_places_are_limited(self):
        self.assertFalse(meters.remove(1, self.path, self.root))
        for _ in range(app_channel.MAX_SLOTS - 1):
            self.assertIsNotNone(meters.add("x", self.path))
        self.assertIsNone(meters.add("zu viel", self.path))

    def test_names_cannot_carry_markup(self):
        meters.add("<script>alert(1)</script>", self.path)
        self.assertEqual(meters.load(self.path)[1]["name"], "Zähler 2")
        self.path.write_text(json.dumps({"meters": [{"slot": 2, "name": "a\"b"}, {"slot": 9, "name": "x"}, "kaputt"]}))
        self.assertEqual(meters.load(self.path), [{"slot": 1, "name": "Zähler 1"}, {"slot": 2, "name": "Zähler 2"}])


class Identity(TestCase):
    def identity(self, value):
        code = ("import app_channel as a, run, debug_log, shadow_log, pulses;"
                "print(a.SLOT, a.NAMESPACE, a.DATA_ROOT, a.PANEL_ADDRESS, run.HISTORY, run.OCR_ENTITY, run.DESTINATION,"
                " debug_log.DEBUG_LOG, shadow_log.SHADOW_LOG, pulses.PULSE_SETTINGS, run.OPTIONS, a.CHECK_ENTITY)")
        environment = {**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)}
        environment.pop("AMR_ZAEHLER", None)
        if value is not None:
            environment["AMR_ZAEHLER"] = value
        return subprocess.run([sys.executable, "-c", code], env=environment, capture_output=True, text=True,
                              check=True, cwd=Path(__file__).resolve().parents[1]).stdout.strip()

    def test_first_meter_keeps_every_name_and_path(self):
        expected = ("1 rf1 /data ('0.0.0.0', 8099) /data/kontrollmessung.json sensor.rf1_ocr_zaehlerstand "
                    "/media/rf1/kontrollbild.jpg /data/debug-protokoll.jsonl /data/schattenmodus-protokoll.jsonl "
                    "/data/impulszaehler.json /data/options.json sensor.rf1_pruefstatus")
        self.assertEqual(self.identity(None), expected)
        for odd in ("", "0", "99", "abc"):
            self.assertEqual(self.identity(odd), expected, odd)

    def test_further_meter_has_its_own_names_and_paths(self):
        self.assertEqual(
            self.identity("2"),
            "2 rf1_z2 /data/zaehler-2 ('127.0.0.1', 8101) /data/zaehler-2/kontrollmessung.json "
            "sensor.rf1_z2_ocr_zaehlerstand /media/rf1_z2/kontrollbild.jpg /data/zaehler-2/debug-protokoll.jsonl "
            "/data/zaehler-2/schattenmodus-protokoll.jsonl /data/zaehler-2/impulszaehler.json /data/options.json "
            "sensor.rf1_z2_pruefstatus")


class Bar(TestCase):
    METERS = [{"slot": 1, "name": "Gas"}, {"slot": 2, "name": "Wasser & mehr"}]

    def test_links_from_first_and_further_meter(self):
        first = meters.bar(1, "TOKEN", meters=self.METERS)
        self.assertIn('<a href="./" aria-current="page">Gas</a>', first)
        self.assertIn('<a href="z2/">Wasser &amp; mehr</a>', first)
        self.assertIn('action="zaehler-verwalten"', first)
        self.assertEqual(first.count('value="remove"'), 1, "only further meters can be removed")
        second = meters.bar(2, "TOKEN", meters=self.METERS)
        self.assertIn('<a href="../">Gas</a>', second)
        self.assertIn('<a href="./" aria-current="page">Wasser &amp; mehr</a>', second)
        self.assertNotIn("zaehler-verwalten", second, "only the first meter manages the list")
        self.assertNotIn("TOKEN", second)

    def test_bar_goes_under_the_header_once(self):
        with patch.object(meters, "load", return_value=self.METERS):
            page = meters.with_bar(b"<html lang=\"en\"><header>x</header><main></main>", "T", current=1)
            self.assertIn(b"</header><style>.meter-bar", page)
            self.assertIn(b"Manage meters", page)
            self.assertEqual(meters.with_bar(page, "T", current=1), page)
            self.assertEqual(meters.with_bar(b"<p>kein Kopf</p>", "T", current=1), b"<p>kein Kopf</p>")


class Proxy(TestCase):
    def test_target(self):
        self.assertEqual(meters.proxy_target("/z2/"), (2, "/"))
        self.assertEqual(meters.proxy_target("/z3/aktuell.jpg?v=1"), (3, "/aktuell.jpg?v=1"))
        self.assertEqual(meters.proxy_target("/z2"), (2, ""))
        for other in ("/", "/z1/", "/zaehler-verwalten", "/z22/", "/zz/"):
            self.assertIsNone(meters.proxy_target(other), other)

    def test_request_reaches_the_other_meter(self):
        seen = []

        class Child(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def answer(self):
                length = int(self.headers.get("Content-Length", "0"))
                seen.append((self.command, self.path, self.rfile.read(length), self.headers.get("X-Remote-User-Id")))
                body = b"hallo"
                self.send_response(303 if self.command == "POST" else 200)
                if self.command == "POST":
                    self.send_header("Location", "./")
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            do_GET = do_POST = answer

        child = ThreadingHTTPServer(("127.0.0.1", 0), Child)
        Thread(target=child.serve_forever, daemon=True).start()
        self.addCleanup(child.server_close)
        self.addCleanup(child.shutdown)

        class Parent(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle_any(self):
                meters.proxy(self, *meters.proxy_target(self.path), self.command, registered={1, 2})
            do_GET = do_POST = handle_any

        parent = ThreadingHTTPServer(("127.0.0.1", 0), Parent)
        Thread(target=parent.serve_forever, daemon=True).start()
        self.addCleanup(parent.server_close)
        self.addCleanup(parent.shutdown)
        base = f"http://127.0.0.1:{parent.server_port}"
        with patch.object(meters, "PANEL_PORT", child.server_port - 2):
            with urlopen(Request(base + "/z2/seite?x=1", headers={"X-Remote-User-Id": "a" * 32})) as reply:
                self.assertEqual(reply.read(), b"hallo")
            self.assertEqual(seen[-1], ("GET", "/seite?x=1", b"", "a" * 32))
            import http.client
            connection = http.client.HTTPConnection("127.0.0.1", parent.server_port)
            connection.request("POST", "/z2/automatik", body=b"csrf=abc", headers={"Content-Type": "application/x-www-form-urlencoded"})
            answer = connection.getresponse()
            self.assertEqual((answer.status, answer.getheader("Location")), (303, "./"))
            answer.read()
            self.assertEqual(seen[-1][:3], ("POST", "/automatik", b"csrf=abc"))
            connection.request("GET", "/z2")
            answer = connection.getresponse()
            self.assertEqual((answer.status, answer.getheader("Location")), (303, "z2/"))
            answer.read()
            connection.request("GET", "/z3/")
            answer = connection.getresponse()
            self.assertEqual(answer.status, 404, "a meter that is not registered is not reachable")
            answer.read()
            connection.close()
        with patch.object(meters, "PANEL_PORT", 1):
            with self.assertRaises(HTTPError) as error:
                urlopen(base + "/z2/")
            self.assertEqual(error.exception.code, 503)
            self.assertIn("startet gerade", error.exception.read().decode())


import io
import math

from PIL import Image, ImageDraw

import pointer_dials


def dial_picture(value, turn=0, *, dials=4, light=(235, 240, 235), size=(640, 480)):
    """A water meter face with red pointers showing ``value`` (e.g. 0.1292), turned by ``turn`` degrees."""
    image = Image.new("RGB", size, light)
    draw = ImageDraw.Draw(image)
    middle = (size[0] // 2, size[1] // 2 - 20)
    draw.rectangle((middle[0] - 110, middle[1] - 95, middle[0] + 60, middle[1] - 55), outline=(40, 40, 40), width=3)
    # Dials on an arc below the rollers, the coarsest at the right.
    places = [30, 80, 130, 180][:dials]
    remaining = value
    for index, place in enumerate(places):
        shown = (remaining * 10) % 10
        remaining = remaining * 10 - int(remaining * 10 + 1e-9)
        if index == len(places) - 1:
            # The finest pointer stands between two numbers, as it does most of the time.
            shown = int(shown + 1e-6) + .5
        centre = (middle[0] + 150 * math.cos(math.radians(place)), middle[1] + 150 * math.sin(math.radians(place)))
        draw.ellipse((centre[0] - 34, centre[1] - 34, centre[0] + 34, centre[1] + 34), outline=(60, 60, 60), width=2)
        angle = math.radians(shown * 36)
        tip = (centre[0] + 27 * math.sin(angle), centre[1] - 27 * math.cos(angle))
        left = (centre[0] + 9 * math.cos(angle), centre[1] + 9 * math.sin(angle))
        right = (centre[0] - 9 * math.cos(angle), centre[1] - 9 * math.sin(angle))
        draw.ellipse((centre[0] - 9, centre[1] - 9, centre[0] + 9, centre[1] + 9), fill=(190, 30, 30))
        draw.polygon((left, tip, right), fill=(190, 30, 30))
    if turn:
        # The app later turns the picture clockwise by ``turn`` to get the numbers upright.
        image = image.rotate(turn, resample=Image.Resampling.BICUBIC, fillcolor=(20, 20, 20))
    return image


class PointerDials(TestCase):
    def test_reads_decimals_from_four_pointers(self):
        for value in (0.1292, 0.5050, 0.9998, 0.0001, 0.3789, 0.7421):
            reading = pointer_dials.read(dial_picture(value))
            self.assertIsNotNone(reading, value)
            self.assertEqual("".join(map(str, reading["digits"])), f"{value:.4f}"[2:], value)
            self.assertTrue(reading["clockwise"])

    def test_turned_camera_and_green_light(self):
        for turn in (62, -35, 180):
            reading = pointer_dials.read(dial_picture(0.4263, turn, light=(120, 150, 60)), upright=turn)
            self.assertIsNotNone(reading, turn)
            self.assertEqual(reading["digits"], [4, 2, 6, 3], turn)

    def test_three_dials_and_no_dials(self):
        self.assertEqual(pointer_dials.read(dial_picture(0.618, dials=3))["digits"], [6, 1, 8])
        self.assertIsNone(pointer_dials.read(Image.new("RGB", (320, 240), (200, 200, 200))))
        self.assertIsNone(pointer_dials.read(dial_picture(0.5, dials=1)), "one pointer alone is no register")

    def test_finer_dial_decides_between_two_numbers(self):
        # The coarse pointer stands a little short of the 3 while the next dial has just passed 0.
        self.assertEqual(pointer_dials.digits_of([2.96, 0.2, 2.5]), [3, 0, 2])
        self.assertEqual(pointer_dials.digits_of([3.05, 9.8, 8.1]), [2, 9, 8])

    def test_rollers_and_pointers_together(self):
        reading = {"fraction": 0.129, "digits": [1, 2, 9]}
        self.assertEqual(pointer_dials.combine(501, reading), 501.129)
        self.assertIsNone(pointer_dials.combine(None, reading))
        late = {"fraction": 0.97, "digits": [9, 7]}
        self.assertEqual(pointer_dials.combine(502, late, previous=501.9), 501.97, "roller already shows the next number")
        early = {"fraction": 0.03, "digits": [0, 3]}
        self.assertEqual(pointer_dials.combine(501, early, previous=501.98), 502.03, "roller not turned yet")
        self.assertEqual(pointer_dials.combine(505, reading, previous=501.2), 505.129, "real consumption is kept")


class PointerSensors(TestCase):
    def jpeg(self, value, turn=0):
        content = io.BytesIO()
        dial_picture(value, turn).save(content, "JPEG", quality=90)
        return content.getvalue()

    def test_water_meter_publishes_precise_reading(self):
        import run
        sent = []
        history = {}
        rules = {"meter_kind": "water", "rotation": 20, "rotation_fine": 0}
        with patch.object(run.debug_log, "record"):
            note = run.pointer_reading(history, self.jpeg(0.1292, 20), rules, "00501", "TOKEN", "2026-12-05T12:00:00",
                                       publish=lambda url, payload, token: sent.append((url.rsplit("/", 1)[1], payload)))
            self.assertEqual(note, "Mit Zeigern: 501.1292 m³.")
            self.assertEqual([entity for entity, _ in sent], [run.POINTER_ENTITY, run.PRECISE_ENTITY])
            self.assertEqual(sent[0][1]["state"], "0.1292")
            self.assertEqual(sent[1][1]["state"], "501.1292")
            self.assertEqual(sent[1][1]["attributes"]["device_class"], "water")
            self.assertEqual(history["pointer_reading"]["dials"], 4)
            sent.clear()
            note = run.pointer_reading(history, self.jpeg(0.1, 20), rules, "00501", "TOKEN", "t", publish=lambda *a: sent.append(a))
            self.assertIn("wartet auf die Bestätigung", note)
            self.assertEqual(len(sent), 1, "only the decimals, not a total that went back")
            sent.clear()
            self.assertEqual(run.pointer_reading(history, self.jpeg(0.5), {"meter_kind": "gas"}, "00501", "T", "t",
                                                 publish=lambda *a: sent.append(a)), "")
            self.assertEqual(sent, [], "gas meters are left alone")
            self.assertIn("Rollen nicht sicher", run.pointer_reading({}, self.jpeg(0.25, 20), rules, "0050?", "T", "t",
                                                                      publish=lambda *a: sent.append(a)))

    def test_consumption_sensors_follow_the_kind_of_meter(self):
        import run
        self.assertEqual(run.consumption_words("water"), ("Wasserverbrauch", "water", "mdi:water"))
        self.assertEqual(run.consumption_words("gas"), ("Gasverbrauch", "gas", "mdi:fire"))
        self.assertEqual(run.consumption_words(None)[1], "gas")


class FurtherMeterProcesses(TestCase):
    def test_processes_follow_the_list_of_meters(self):
        import time
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        registry = root / "zaehler.json"
        program = root / "zaehler.py"
        program.write_text("import os, sys, time, pathlib\n"
                           "pathlib.Path(sys.argv[0]).with_name('lief-' + os.environ['AMR_ZAEHLER']).write_text('x')\n"
                           "time.sleep(60)\n")
        with patch.object(meters, "SHARED_ROOT", str(root)):
            children = meters.Children(program=str(program), path=registry)
            self.addCleanup(children.stop_all)
            children.sync()
            self.assertEqual(children.processes, {}, "one meter needs no further process")
            meters.add("Wasser", registry)
            children.sync()
            self.assertEqual(list(children.processes), [2])
            process = children.processes[2]
            for _ in range(50):
                if (root / "lief-2").exists():
                    break
                time.sleep(.1)
            self.assertTrue((root / "lief-2").exists(), "the process gets the number of its meter")
            self.assertTrue((root / "zaehler-2").is_dir())
            children.sync()
            self.assertIs(children.processes[2], process, "a running process is left alone")
            process.kill()
            process.wait()
            children.sync()
            self.assertIs(children.processes[2], process, "no restart loop right after the start")
            children.started[2] -= meters.RESTART_SECONDS
            children.sync()
            self.assertIsNot(children.processes[2], process, "an ended process starts again")
            restarted = children.processes[2]
            meters.remove(2, registry, root)
            children.sync()
            self.assertEqual(children.processes, {})
            self.assertIsNotNone(restarted.poll(), "the process of a removed meter is stopped")
            children.stop_all()
            meters.add("Neu", registry)
            children.sync()
            self.assertEqual(children.processes, {}, "nothing starts while the app is ending")


class PointerPlaces(TestCase):
    KNOWN = [[525, 154], [607, 253], [603, 375], [486, 467]]

    def test_only_the_finest_dials_may_be_missing(self):
        self.assertTrue(pointer_dials.leading_dials([(527, 150), (604, 256), (600, 380)], self.KNOWN))
        self.assertFalse(pointer_dials.leading_dials([(604, 256), (600, 380), (486, 467)], self.KNOWN),
                         "without the coarsest dial every digit would shift")
        self.assertFalse(pointer_dials.leading_dials([(527, 150)], None))

    def test_reading_with_a_dial_missing_keeps_the_known_places(self):
        import run
        sent = []
        publish = lambda url, payload, token: sent.append((url.rsplit("/", 1)[1], payload["state"]))
        rules = {"meter_kind": "water", "rotation": 0}
        history = {}
        full = io.BytesIO()
        dial_picture(0.4263).save(full, "JPEG", quality=90)
        partial = io.BytesIO()
        dial_picture(0.427, dials=3).save(partial, "JPEG", quality=90)
        with patch.object(run.debug_log, "record"):
            self.assertEqual(run.pointer_reading(history, full.getvalue(), rules, "00012", "T", "t1", publish=publish),
                             "Mit Zeigern: 12.4263 m³.")
            self.assertEqual(run.pointer_reading(history, partial.getvalue(), rules, "00012", "T", "t2", publish=publish),
                             "Mit Zeigern: 12.427 m³.")
        self.assertEqual(history["pointer_reading"]["dials"], 4, "the meter still has four dials")
        self.assertEqual(len(history["pointer_reading"]["centres"]), 4)
        self.assertEqual(sent[-1], (run.PRECISE_ENTITY, "12.427"))


class RegisterWithoutDecimals(TestCase):
    def test_last_two_digits_are_never_taken_from_the_known_reading(self):
        import run
        from PIL import Image as Picture
        blank = Picture.new("RGB", (250, 50), (150, 150, 140))
        boxes = [(index * 50, 0, index * 50 + 50, 50) for index in range(5)]
        unreadable = lambda *args, **kwargs: None
        without = run.read_visible_digits(blank, 250, boxes, [], False, "auto", profile=None, whole_digits=5,
                                          fraction_digits=0, prefer_boxes=True, recognize=unreadable,
                                          whole_range=(501, 501))
        self.assertEqual(str(without).replace(",", ".").split(".")[0][-2:], "??",
                         "an empty place in the picture must not read as the known value")


class PointerTotals(TestCase):
    def test_small_steps_are_taken_at_once(self):
        accepted, known = pointer_dials.settle(501.1638, {}, 1000)
        self.assertTrue(accepted)
        accepted, known = pointer_dials.settle(501.2231, known, 2800)
        self.assertEqual((accepted, known["total"]), (True, 501.2231))

    def test_one_misread_pointer_neither_runs_ahead_nor_blocks(self):
        _, known = pointer_dials.settle(501.1638, {}, 0)
        accepted, known = pointer_dials.settle(501.815, known, 1800)
        self.assertFalse(accepted, "a jump of 650 litres in half an hour waits for the next reading")
        self.assertEqual(known["total"], 501.1638)
        accepted, known = pointer_dials.settle(501.2231, known, 3600)
        self.assertEqual((accepted, known["total"]), (True, 501.2231))
        self.assertNotIn("pending", known)

    def test_a_wrong_total_is_corrected_by_two_readings_that_agree(self):
        known = {"total": 501.815, "at": 0}
        accepted, known = pointer_dials.settle(501.2231, known, 1800)
        self.assertFalse(accepted)
        accepted, known = pointer_dials.settle(501.2350, known, 3600)
        self.assertEqual((accepted, known["total"]), (True, 501.235))

    def test_a_real_large_consumption_arrives_one_check_later(self):
        _, known = pointer_dials.settle(12.0, {}, 0)
        accepted, known = pointer_dials.settle(12.4, known, 1800)
        self.assertFalse(accepted)
        accepted, known = pointer_dials.settle(12.6, known, 3600)
        self.assertEqual((accepted, known["total"]), (True, 12.6))

    def test_order_of_the_dials_is_fixed_once_known(self):
        import run
        sent = []
        publish = lambda url, payload, token: sent.append((url.rsplit("/", 1)[1], payload["state"]))
        rules = {"meter_kind": "water", "rotation": 0}
        history = {}
        first = io.BytesIO()
        dial_picture(0.4263).save(first, "JPEG", quality=90)
        with patch.object(run.debug_log, "record") as record:
            run.pointer_reading(history, first.getvalue(), rules, "00012", "T", "t1", publish=publish)
            self.assertEqual(history["pointer_reading"]["layout_votes"], {"0:clockwise": 1})
            run.pointer_reading(history, first.getvalue(), rules, "00012", "T", "t2", publish=publish)
            self.assertEqual(record.call_args.kwargs["fixed"], "0:clockwise")
        shapes = pointer_dials.find_pointers(dial_picture(0.4263))
        free = pointer_dials.read_pointers(shapes)
        fixed = pointer_dials.read_pointers(shapes, layout={"reversed": True, "turn": "clockwise"})
        self.assertEqual(free["layout"], {"reversed": False, "turn": "clockwise"})
        self.assertNotEqual(fixed["digits"], free["digits"], "a fixed layout is used as given")
