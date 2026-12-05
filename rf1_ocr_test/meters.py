"""Several meters in one app (0.7.0).

The first meter runs in the main process exactly as before. Every further meter is the same
program started again with its own number: own data folder, own sensors, own internal port.
The main process starts and watches these processes and passes web requests under ``/z<n>/``
on to them, so the web interface of every meter is reached through the one app page.
"""
from __future__ import annotations

import html
import http.client
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from threading import Event, Lock, Thread

from app_channel import MAX_SLOTS, PANEL_PORT, SHARED_ROOT, SLOT

REGISTRY = Path(f"{SHARED_ROOT}/zaehler.json")
NAME = re.compile(r"[^\x00-\x1f<>\"'&]{1,30}")
PROXY_PATH = re.compile(r"/z([2-9])(/.*)?")
RESTART_SECONDS = 15
PROXY_TIMEOUT = 120
MAX_PROXY_BODY = 12_000_000
HOP_HEADERS = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te",
               "trailers", "transfer-encoding", "upgrade", "content-length", "host"}
_lock = Lock()


def default_name(slot):
    return f"Zähler {slot}"


def load(path=None):
    """All meters as ``[{"slot": 1, "name": ...}, ...]``; the first one always exists."""
    path = REGISTRY if path is None else path
    names = {1: default_name(1)}
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
        for entry in stored.get("meters", []):
            if not isinstance(entry, dict):
                continue
            slot, name = entry.get("slot"), entry.get("name", "")
            if type(slot) is int and 1 <= slot <= MAX_SLOTS and isinstance(name, str):
                names[slot] = name if NAME.fullmatch(name) else default_name(slot)
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    return [{"slot": slot, "name": names[slot]} for slot in sorted(names)]


