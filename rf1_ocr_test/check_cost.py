"""What one check costs: starts of the OCR engine, their time, processor seconds, memory (0.5.57).

Every start of the OCR engine goes through :func:`ocr_run`. A check takes :func:`begin` before
its first picture and :func:`finish` after its verdict; the difference goes to the debug log and
to the system-load section, so that savings can be shown with numbers instead of impressions.
Nothing here raises, and nothing here changes how a check reads.
"""

from contextlib import contextmanager
import os
from pathlib import Path
from threading import Lock
import time

PROC = Path("/proc")
_lock = Lock()
_totals = {"starts": 0, "seconds": 0.0, "running": 0, "peak": 0}
_last = {}
# 0.5.62: outside the self-setup the OCR engine runs one process at a time. Routine checks and
# background work have minutes to spare, and several engines side by side made a small
# computer's fan spin up at every check. The self-setup is waited for and keeps full speed.
_quiet = Lock()
_fast = {"phases": 0}


def fast():
    """True while a self-setup runs: OCR processes may then run side by side."""
    with _lock:
        return _fast["phases"] > 0


@contextmanager
def fast_phase():
    """Mark a stretch of work (the self-setup) that may use all free cores."""
    with _lock:
        _fast["phases"] += 1
    try:
        yield
    finally:
        with _lock:
            _fast["phases"] = max(0, _fast["phases"] - 1)


@contextmanager
def ocr_run():
    """Count one start of the OCR engine and how long it ran, also when it fails.

    Outside a fast phase only one engine runs at a time; the others wait their turn here.
    """
    quiet = not fast()
    if quiet:
        _quiet.acquire()
    started = time.monotonic()
    with _lock:
        _totals["starts"] += 1
        _totals["running"] += 1
        _totals["peak"] = max(_totals["peak"], _totals["running"])
    try:
        yield
    finally:
        with _lock:
            _totals["running"] = max(0, _totals["running"] - 1)
            _totals["seconds"] += time.monotonic() - started
        if quiet:
            _quiet.release()


def _processor_seconds(times):
    try:
        used = times()
        # The OCR engine runs as child processes: their time belongs to the check.
        return used.user + used.system + used.children_user + used.children_system
    except (OSError, AttributeError):
        return None


def begin(*, times=os.times, clock=time.monotonic):
    """Mark the start of a check."""
    with _lock:
        _totals["peak"] = _totals["running"]
        return {"at": clock(), "processor": _processor_seconds(times),
                "starts": _totals["starts"], "seconds": _totals["seconds"]}


def _megabytes(text, name):
    for line in (text or "").splitlines():
        if line.startswith(name + ":"):
            try:
                return round(int(line.split()[1]) / 1024)
            except (IndexError, ValueError):
                return None
    return None


def _read(path):
    try:
        return path.read_text()
    except (OSError, ValueError):
        return None


def finish(start, *, kind="automatic", proc=PROC, times=os.times, clock=time.monotonic):
    """Figures of the check that began with ``start``; also kept for the system-load section."""
    if not isinstance(start, dict):
        return None
    with _lock:
        starts = _totals["starts"] - start.get("starts", 0)
        seconds = _totals["seconds"] - start.get("seconds", 0.0)
        parallel = _totals["peak"]
    processor, before = _processor_seconds(times), start.get("processor")
    status, meminfo, load = _read(proc / "self" / "status"), _read(proc / "meminfo"), _read(proc / "loadavg")
    try:
        load = float(load.split()[0]) if load else None
    except (IndexError, ValueError):
        load = None
    result = {
        "seconds": round(max(0.0, clock() - start.get("at", clock())), 1),
        "processor_seconds": (round(max(0.0, processor - before), 1)
                              if processor is not None and before is not None else None),
        "ocr_starts": max(0, starts),
        "ocr_seconds": round(max(0.0, seconds), 1),
        "ocr_parallel": parallel,
        "memory_mb": _megabytes(status, "VmRSS"),
        "memory_peak_mb": _megabytes(status, "VmHWM"),
        "available_mb": _megabytes(meminfo, "MemAvailable"),
        "load": load,
    }
    result = {key: value for key, value in result.items() if value is not None}
    with _lock:
        _last.clear()
        _last.update(result, kind=kind, at=time.time())
    return result


def last():
    """Figures of the most recent check, or an empty dict before the first one."""
    with _lock:
        return dict(_last)


def total_starts():
    with _lock:
        return _totals["starts"]