def _save(meters, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps({"meters": meters}, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


def clean_name(name, slot):
    name = " ".join(str(name).split())[:30]
    return name if NAME.fullmatch(name) else default_name(slot)


def add(name="", path=None):
    """Register a further meter and return its number, or None when all places are taken."""
    path = REGISTRY if path is None else path
    with _lock:
        meters = load(path)
        used = {meter["slot"] for meter in meters}
        free = [slot for slot in range(2, MAX_SLOTS + 1) if slot not in used]
        if not free:
            return None
        slot = free[0]
        meters.append({"slot": slot, "name": clean_name(name, slot)})
        _save(sorted(meters, key=lambda meter: meter["slot"]), path)
        return slot


def rename(slot, name, path=None):
    path = REGISTRY if path is None else path
    with _lock:
        meters = load(path)
        for meter in meters:
            if meter["slot"] == slot:
                meter["name"] = clean_name(name, slot)
                _save(meters, path)
                return True
        return False


def remove(slot, path=None, root=None):
    """Take a further meter out of the app. Its data folder is kept under another name."""
    path = REGISTRY if path is None else path
    root = Path(SHARED_ROOT) if root is None else root
    if slot == 1:
        return False
    with _lock:
        meters = load(path)
        kept = [meter for meter in meters if meter["slot"] != slot]
        if len(kept) == len(meters):
            return False
        _save(kept, path)
    folder = root / f"zaehler-{slot}"
    if folder.exists():
        try:
            folder.rename(root / f"zaehler-{slot}-entfernt-{int(time.time())}")
        except OSError:
            pass
    return True


class Children:
    """Starts one process per further meter and restarts it when it ends."""

    def __init__(self, program="/run.py", path=None):
        self.program, self.path = program, path
        self.processes, self.started = {}, {}
        self.stopping = Event()
        self.lock = Lock()

    def _start(self, slot):
        Path(f"{SHARED_ROOT}/zaehler-{slot}").mkdir(parents=True, exist_ok=True)
        environment = {**os.environ, "AMR_ZAEHLER": str(slot)}
        self.processes[slot] = subprocess.Popen([sys.executable, "-u", self.program], env=environment)
        self.started[slot] = time.monotonic()
        print(f"Zähler {slot} gestartet")

    def sync(self):
        """Bring the running processes in line with the saved list of meters."""
        if self.stopping.is_set():
            return
        wanted = {meter["slot"] for meter in load(self.path)} - {1}
        with self.lock:
            for slot in list(self.processes):
                if slot not in wanted:
                    self._stop(slot)
            for slot in sorted(wanted):
                process = self.processes.get(slot)
                if process is None:
                    self._start(slot)
                elif process.poll() is not None and time.monotonic() - self.started[slot] >= RESTART_SECONDS:
                    print(f"Zähler {slot} wurde beendet (Code {process.returncode}) und startet neu")
                    self._start(slot)

    def _stop(self, slot):
        process = self.processes.pop(slot, None)
        self.started.pop(slot, None)
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()

    def stop_all(self):
        self.stopping.set()
        with self.lock:
            for slot in list(self.processes):
                self._stop(slot)

    def watch(self):
        def loop():
            while not self.stopping.wait(5):
                try:
                    self.sync()
                except Exception as error:  # the first meter must keep running whatever happens here
                    print(f"Weitere Zähler konnten nicht geprüft werden: {type(error).__name__}")
        self.sync()
        Thread(target=loop, name="weitere-zaehler", daemon=True).start()


def proxy_target(path):
    """``(slot, path for that meter)`` for a request under ``/z<n>/``, else None."""
    match = PROXY_PATH.fullmatch(path.split("?", 1)[0])
    if not match:
        return None
    slot = int(match.group(1))
    rest = path[len(f"/z{slot}"):]
    return slot, rest


def proxy(handler, slot, rest, method, registered=None):
    """Pass the request of ``handler`` on to the process of meter ``slot`` and send its answer back."""
    registered = {meter["slot"] for meter in load()} if registered is None else registered
    if slot not in registered or slot == 1:
        handler.send_error(404)
        return
    if not rest:
        handler.send_response(303)
        handler.send_header("Location", f"z{slot}/")
        handler.send_header("Content-Length", "0")
        handler.end_headers()
        return
    try:
        length = int(handler.headers.get("Content-Length", "0") or 0)
    except ValueError:
        length = -1
    if not 0 <= length <= MAX_PROXY_BODY:
        handler.send_error(413)
        return
    body = handler.rfile.read(length) if length else None
    headers = {key: value for key, value in handler.headers.items() if key.lower() not in HOP_HEADERS}
    connection = http.client.HTTPConnection("127.0.0.1", PANEL_PORT + slot, timeout=PROXY_TIMEOUT)
    try:
        connection.request(method, rest, body=body, headers=headers)
        answer = connection.getresponse()
        content = answer.read(MAX_PROXY_BODY + 1)
        if len(content) > MAX_PROXY_BODY:
            raise ValueError("Antwort zu groß")
        handler.send_response(answer.status)
        for key, value in answer.getheaders():
            if key.lower() not in HOP_HEADERS and key.lower() not in ("server", "date"):
                handler.send_header(key, value)
        handler.send_header("Content-Length", str(len(content)))
        handler.end_headers()
        if method != "HEAD":
            handler.wfile.write(content)
    except (OSError, ValueError, http.client.HTTPException):
        message = ("<!doctype html><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width\">"
                   "<title>Zähler startet</title><meta http-equiv=\"refresh\" content=\"5\">"
                   "<body style=\"font:1rem system-ui;max-width:40rem;margin:2rem auto;padding:0 1rem\">"
                   f"<p>Zähler {slot} startet gerade. Die Seite lädt in ein paar Sekunden neu.</p>"
                   "<p><a href=\"../\">Zurück zum ersten Zähler</a></p>").encode("utf-8")
        handler.send_response(503)
        handler.send_header("Content-Type", "text/html; charset=utf-8")
        handler.send_header("Content-Length", str(len(message)))
        handler.send_header("Cache-Control", "no-store")
        handler.end_headers()
        handler.wfile.write(message)
    finally:
        connection.close()


BAR_STYLE = (
    "<style>.meter-bar{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem;margin:.2rem 0 .9rem}"
    ".meter-bar a,.meter-bar summary{display:inline-flex;align-items:center;min-height:2.4rem;padding:.2rem .9rem;"
    "border:1px solid var(--line,#c9ced6);border-radius:99px;text-decoration:none;color:inherit;font-size:.92rem;cursor:pointer}"
    ".meter-bar a[aria-current=page]{background:var(--accent,#1565c0);border-color:var(--accent,#1565c0);color:#fff;font-weight:600}"
    ".meter-bar details{flex:1 1 100%}.meter-bar details[open] summary{margin-bottom:.6rem}"
    ".meter-bar summary{list-style:none;width:max-content}.meter-bar summary::-webkit-details-marker{display:none}"
    ".meter-manage form{display:flex;flex-wrap:wrap;gap:.5rem;align-items:flex-end;margin:0 0 .6rem}"
    ".meter-manage label{display:flex;flex-direction:column;font-size:.85rem;gap:.2rem}"
    ".meter-manage input[type=text]{min-height:2.4rem;padding:.2rem .6rem}"
    ".meter-manage p{margin:.2rem 0 .7rem;font-size:.88rem}</style>")


def bar(current, csrf, english=False, meters=None):
    """The row with one button per meter, shown under the page header of every meter."""
    meters = load() if meters is None else meters
    text = (lambda german, other: other if english else german)

    def link(slot):
        if current == 1:
            return "./" if slot == 1 else f"z{slot}/"
        return "../" if slot == 1 else ("./" if slot == current else f"../z{slot}/")

    parts = [BAR_STYLE, f'<nav class="meter-bar" id="meter-bar" aria-label="{text("Zähler", "Meters")}">']
    for meter in meters:
        mark = ' aria-current="page"' if meter["slot"] == current else ""
        parts.append(f'<a href="{link(meter["slot"])}"{mark}>{html.escape(meter["name"])}</a>')
    if current != 1:
        parts.append(f'<a href="../#meter-manage">{text("Zähler verwalten", "Manage meters")}</a></nav>')
        return "".join(parts)
    parts.append(f'<details id="meter-manage" class="meter-manage"><summary>{text("Zähler verwalten", "Manage meters")}</summary>')
    parts.append("<p>" + text(
        "Jeder Zähler hat seine eigene Kamera, eigene Einstellungen und eigene Sensoren in Home Assistant. "
        "Ein neuer Zähler startet mit dem Einrichtungsassistenten.",
        "Every meter has its own camera, its own settings and its own sensors in Home Assistant. "
        "A new meter starts with the setup assistant.") + "</p>")
    for meter in meters:
        slot, name = meter["slot"], html.escape(meter["name"])
        parts.append(
            f'<form method="post" action="zaehler-verwalten"><input type="hidden" name="csrf" value="{csrf}">'
            f'<input type="hidden" name="slot" value="{slot}">'
            f'<label>{text("Name", "Name")} ({text("Zähler", "meter")} {slot})'
            f'<input type="text" name="name" value="{name}" maxlength="30" required></label>'
            f'<button type="submit" name="action" value="rename">{text("Umbenennen", "Rename")}</button>'
            + (f'<button type="submit" name="action" value="remove" class="secondary" '
               f'onclick="return confirm(\'{text("Diesen Zähler aus der App entfernen? Seine Sensoren liefern dann keine Werte mehr.", "Remove this meter from the app? Its sensors then stop delivering values.")}\')">'
               f'{text("Entfernen", "Remove")}</button>' if slot != 1 else "")
            + "</form>")
    if len(meters) < MAX_SLOTS:
        parts.append(
            f'<form method="post" action="zaehler-verwalten"><input type="hidden" name="csrf" value="{csrf}">'
            f'<label>{text("Weiterer Zähler", "Further meter")}'
            f'<input type="text" name="name" maxlength="30" placeholder="{text("z. B. Wasser", "e.g. Water")}" required></label>'
            f'<button type="submit" name="action" value="add">{text("Zähler hinzufügen", "Add meter")}</button></form>')
    parts.append("</details></nav>")
    return "".join(parts)


def with_bar(content, csrf, current=SLOT):
    """Put the meter row under the header of a finished page (bytes in, bytes out)."""
    marker = b"</header>"
    position = content.find(marker)
    if position < 0 or b'id="meter-bar"' in content:
        return content
    english = b'<html lang="en"' in content[:300]
    position += len(marker)
    return content[:position] + bar(current, csrf, english).encode("utf-8") + content[position:]
