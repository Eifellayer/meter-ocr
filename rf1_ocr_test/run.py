"""Bridge the latest matched SLFork picture and reading to Home Assistant."""

import base64
from concurrent.futures import Future, ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime
from email.parser import BytesHeaderParser
from functools import partial
import hashlib
import io
from itertools import chain
import json
import os
from pathlib import Path
import math
import re
import signal
from statistics import median
import subprocess
from queue import Empty, Queue
from tempfile import NamedTemporaryFile
from threading import BoundedSemaphore, Event, Lock, RLock, Thread
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageOps
from websocket import WebSocketException

from app_channel import APP_NAME, CHECK_ENTITY, DATA_ROOT, LABEL_SUFFIX, NAMESPACE, PANEL_ADDRESS, SHARED_ROOT, SLOT

from checks import (
    DEFAULT_INTERVAL_MINUTES, FRESH_SAMPLE_AGE, RETRY_INTERVAL, REVIEW_AFTER, OCR_PROFILES,
    STANDALONE_PENDING, STANDALONE_PENDING_NOTICE, STANDALONE_REJECTED_NOTICE, STANDALONE_VERIFIED_NOTICE,
    COARSE_HELD_NOTICE,
    STANDALONE_CACHED_CAPTURE_DELAY, MAX_OCR_ATTEMPTS, DEFAULT_FAILURE_PAUSE_MINUTES, MAX_FAILURE_PAUSE_MINUTES, MIN_FAILURE_PAUSE_MINUTES, SHIFTED_DIGIT_POSITIONS, ROW_SHIFT_READS, ROW_SHIFT_TRIALS, plausible_integer_digits, note_skew, skew_offset, SHIFTED_DIGIT_READS, missing_digit_pattern, single_missing_digit, disputed_digit_pattern, resolve_ocr_readings,
    compare_sample, crop_register, lighting_ocr_profiles, read_cell_row, read_register, read_with_retries, record_sample,
    anchored_leading_digits, leading_digit_misread, anchored_hidden_digits, within_anchor_bounds, anchor_bounds,
    learned_flow_limit, jump_flow_limit, jump_within_flow, JUMP_FLOW_NOTICE, slow_roller_digit, activity_phase, hidden_roller_flow, hidden_roller_interval, hidden_fill_reachable, hidden_fill_with_turning_roller,
                    estimated_hidden_digits, shadow_decimal_estimate, HIDDEN_ESTIMATE_AFTER, HIDDEN_ESTIMATE_NOTICE,
                    only_known_hidden_unclear, HIDDEN_FILLED_NOTICE, HIDDEN_FILLED_TURNING_NOTICE,
    automatic_interval_minutes, defer_duplicate_cycle,
    LAST_DIGIT_NOTICE, LAST_DIGIT_PASS, LAST_DIGIT_RETRIES, SUCCESSFUL_CHECKS,
    SEVENTH_DIGIT_WAIT_NOTICE,
    differs_only_at_last_digit, last_digit_can_pass, explain_uncertain_positions,
    meter_prefix, common_exact_precision, manual_confirms_failed_auto,
    reschedule_next_check, rolling_summary, sample_epoch, sample_timestamp, schedule_next_check, slfork_reference,
    timestamp_epoch, track_reflection, system_idle,
    resume_optional_eighth_digit, relocate_last_digit_due, EIGHTH_DIGIT_RETRY_SECONDS,
    eighth_digit_given_up, note_eighth_digit_search,
    setup_deadlines, setup_source_id, stabilization_interval, stationary_partial_active, valid_interval_minutes,
)
from calibration import (Calibration, Layout, CAPTURE_INTERVAL, PERFECT_CONFIRMATION_INTERVAL, DEFAULT_LIMIT, MIN_IMAGES, MIN_IMAGE_LIMIT, MAX_IMAGES, MAX_ATTEMPTS,
                         DEFAULT_INTENSIVE_AGREEMENT, SHORTLIST_LIMIT, TIME_LIMIT, LAST_DIGIT_CAPTURE_INTERVAL,
                         image_quality_hints, orientation_agreement, presort_ranks, register_light_hints, two_decimal_reading,
                         counter_layout, glyph_register_layout, setup_reading_fits, uncertain_slots,
                         valid_intensive_agreement)
from consumption import (DEFAULT_FLOW_LPH, LOWER_READING, LOWER_PENDING, LOWER_RECOVERED, MAX_FLOW_LPH,
                         CALORIFIC_RANGE, CONVERSION_RANGE, STATE_FACTOR_RANGE, ImplausibleReading, energy_kwh, plausible_lower_drop, track_lower_series,
                         valid_energy_factor, BASE_PRICE_RANGE, WORK_PRICE_RANGE, kwh_factor, period_values,
                         update_periods, valid_price, counted_litres, precise_total, period_costs,
                         accumulate_consumption, fallback_detail, format_cubic_metres, record_consumption_sample)
from checks import (without_light, turning_tail_unclear, meter_running, unclear_trailing_decimals, last_two_compared_unclear, setup_tilt, initial_skew_state, FRAME_OFF_NOTICE, FRAME_OFF_STREAK, FRAME_OFF_WAIT_NOTICE, MOVING_DIGIT_NOTICE,
                    REDUCED_PRECISION_NOTICE, REDUCED_PRECISION2_NOTICE, MOVING_DIGITS_NOTICE, only_last_compared_unclear)
import check_cost
import debug_log
import pulses
import experiments
import demo
import background_live
import orientation_check
import shadow_log
import stationary
import idle_work
import system_monitor
import read_plan
import seven_segment
import camera_diagnosis
import wheel_shadow
import paddle_shadow
import lcd
import glyph_match
import kit_camera
import known_window
import register_scan
import meters
import pointer_dials
import leak_watch
import mqtt_sensors
from layout import (MANUAL_ROW_UNCLEAR, PARTLY_UNCLEAR, RAW_ROW_UNCLEAR, digit_row_tilt, fine_rotation as valid_fine_rotation, crop_coordinates, find_digit_row,
                    digit_box_settings, find_raw_digit_row, normalize_digit_boxes, glyph_clipped, glare_slots, roll_center, rotated_width, scale_digit_boxes, turn_crop)
import digit_library
import optimizer
from meter_learning import (GEOMETRY_REPAIR_LIMIT, GEOMETRY_REPAIR_SECONDS, alignment_rollback, observe_flow,
                            observe_geometry_failures, local_geometry_trials, note_local_issue, note_local_improvement,
                            plan_reflection_recheck, REFLECTION_RECHECK_NOTICE, suggested_interval)
from reminder import Reminder
from notification_settings import (DEFAULT_DELIVERY_HOURS, DEFAULT_REVIEW_MINUTES, PUSH_SERVICE,
                                   notification_rules)
from settings import DEFAULTS, SCHEMA_VERSION, load_options
import setup_flow
from setup_store import (SetupStore, geometry_check_key, last_verified_configured_geometry, app_build, calibration_source_id, last_setup_unfinished, plain_setup,
                         saved_layout_rules, setup_attempted_before, SETUP_RETRY_LIMIT, SETUP_RETRY_LONG_SECONDS, SETUP_RETRY_SECONDS, setup_autostart_due, setup_retry_delay,
                         usable_known_good_geometry)
from auto_rules import METER_KINDS, VIEW_PREFERENCES, carry_view_preferences, only_view_changed, frames_locked, changed_rules, default_rules, stored_rules, valid_experiments
from source_settings import (CameraOffline, camera_problem, LIGHT, CAMERA, DISCOVERY_TEMPLATE, ESP_ADDRESS_MODES, REFERENCE,
                             discovered_sources, source_check_key, source_rules)
from panel import start_panel
from language import load_preferences
from transport import open_core

MAX_RESPONSE_BYTES = 3_000_000
LAST_WHEEL_STREAM_FRAMES = 3
LAST_WHEEL_STREAM_SECONDS = 2
LAST_WHEEL_STREAM_SPACING = .35
MAX_TRANSFER_BYTES = 11_000
DESTINATION = Path(f"/media/{NAMESPACE}/kontrollbild.jpg")
GOOD_IMAGE = Path(f"/media/{NAMESPACE}/letzter_treffer.jpg")
# 0.5.60: only the digit field with the check frames, for a dashboard camera in Home Assistant
# (e.g. the "Local File" camera on this path). Nothing outside the digit frames is kept, so no
# serial number or meter plate ends up in the picture.
DIGIT_FIELD_IMAGE = Path(f"/media/{NAMESPACE}/zaehlerfeld.jpg")
DIGIT_FIELD_MARGIN = .2
TEST_IMAGE = Path(f"{DATA_ROOT}/ocr-testvorschau.jpg")
AUTOMATIC_PREVIEW = Path(f"{DATA_ROOT}/ocr-automatikvorschau.jpg")
TEST_SOURCE_IMAGE = Path(f"{DATA_ROOT}/ocr-testbild.jpg")
HISTORY = Path(f"{DATA_ROOT}/kontrollmessung.json")
POINTER_PICTURE = HISTORY.with_name("zeiger.jpg")
# Counts up when the search for the pointer dials changes so much that stored dial places
# of the earlier search must not be used any more.
POINTER_SEARCH = 2
# Written by the Supervisor for the whole app; every meter reads the same file.
OPTIONS = Path(f"{SHARED_ROOT}/options.json")
EFFECTIVE_OPTIONS = Path(f"{DATA_ROOT}/rf1-settings.json")
AUTO_RULES = Path(f"{DATA_ROOT}/auto-pruefregeln.json")
AUTO_PAUSED = Path(f"{DATA_ROOT}/automatic-paused.json")
LANGUAGE_MODES = Path(f"{DATA_ROOT}/rf1-language.json")
NOTIFICATIONS = Path(f"{DATA_ROOT}/benachrichtigungen.json")
SOURCE_SETTINGS = Path(f"{DATA_ROOT}/bildquelle.json")
ENTITY = f"sensor.{NAMESPACE}_kontrollbild"
CORE_URL = f"http://supervisor/core/api/states/{ENTITY}"
OCR_ENTITY = f"sensor.{NAMESPACE}_ocr_zaehlerstand"
# 0.5.62: reading carried forward between photos by the optional pulse counter.
PULSE_ENTITY = f"sensor.{NAMESPACE}_zaehlerstand_live"
CONSUMPTION_ENTITY = f"sensor.{NAMESPACE}_verbrauch_gesamt"
ENERGY_ENTITY = f"sensor.{NAMESPACE}_verbrauch_gesamt_kwh"
# 0.7.8: pictures of a setup in which a digital display is looked for although rollers were chosen.
DIGITAL_PROBE_IMAGES = 2
# 0.7.2: setup of a register without decimals - search with the entered reading as a guide.
KNOWN_WINDOW_SECONDS = 150
AUTO_TURN_IMAGES = 3
AUTO_TURN_DIGITS = 3
MAX_AUTO_TURNS = 3
# 0.7.0: water meters - decimals from the red pointer dials and the reading including them.
POINTER_ENTITY = f"sensor.{NAMESPACE}_zeiger_nachkomma"
# Cubic metres the reading with pointers may be read lower without the shown value following.
POINTER_HOLD = 0.01
SMALL_RISE = 0.0005   # 0.7.24: half a litre in m³
ROLLER_JUMP_TAKEN_BACK = ("Die Rollen waren zuvor zu hoch gelesen, die Zeiger standen still. Der zu viel "
                          "gezählte Verbrauch wurde zurückgenommen.")
PRECISE_ENTITY = f"sensor.{NAMESPACE}_zaehlerstand_genau"
# 0.7.25: Leckwarnung für Wasserzähler.
LEAK_ENTITY = f"binary_sensor.{NAMESPACE}_leckverdacht"
# 0.7.25: litergenauer Gesamtverbrauch in Litern (Wasserzähler).
LITRE_ENTITY = f"sensor.{NAMESPACE}_verbrauch_gesamt_liter"
LEAK_NOTICE = f"{NAMESPACE}_leckverdacht"
MAX_IMAGE_PIXELS = 4_000_000
LIVE_CAPTURE_WINDOW_SECONDS = 20
LIVE_CAPTURE_MAX_ATTEMPTS = 10
# Frame nudging re-reads the image already taken, so the capture window above does not apply.
DIGIT_RECOVERY_SECONDS = 25
INTENSIVE_ROTATIONS = (-6, 6)
MAX_LEARNED_ROTATION = 18
FRESH_OCR_NOTICE = "Der Zählerstand konnte nicht bestätigt werden. Ein frisches Kamerabild folgt in Kürze."
OPTIMIZER_STATUS = "Automatik-Nachprüfung: {trial} ({done} von {total}, wird beim nächsten Bild fortgesetzt)."
SINGLE_DIGIT_RECHECK = "Automatik-Nachprüfung: Die App prüft die fehlende Ziffer mit leicht verschobenem Rahmen."
INTENSIVE_ROTATION_STATUS = "Intensivtest: Die App prüft das Bild leicht gedreht."


def learnable_shift(enabled, key, rotation, boxes, size, prefix):
    """Candidate for the local learning from frames that rescued a check, or None."""
    if not enabled or prefix is None or not boxes:
        return None
    try:
        relative = digit_box_settings([list(box) for box in normalize_digit_boxes(boxes, size)], len(boxes))
    except ValueError:
        return None
    return key, [rotation, [list(box) for box in relative]], prefix


SETUP_READ_LOG_LIMIT = 24
# Free readings of a frame and its 180° twin per setup image in the debug log (0.5.35).
SETUP_ORIENTATION_LOG_LIMIT = 8


def setup_round_log(attempt, round_log, started, now):
    """Count one setup capture round; return a debug entry once a new image was evaluated."""
    stats = attempt.image_stats
    stats["requests"] = stats.get("requests", 0) + 1
    fetch_seconds = round_log.get("fetch_seconds")
    if fetch_seconds is not None:
        stats["fetch_seconds"] = stats.get("fetch_seconds", 0.0) + fetch_seconds
    if round_log.get("error"):
        errors = stats.setdefault("errors", {})
        errors[round_log["error"]] = errors.get(round_log["error"], 0) + 1
    accepted = round_log.get("accepted_at")
    if accepted is None:
        if round_log.get("captured") and not round_log.get("error"):
            # The camera answered, but the picture was identical or not newer.
            stats["discarded"] = stats.get("discarded", 0) + 1
        return []
    entry = {
        "kind": "setup_image",
        "purpose": attempt.purpose or ("background" if attempt.background else "setup"),
        "requests": stats.get("requests", 0),
        "discarded": stats.get("discarded", 0),
        "errors": stats.get("errors") or None,
        "fetch_s": round(stats.get("fetch_seconds", 0.0), 1),
        "eval_s": round(now - accepted, 1),
        "round_s": round(now - started, 1),
        "images": len(attempt.seen),
        "confirmations": attempt.confirmations,
        "partial_hits": attempt.partial_hits,
        "attempts": attempt.attempts,
        "simplified": attempt.simplified,
        "reads": round_log.get("reads") or None,
        "orientation": round_log.get("orientation") or None,
    }
    attempt.image_stats = {}
    return [entry]


def setup_end_log(attempt, now):
    return {"kind": "setup_end", "state": attempt.state, "images": len(attempt.seen),
            "confirmations": attempt.confirmations, "attempts": attempt.attempts,
            "minutes": round((now - attempt.started) / 60, 1),
            "purpose": attempt.purpose or ("background" if attempt.background else "setup")}


def write_setup_log(entries):
    for entry in entries:
        debug_log.record(**entry)


def failed_angle_requires_fresh_image(trials, outcome):
    """Retry on a fresh image if tested angle variants still give an uncertain or wrong reading."""
    return trials > 0 and outcome in ("ocr_unclear", "difference")

SLFORK_RAW_SOURCE = "slfork_raw"
SLFORK_RAW_NOTICE = "Aufbereitetes ESP-Bild fehlt oder ist zu alt. Die App prüft ein frisches Rohbild."
SLFORK_RAW_SUCCESS = "Rohbild gelesen. Das aufbereitete ESP-Bild war nicht nutzbar – prüfe in AI on the Edge die Bildausrichtung und die Referenzmarken."
SLFORK_RAW_FAILED = "Aufbereitetes ESP-Bild nicht nutzbar. Es konnte kein frisches Rohbild geladen werden."
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


def get_bytes(url, token=None, timeout=8):
    headers = {"Cache-Control": "no-cache, no-store", "Pragma": "no-cache"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    open_request = open_core if token else urlopen
    with open_request(Request(url, headers=headers), timeout=timeout) as response:
        data = response.read(MAX_RESPONSE_BYTES + 1)
    if len(data) > MAX_RESPONSE_BYTES:
        raise ValueError("Antwort zu groß")
    return data


def sequence_value(data, key):
    value = data.get(key, {})
    return value.get("main") if isinstance(value, dict) else None


def slfork_diagnostics(data):
    return {
        "slfork_value_status": sequence_value(data, "value_status"),
        "slfork_process_status": data.get("process_status"),
        "slfork_process_state": data.get("process_state"),
        "slfork_process_error": data.get("process_error"),
        "slfork_last_valid_timestamp": sequence_value(data, "timestamp_fallbackvalue"),
        "slfork_last_processed_timestamp": sequence_value(data, "timestamp_processed"),
    }


def slfork_cycle_failed(diagnostics):
    return diagnostics.get("slfork_process_error") in (-1, -2, "-1", "-2")


def capture_esp_snapshot(url, zone, source, *, fetch=None):
    picture = (fetch or get_bytes)(url)
    return picture, None, {
        "esp_timestamp": datetime.now(zone).isoformat(),
        "image_source": source,
        "reference_required": False,
        "raw_value": None,
        "actual_value": None,
    }


def capture_slfork_raw(base, zone, *, fetch=None):
    # The buffered raw JPEG has no independent capture timestamp.
    return capture_esp_snapshot(base + "/camera?task=capture", zone, SLFORK_RAW_SOURCE, fetch=fetch)


def capture_edge_camera(base, zone, *, fetch=None):
    try:
        return capture_slfork_raw(base, zone, fetch=fetch) if fetch else capture_slfork_raw(base, zone)
    except HTTPError as error:
        if error.code not in (404, 405, 501):
            raise
        error.close()
    return capture_esp_snapshot(base + "/capture_with_flashlight", zone, "edge_camera", fetch=fetch)


def read_last_wheel_stream(url, *, token=None, stop=lambda: False):
    """Read a short, bounded multipart JPEG sequence from a direct ESP camera."""
    sample_after = time.monotonic()
    deadline = sample_after + LAST_WHEEL_STREAM_SECONDS
    headers = {"Accept": "multipart/x-mixed-replace", "Cache-Control": "no-cache"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, headers=headers)
    open_request = open_core if token else urlopen
    pictures = []
    pending = bytearray()
    with open_request(request, timeout=1) as response:
        headers = response.headers
        boundary = headers.get_param("boundary")
        if headers.get_content_type() != "multipart/x-mixed-replace" or not boundary or len(boundary) > 70:
            return pictures
        delimiter = b"--" + boundary.encode("ascii")
        while len(pictures) < LAST_WHEEL_STREAM_FRAMES and not stop() and time.monotonic() < deadline:
            end = pending.find(b"\r\n\r\n")
            if end >= 0:
                section = pending[:end].lstrip(b"\r\n")
                marker, _, part = section.partition(b"\r\n")
                if marker != delimiter or end > 4096:
                    break
                fields = BytesHeaderParser().parsebytes(bytes(part))
                if fields.get_content_type() != "image/jpeg":
                    break
                start = end + 4
                length = fields.get("Content-Length")
                if length is None:
                    data_end = pending.find(b"\r\n" + delimiter, start)
                else:
                    length = int(length)
                    if not 0 < length <= MAX_RESPONSE_BYTES:
                        break
                    data_end = start + length
                if data_end >= 0 and len(pending) >= data_end:
                    if not 0 < data_end - start <= MAX_RESPONSE_BYTES:
                        break
                    picture = bytes(pending[start:data_end])
                    del pending[:data_end]
                    sampled_at = time.monotonic()
                    if (sampled_at >= sample_after and picture.startswith(b"\xff\xd8")
                            and picture.endswith(b"\xff\xd9") and picture not in pictures):
                        try:
                            with Image.open(io.BytesIO(picture)) as frame:
                                if frame.width * frame.height <= MAX_IMAGE_PIXELS:
                                    frame.load()
                                    pictures.append(picture)
                                    sample_after = sampled_at + LAST_WHEEL_STREAM_SPACING
                        except (OSError, ValueError, Image.DecompressionBombError):
                            pass
                    continue
                if len(pending) - start > MAX_RESPONSE_BYTES:
                    break
            elif len(pending) > 4096:
                break
            try:
                block = response.read1(16_384)
            except TimeoutError:
                break
            if not block:
                break
            pending.extend(block)
    return pictures


def last_wheel_transition(readings):
    """Report a forward one-position change between visible digits, including 9 → 0."""
    visible = []
    for value in readings:
        if value in tuple("0123456789") and (not visible or value != visible[-1]):
            visible.append(value)
    if len(visible) == 2 and (int(visible[0]) + 1) % 10 == int(visible[1]):
        return visible[0], visible[1]
    return None


def discover_ha_sources(token):
    request = Request(
        "http://supervisor/core/api/template",
        data=json.dumps({"template": DISCOVERY_TEMPLATE}).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with open_core(request, timeout=5) as response:
            data = json.loads(response.read(512_001))
        suggestions = discovered_sources(data)
        if suggestions:
            return suggestions
    except (OSError, ValueError, TypeError, AttributeError) as error:
        print(f"Bildquellen aus Home Assistant konnten nicht geladen werden: {type(error).__name__}")
    # The state API can still provide cameras and meters with the standard MQTT sensors.
    try:
        states = json.loads(get_bytes("http://supervisor/core/api/states", token, timeout=5))
        by_id = {entity["entity_id"]: entity for entity in states if isinstance(entity.get("entity_id"), str)}
        cameras = []
        devices = []
        for entity_id, entity in by_id.items():
            if entity_id.startswith("camera."):
                cameras.append({"camera": entity_id, "label": entity.get("attributes", {}).get("friendly_name"),
                                "available": entity.get("state") != "unavailable"})
            elif entity_id.startswith("sensor.") and entity_id.endswith("_ip_address"):
                prefix = entity_id.removesuffix("_ip_address")
                if prefix + "_process_state" in by_id and prefix + "_main_last_processed" in by_id:
                    label = entity.get("attributes", {}).get("friendly_name") or entity_id
                    devices.append({"label": label, "ip": entity.get("state")})
        return discovered_sources({"cameras": cameras, "devices": devices})
    except (OSError, ValueError, TypeError, AttributeError):
        return []


def capture(base, diagnostics, *, fetch=None):
    fetch = fetch or get_bytes

    def process_data():
        payload = json.loads(fetch(base + "/process_data"))
        if not isinstance(payload, dict):
            raise ValueError("Ungültige SLFork-Messdaten")
        return payload

    before = process_data()
    diagnostics.update(slfork_diagnostics(before))
    if slfork_cycle_failed(diagnostics):
        return None
    try:
        picture = fetch(base + "/img_tmp/alg.jpg")
    except HTTPError as error:
        if error.code not in (404, 410):
            raise
        return None
    try:
        overlay = fetch(base + "/img_tmp/alg_roi.jpg")
    except (OSError, ValueError):
        overlay = None
    after = process_data()
    diagnostics.update(slfork_diagnostics(after))
    if slfork_cycle_failed(diagnostics):
        return None
    timestamp = sequence_value(after, "timestamp_processed")
    if sequence_value(before, "timestamp_processed") != timestamp:
        return None
    try:
        datetime.fromisoformat(timestamp)
    except (TypeError, ValueError):
        return None
    return picture, overlay, {
        "esp_timestamp": timestamp,
        "raw_value": sequence_value(after, "raw_value"),
        "actual_value": sequence_value(after, "actual_value"),
        "slfork_fallback_value": sequence_value(after, "fallback_value"),
        **diagnostics,
    }


LIGHT_DELAY = 1.5


def post_json(url, token, payload, timeout=8):
    request = Request(url, data=json.dumps(payload).encode("utf-8"), method="POST",
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with open_core(request, timeout=timeout) as response:
        return response.read(MAX_RESPONSE_BYTES)


# Median brightness of recent pictures taken with the capture light, per light (adaptive,
# in memory). A picture far darker than that was taken without (or with a fading) light.
LIT_BRIGHTNESS = {}
DARK_PICTURE_RATIO = 0.75


def picture_brightness(picture):
    """Median grey value of a small copy of the picture, or None if it cannot be decoded."""
    try:
        with Image.open(io.BytesIO(picture)) as image:
            histogram = image.convert("L").resize((80, 60)).histogram()
        seen = 0
        for value, count in enumerate(histogram):
            seen += count
            if seen * 2 > 80 * 60:
                return value
        return None
    except (OSError, ValueError, TypeError, Image.DecompressionBombError):
        return None


def dark_picture(light, brightness):
    reference = LIT_BRIGHTNESS.get(light)
    return brightness is not None and reference is not None and brightness < reference * DARK_PICTURE_RATIO


def remember_lit_brightness(light, brightness):
    if brightness is None:
        return
    reference = LIT_BRIGHTNESS.get(light)
    LIT_BRIGHTNESS[light] = brightness if reference is None else 0.8 * reference + 0.2 * brightness


GAIN_ADJUST_SECONDS = 5 * 60
GAIN_ADJUST_MAX_STEP = 8
GAIN_ADJUST_CEILING = 20
GAIN_ADJUSTED = {}
GAIN_ENTITY = re.compile(r"number\.[a-z0-9_]+")


def raise_camera_gain(light, brightness, token, *, fetch, post, now=time.monotonic):
    """Pictures stay dark even with the light on: raise the camera's gain a little (ESPHome).

    The gain control is a number entity on the same Home Assistant device as the light
    (e.g. number.esp_gaszaehler_verstarkung). Steps are small, bounded and at most every
    few minutes, so a manual setting is corrected gently, never overshot. Returns the new
    value or None.
    """
    expected = LIT_BRIGHTNESS.get(light)
    if not light or not brightness or not expected:
        return None
    last = GAIN_ADJUSTED.get(light)
    if last is not None and now() - last < GAIN_ADJUST_SECONDS:
        return None
    GAIN_ADJUSTED[light] = now()
    base = "http://supervisor/core/api"
    template = ("{%% set d = device_id('%s') %%}{{ (device_entities(d) if d else []) "
                "| select('match', '^number\\..*(verst|gain)') | list | first | default('') }}" % light)
    try:
        answer = post(f"{base}/template", token, {"template": template})
        entity = (answer.decode("utf-8") if isinstance(answer, bytes) else str(answer or "")).strip()
        if not GAIN_ENTITY.fullmatch(entity):
            return None
        state = json.loads(fetch(f"{base}/states/{entity}", token, timeout=4))
        current = float(state["state"])
        attributes = state.get("attributes") or {}
        ceiling = min(float(attributes.get("max", GAIN_ADJUST_CEILING)), GAIN_ADJUST_CEILING)
        if current >= ceiling:
            return None
        wanted = current * expected / max(brightness, 1)
        target = min(ceiling, current + GAIN_ADJUST_MAX_STEP, max(current + 1, round(wanted)))
        post(f"{base}/services/number/set_value", token, {"entity_id": entity, "value": target})
    except (OSError, ValueError, TypeError, KeyError, AttributeError, UnicodeDecodeError) as error:
        print(f"Verstärkung der Kamera konnte nicht angepasst werden: {type(error).__name__}")
        return None
    print(f"Bilder bleiben trotz Licht dunkel – Verstärkung {current:g} -> {target:g}")
    debug_log.record(kind="exposure_adjust", entity=entity, old=current, new=target,
                     brightness=brightness, expected=round(expected))
    return target


LIGHT_SETTLE_FRAMES = 6
LIGHT_SETTLE_STEP = 1.0


def settled_picture(light, picture, brightness, take, *, sleep=time.sleep):
    """Keep the light on and fetch further frames until one really shows the light (0.5.3).

    Seen live on 22.11.2026: the camera kept handing out frames from before the light for
    several seconds (it only stores a new frame every few seconds when idle), so dropping one
    frame was not enough. With a known brightness the wait ends at the first bright frame;
    without one (after a restart) it ends when a frame is clearly brighter than the first.
    """
    first = brightness
    frames = 0
    for _ in range(LIGHT_SETTLE_FRAMES):
        if brightness is None:
            break
        if LIT_BRIGHTNESS.get(light) is not None:
            if not dark_picture(light, brightness):
                break
        elif brightness >= max(first * 1.5, first + 15):
            break
        sleep(LIGHT_SETTLE_STEP)
        try:
            newer = take()
        except (OSError, ValueError):
            break
        frames += 1
        newer_brightness = picture_brightness(newer)
        if newer_brightness is not None and newer_brightness > brightness:
            picture, brightness = newer, newer_brightness
    if frames and brightness is not None and first is not None and brightness > first:
        debug_log.record(kind="light_settle", frames=frames, first=round(first), brightness=round(brightness),
                         expected=round(LIT_BRIGHTNESS.get(light) or 0))
    return picture, brightness


def lit_picture(light, take, token, *, fetch, post, delay=LIGHT_DELAY, sleep=time.sleep):
    """Switch a Home Assistant light on for one picture, like AI on the Edge's flash.

    A light that was already on is left on; a light the app switched on is always
    switched off again, also when taking the picture fails.
    """
    if not light:
        return take()
    base = "http://supervisor/core/api"
    try:
        already_on = json.loads(fetch(f"{base}/states/{light}", token, timeout=4)).get("state") == "on"
    except (OSError, ValueError, TypeError, AttributeError):
        already_on = False
    switched = False
    try:
        if not already_on:
            try:
                post(f"{base}/services/light/turn_on", token, {"entity_id": light})
                switched = True
                sleep(delay)
            except OSError as error:
                print(f"Licht für die Aufnahme konnte nicht eingeschaltet werden: {type(error).__name__}")
            if switched:
                # 0.5.2: the camera hands out its newest stored frame first, and that one may
                # have been taken before the light came on (seen live: light on, picture dark,
                # the repeat bright). One frame is fetched and dropped so the next one is lit.
                try:
                    take()
                except (OSError, ValueError):
                    pass
        picture = take()
        brightness = picture_brightness(picture)
        if switched:
            picture, brightness = settled_picture(light, picture, brightness, take, sleep=sleep)
        if dark_picture(light, brightness):
            # Light not (yet) on, or switched off externally just before the picture
            # (e.g. by a "keep the flash on" switch on the ESP): switch on, wait, take again.
            debug_log.record(kind="dark_picture", brightness=brightness,
                             expected=round(LIT_BRIGHTNESS.get(light, 0)), already_on=already_on)
            print("Bild ohne Licht erkannt – Licht an und neues Bild.")
            try:
                if already_on and not switched:
                    try:
                        still_on = json.loads(fetch(f"{base}/states/{light}", token, timeout=4)).get("state") == "on"
                    except (OSError, ValueError, TypeError, AttributeError):
                        still_on = True
                    # Switched off by someone else in the meantime: now the app owns it.
                    switched = not still_on
                post(f"{base}/services/light/turn_on", token, {"entity_id": light})
                switched = switched or not already_on
                sleep(delay)
                retry = take()
                retry_brightness = picture_brightness(retry)
                if retry_brightness is not None and (brightness is None or retry_brightness > brightness):
                    picture, brightness = retry, retry_brightness
                if dark_picture(light, brightness):
                    # The ESP may still be busy switching: one more, longer wait before giving up.
                    sleep(2 * delay)
                    retry = take()
                    retry_brightness = picture_brightness(retry)
                    if retry_brightness is not None and (brightness is None or retry_brightness > brightness):
                        picture, brightness = retry, retry_brightness
                if dark_picture(light, brightness):
                    # Still dark with the light on: the camera itself is set too dark.
                    raise_camera_gain(light, brightness, token, fetch=fetch, post=post)
            except OSError as error:
                print(f"Neues Bild mit Licht nicht möglich: {type(error).__name__}")
        if not dark_picture(light, brightness):
            remember_lit_brightness(light, brightness)
        return picture
    finally:
        if switched:
            switch_light_off(light, token, fetch=fetch, post=post, sleep=sleep)


LIGHT_OFF_ATTEMPTS = 4


def switch_light_off(light, token, *, fetch, post, sleep=time.sleep):
    """Switch the capture light off and make sure it stays off.

    A busy camera ESP may miss or delay a command, so the state is read back and the
    command repeated a few times instead of leaving the LED on.
    """
    base = "http://supervisor/core/api"
    for attempt in range(LIGHT_OFF_ATTEMPTS):
        try:
            post(f"{base}/services/light/turn_off", token, {"entity_id": light})
        except OSError as error:
            print(f"Licht für die Aufnahme konnte nicht ausgeschaltet werden: {type(error).__name__}")
        sleep(1 + attempt)
        try:
            if json.loads(fetch(f"{base}/states/{light}", token, timeout=4)).get("state") == "off":
                return True
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    print("Licht für die Aufnahme meldet nach mehreren Versuchen nicht „aus“.")
    return False


CAMERA_LIGHT_CACHE = {}
CAMERA_LIGHT_SECONDS = 10 * 60


def camera_light(camera, token, *, post=None, now=time.monotonic):
    """The light that belongs to the same Home Assistant device as the camera (its own flash LED).

    Looked up through the device registry by template and cached for a few minutes.
    Returns "" when the camera has no light of its own.
    """
    cached = CAMERA_LIGHT_CACHE.get(camera)
    if cached and now() - cached[1] < CAMERA_LIGHT_SECONDS:
        return cached[0]
    template = ("{%% set d = device_id('%s') %%}{{ (device_entities(d) if d else []) "
                "| select('match', '^light\\.') | list | first | default('') }}" % camera)
    light = ""
    try:
        answer = (post or post_json)("http://supervisor/core/api/template", token, {"template": template})
        value = (answer.decode("utf-8") if isinstance(answer, bytes) else str(answer or "")).strip()
        light = value if LIGHT.fullmatch(value) else ""
    except (OSError, ValueError, UnicodeDecodeError) as error:
        print(f"Licht der Kamera konnte nicht ermittelt werden: {type(error).__name__}")
        return cached[0] if cached else ""
    CAMERA_LIGHT_CACHE[camera] = (light, now())
    return light


CAMERA_HEALTH_CACHE = {}
CAMERA_HEALTH_SECONDS = 60
CAMERA_HEALTH_TEMPLATE = (
    "{% set d = device_id('CAMERA') %}{% set ns = namespace(signal='', reason='') %}"
    "{% for e in (device_entities(d) if d else []) %}{% if e.startswith('sensor.') %}"
    "{% if state_attr(e, 'device_class') == 'signal_strength' and state_attr(e, 'unit_of_measurement') == 'dBm' %}"
    "{% set ns.signal = states(e) %}"
    "{% elif e is search('neustart_grund|reset_grund|reset_reason|restart_reason') %}{% set ns.reason = states(e) %}"
    "{% endif %}{% endif %}{% endfor %}{{ {'signal': ns.signal, 'reason': ns.reason} | tojson }}")


def camera_health(camera, token, *, post=None, now=time.monotonic):
    """Wi-Fi signal and last restart reason of the camera's own device, for the camera diagnosis (0.6.1).

    Found like the camera light: the sensors of the same Home Assistant device, nothing is
    configured. Returns {} when the camera has no such sensors or Home Assistant does not answer.
    """
    if not camera or not CAMERA.fullmatch(camera):
        return {}
    cached = CAMERA_HEALTH_CACHE.get(camera)
    if cached and now() - cached[1] < CAMERA_HEALTH_SECONDS:
        return cached[0]
    values = {}
    try:
        answer = (post or post_json)("http://supervisor/core/api/template", token,
                                     {"template": CAMERA_HEALTH_TEMPLATE.replace("CAMERA", camera)})
        found = json.loads(answer.decode("utf-8") if isinstance(answer, bytes) else str(answer or ""))
        if isinstance(found, dict):
            values = {key: str(found.get(key) or "")[:60] for key in ("signal", "reason") if found.get(key)}
    except (OSError, ValueError, UnicodeDecodeError) as error:
        print(f"Werte der Kamera konnten nicht ermittelt werden: {type(error).__name__}")
        return cached[0] if cached else {}
    CAMERA_HEALTH_CACHE[camera] = (values, now())
    return values


ALIGNMENT_SWITCH_TEMPLATE = (
    "{% set d = device_id('CAMERA') %}{{ (device_entities(d) if d else []) "
    "| select('match', '^switch\\.') | select('search', 'dauerhaft|einrichtung|permanent|setup') "
    "| list | first | default('') }}")
ALIGNMENT_SWITCH = re.compile(r"switch\.[a-z0-9_]+")
# Without a new picture request for this long, the alignment ends by itself (page closed).
ALIGNMENT_IDLE_SECONDS = 45
# A light without a permanent switch goes out after about 30 s: it is switched on again in time.
ALIGNMENT_LIGHT_REPEAT = 10


def alignment_switch(camera, token, *, post=None):
    """The "permanent light for setup" switch of the camera's own device, or ""."""
    try:
        answer = (post or post_json)("http://supervisor/core/api/template", token,
                                     {"template": ALIGNMENT_SWITCH_TEMPLATE.replace("CAMERA", camera)})
        value = (answer.decode("utf-8") if isinstance(answer, bytes) else str(answer or "")).strip()
        return value if ALIGNMENT_SWITCH.fullmatch(value) else ""
    except (OSError, ValueError, UnicodeDecodeError):
        return ""


def alignment_lights(state, source, token, on, *, post=None):
    """Switch the light for aligning the camera on or off (0.6.5): the permanent switch of the
    meter camera when it has one, and the capture light itself. ``state`` remembers what was found."""
    post = post or post_json
    camera = (source or {}).get("camera") or ""
    if not camera or not CAMERA.fullmatch(camera):
        return False
    if "switch" not in state:
        state["switch"] = alignment_switch(camera, token, post=post)
        state["light"] = capture_light(source, camera, token, post=post)
    base = "http://supervisor/core/api/services"
    done = False
    for domain, entity in (("switch", state["switch"]), ("light", state["light"])):
        if not entity:
            continue
        try:
            post(f"{base}/{domain}/turn_{'on' if on else 'off'}", token, {"entity_id": entity})
            done = True
        except OSError as error:
            print(f"Licht zum Ausrichten konnte nicht geschaltet werden: {type(error).__name__}")
    return done


# 0.7.35: the camera's own picture settings, shown while aligning. Found among the entities of
# the camera's Home Assistant device by domain and name, nothing is configured.
ALIGNMENT_CONTROLS_TEMPLATE = (
    "{% set d = device_id('CAMERA') %}{% set ns = namespace(items=[]) %}"
    "{% for e in (device_entities(d) if d else []) %}{% if e.split('.')[0] in ('number', 'switch', 'light') %}"
    "{% set ns.items = ns.items + [{'id': e, 'state': states(e), 'min': state_attr(e, 'min'), "
    "'max': state_attr(e, 'max'), 'step': state_attr(e, 'step'), 'brightness': state_attr(e, 'brightness')}] %}"
    "{% endif %}{% endfor %}{{ ns.items | tojson }}")
ALIGNMENT_CONTROL_KINDS = (
    ("flash", "light", re.compile(r".")),
    ("exposure", "number", re.compile(r"belichtung|exposure")),
    ("gain", "number", re.compile(r"verst(?:ae|a|ä)rkung|gain")),
    ("brightness", "number", re.compile(r"helligkeit|brightness")),
    ("auto_exposure", "switch", re.compile(r"automatische_belichtung|auto_?belichtung|auto_?exposure")),
    ("flip", "switch", re.compile(r"umdrehen|flip")),
    ("mirror", "switch", re.compile(r"spiegeln|mirror")),
)
ALIGNMENT_CONTROL_KEYS = tuple(key for key, _domain, _name in ALIGNMENT_CONTROL_KINDS)
ALIGNMENT_ENTITY = re.compile(r"(?:number|switch|light)\.[a-z0-9_]+")


def finite_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def alignment_controls(camera, token, *, post=None):
    """Picture settings of the camera's own device: {key: {entity, kind, value, min, max, step}}.

    Exposure, gain and brightness are numbers, automatic exposure, flip and mirror are switches,
    the flash is the camera's light with its brightness. A camera without such entities gives {}.
    """
    if not camera or not CAMERA.fullmatch(camera):
        return {}
    try:
        answer = (post or post_json)("http://supervisor/core/api/template", token,
                                     {"template": ALIGNMENT_CONTROLS_TEMPLATE.replace("CAMERA", camera)})
        items = json.loads(answer.decode("utf-8") if isinstance(answer, bytes) else str(answer or ""))
    except (OSError, ValueError, UnicodeDecodeError) as error:
        print(f"Einstellungen der Kamera konnten nicht ermittelt werden: {type(error).__name__}")
        return {}
    found = {}
    for item in items if isinstance(items, list) else []:
        entity = str(item.get("id") or "") if isinstance(item, dict) else ""
        if not ALIGNMENT_ENTITY.fullmatch(entity) or item.get("state") in ("unavailable", "unknown", None):
            continue
        domain, name = entity.split(".", 1)
        key = next((key for key, kind, pattern in ALIGNMENT_CONTROL_KINDS
                    if kind == domain and pattern.search(name) and key not in found), None)
        if key is None:
            continue
        if domain == "switch":
            found[key] = {"entity": entity, "kind": "switch", "value": item.get("state") == "on"}
        elif domain == "light":
            level = finite_number(item.get("brightness"))
            found[key] = {"entity": entity, "kind": "light", "min": 1, "max": 255, "step": 1,
                          "value": round(level) if level is not None and item.get("state") == "on" else 0}
        else:
            value, low, high = (finite_number(item.get(name)) for name in ("state", "min", "max"))
            step = finite_number(item.get("step")) or 1
            if value is None or low is None or high is None or high <= low or step <= 0:
                continue
            found[key] = {"entity": entity, "kind": "number", "value": value, "min": low, "max": high, "step": step}
    return found


def set_alignment_control(camera, token, key, value, *, post=None):
    """Set one picture setting of the camera's own device. Only an entity alignment_controls()
    lists right now is touched. LookupError: no such setting; ValueError: value out of range."""
    post = post or post_json
    control = alignment_controls(camera, token, post=post).get(key)
    if control is None:
        raise LookupError("This camera has no such setting")
    base = "http://supervisor/core/api/services"
    if control["kind"] == "switch":
        if value not in ("0", "1"):
            raise ValueError("A switch is 0 or 1")
        post(f"{base}/switch/turn_{'on' if value == '1' else 'off'}", token, {"entity_id": control["entity"]})
        return True
    number = finite_number(value)
    if number is None or not control["min"] <= number <= control["max"]:
        raise ValueError("Value out of range")
    if control["kind"] == "light":
        post(f"{base}/light/turn_on", token, {"entity_id": control["entity"], "brightness": round(number)})
    else:
        post(f"{base}/number/set_value", token, {"entity_id": control["entity"], "value": number})
    return True


def public_alignment_controls(controls):
    """The settings for the web page, without entity names."""
    return {key: {name: value for name, value in control.items() if name != "entity"}
            for key, control in controls.items()}


def capture_light(source, camera, token, *, post=None):
    """External light if one is set, otherwise the camera's own light unless switched off."""
    external = (source or {}).get("light") or ""
    if external:
        return external
    if (source or {}).get("camera_light", True) is False or not camera:
        return ""
    return camera_light(camera, token, post=post)


# 0.7.36: light test in the setup – one picture without and one with the capture light.
LIGHT_TEST_GAIN = 12       # brightness (0–255) a working light adds at least
LIGHT_TEST_DARK = 60       # a picture darker than this is too dark to read
LIGHT_TEST_GLARE = .03     # share of blown-out pixels the light may add
LIGHT_TEST_SECONDS = 30


def blown_share(content):
    """Share of nearly white pixels of a picture (0–1), or None."""
    try:
        with Image.open(io.BytesIO(content)) as image:
            small = image.convert("L").resize((160, 120))
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    levels = small.tobytes()
    return sum(level >= 250 for level in levels) / len(levels)


def light_test_verdict(dark, lit, dark_glare, lit_glare):
    """What the two pictures of the light test say: ok, glare, dim, no_effect, no_effect_dark."""
    if dark is None or lit is None:
        return "no_picture"
    gain = lit - dark
    if gain < LIGHT_TEST_GAIN:
        return "no_effect_dark" if lit < LIGHT_TEST_DARK else "no_effect"
    if (lit_glare or 0) - (dark_glare or 0) >= LIGHT_TEST_GLARE:
        return "glare"
    return "dim" if lit < LIGHT_TEST_DARK else "ok"


def light_test(source, camera, token, *, fetch=None, post=None, sleep=time.sleep):
    """Take a picture without and with the capture light and compare them.

    Uses the external light when one is set, otherwise the camera's own. The light is left as
    it was found. Returns the verdict with the two brightness values (0–255).
    """
    fetch, post = fetch or get_bytes, post or post_json
    base = "http://supervisor/core/api"
    light = capture_light(source, camera, token, post=post)
    if not light:
        return {"verdict": "no_light"}
    kind = "external" if (source or {}).get("light") else "camera"

    def switch(on):
        post(f"{base}/services/light/turn_{'on' if on else 'off'}", token, {"entity_id": light})

    def take():
        # The camera hands out its newest stored frame first; that one is dropped.
        try:
            fetch(f"{base}/camera_proxy/{camera}", token, timeout=6)
        except (OSError, ValueError):
            pass
        return fetch(f"{base}/camera_proxy/{camera}", token, timeout=6)

    try:
        was_on = json.loads(fetch(f"{base}/states/{light}", token, timeout=4)).get("state") == "on"
    except (OSError, ValueError, TypeError, AttributeError):
        was_on = False
    try:
        if was_on:
            switch(False)
            sleep(LIGHT_DELAY)
        dark = take()
        switch(True)
        sleep(LIGHT_DELAY)
        lit = take()
    finally:
        try:
            switch(was_on)
        except OSError as error:
            print(f"Licht nach dem Lichttest nicht zurückgestellt: {type(error).__name__}")
    before, after = picture_brightness(dark), picture_brightness(lit)
    verdict = light_test_verdict(before, after, blown_share(dark), blown_share(lit))
    return {"verdict": verdict, "light": kind,
            "before": None if before is None else round(before), "after": None if after is None else round(after)}


CAPTURE_RETRIES = 2
CAPTURE_RETRY_PAUSE = 20


def retry_capture(take, *, retries=CAPTURE_RETRIES, pause=CAPTURE_RETRY_PAUSE, sleep=time.sleep,
                  stopped=lambda: False, before_retry=lambda: None):
    """Take a camera picture; after a failed fetch wait a little and try again.

    A Home Assistant camera that answers late now and then (seen: ESP32 camera that often did not
    deliver within 8 seconds for several hours) otherwise left the meter without a new reading
    for a whole check interval. The last error is raised when every try failed.
    """
    for attempt in range(retries + 1):
        try:
            return take()
        except OSError as error:
            if attempt >= retries or stopped():
                raise
            print(f"Bildabruf fehlgeschlagen: {type(error).__name__} – neuer Versuch in {pause} Sekunden "
                  f"({attempt + 2}/{retries + 1}).")
            sleep(pause)
            if stopped():
                raise
            before_retry()


def capture_camera(camera, reference, token, zone, timeout=8, *, fetch=None, light="", post=None):
    fetch = fetch or get_bytes
    base = "http://supervisor/core/api"
    picture = lit_picture(light, lambda: fetch(f"{base}/camera_proxy/{camera}", token, timeout=timeout), token,
                          fetch=fetch, post=post or post_json)
    captured = datetime.now(zone)
    value = None
    reference_time = None
    if reference:
        try:
            state = json.loads(fetch(f"{base}/states/{reference}", token, timeout=timeout))
            reported = datetime.fromisoformat(state.get("last_reported") or state["last_updated"])
            if (reported.tzinfo is not None
                    and state.get("attributes", {}).get("unit_of_measurement") == "m³"
                    and abs((captured - reported).total_seconds()) <= 5 * 60):
                value = state["state"]
                reference_time = reported.timestamp()
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"Referenzsensor konnte nicht gelesen werden: {type(error).__name__}")
    return picture, None, {
        "esp_timestamp": captured.isoformat(),
        "raw_value": value,
        "actual_value": value,
        "reference": value,
        "reference_time": reference_time,
        "reference_required": bool(reference),
        "image_source": "home_assistant_camera",
    }


def apply_manual_reference(sample, reference, decimals, integer_digits):
    if not reference:
        return
    if meter_prefix(reference, decimals, integer_digits) is None:
        raise ValueError("Fallback-Wert passt nicht zur eingestellten Zähleranzeige.")
    sample["raw_value"] = sample["actual_value"] = reference
    sample["reference_required"] = True
    sample["reference_is_fallback"] = False
    sample.pop("slfork_value_status", None)
    sample.pop("slfork_process_error", None)


# Digits of an uploaded photo are enlarged to about this height before reading (0.5.55).
UPLOAD_DIGIT_HEIGHT = 150


def uploaded_foreign(frame):
    """True when an uploaded test picture does not have the size of the camera pictures (0.5.55)."""
    try:
        with Image.open(GOOD_IMAGE) as camera_picture:
            return camera_picture.size != frame.size
    except (OSError, ValueError, Image.DecompressionBombError):
        return True


def searched_register(frame, whole_digits, fraction_digits):
    """The counter of a single picture found by the digit row search, enlarged for reading (0.5.55)."""
    layout = counter_layout(frame, whole_digits, fraction_digits)
    if layout is None or not layout.digit_boxes:
        return None
    register = turn_crop(crop_register(frame, layout.box), layout.rotation)
    factor = max(1.0, min(4.0, UPLOAD_DIGIT_HEIGHT / max(1, register.height)))
    if factor > 1:
        register = register.resize((round(register.width * factor), round(register.height * factor)),
                                   Image.Resampling.LANCZOS)
    boxes = scale_digit_boxes(layout.digit_boxes, register.size)
    width = boxes[whole_digits - 1][2] if fraction_digits else register.width
    return register, width, boxes[:whole_digits], boxes[whole_digits:], "raw_auto"


# Rows found on digital displays, per picture size: the next picture of the same camera is read
# in the same place without a new search, as long as the row still reads (0.5.63).
_digital_rows = {}


def digital_register(frame, whole_digits, fraction_digits, light_digits=False):
    """Straightened digit row of a digital display as a register, or None when none is found."""
    expected = whole_digits + fraction_digits
    # 0.7.8: from the full camera picture when the working picture was reduced from one.
    frame = detail_picture(frame) or frame
    key = (frame.size, expected)
    row = _digital_rows.get(key)
    if row is not None:
        strip, boxes = lcd.row_strip(frame, row)
        if lcd.read_strip(strip, boxes, whole_digits, light_digits).count("?") > expected // 2:
            row = None
    if row is None:
        row = lcd.find_row(frame, expected, light_digits)
        if row is None or len(row.boxes) != expected:
            return None
        _digital_rows[key] = row
    strip, boxes = lcd.row_strip(frame, row)
    width = boxes[whole_digits - 1][2] if fraction_digits else strip.width
    return strip, width, boxes[:whole_digits], boxes[whole_digits:], "lcd"


def select_register(frame, overlay, manual_crop, manual_width, rotation=0, whole_digits=5, fraction_digits=3,
                    *, detect_raw=False, digit_boxes=None, search_counter=False, digital=False):
    if overlay is not None and not digital:
        try:
            with Image.open(io.BytesIO(overlay)) as annotated:
                if annotated.size == frame.size and annotated.width * annotated.height <= MAX_IMAGE_PIXELS:
                    layout = find_digit_row(annotated, whole_digits, fraction_digits)
                    if layout is not None:
                        crop, width, boxes = layout
                        return crop_register(frame, crop), width, boxes[:whole_digits], boxes[whole_digits:], "auto"
        except (OSError, ValueError, Image.DecompressionBombError):
            pass
    if digital:
        # 0.5.63: a digital (LCD / seven-segment) display has its own search and reader.
        found = digital_register(frame, whole_digits, fraction_digits)
        if found is not None:
            return found
    if detect_raw:
        if search_counter:
            # An uploaded picture: the search of the self-setup finds tilted and small counters.
            found = searched_register(frame, whole_digits, fraction_digits)
            if found is not None:
                return found
        layout = find_raw_digit_row(frame, whole_digits, fraction_digits)
        if layout:
            crop, width, boxes = layout
            return crop_register(frame, crop), width, boxes[:whole_digits], boxes[whole_digits:], "raw_auto"
    register = turn_crop(crop_register(frame, manual_crop), rotation)
    # 0.7.18: a width that reaches over the turned frame by a rounding step (a register without
    # decimals fills the whole frame; a slightly different turn makes the frame a pixel
    # narrower) is the full width, not an error.
    if register.width < manual_width <= register.width + max(2, round(register.width * .02)):
        manual_width = register.width
    if not 0 < manual_width <= register.width:
        raise ValueError("vorkomma_breite liegt außerhalb des Ausschnitts")
    detail = detail_picture(frame)
    if detail is not None:
        # 0.7.6: the same place cut from the full camera picture, so small digits are read large.
        scale = detail.width / frame.width
        left, top, right, bottom = (round(value * scale) for value in manual_crop)
        sharp = turn_crop(crop_register(detail, (left, top, min(right, detail.width), min(bottom, detail.height))),
                          rotation)
        manual_width = max(1, min(sharp.width, round(manual_width * sharp.width / register.width)))
        register = sharp
    if digit_boxes:
        boxes = scale_digit_boxes(digit_boxes, register.size)
        return register, manual_width, boxes[:whole_digits], boxes[whole_digits:], "manual"
    # Ohne Rahmen teilt der konfigurierte Ausschnitt den Rest in drei Rollen.
    right_width = register.width - manual_width
    boundaries = [manual_width + right_width * i // max(1, fraction_digits)
                  for i in range(max(1, fraction_digits) + 1)]
    boxes = [(left, 0, right, register.height)
             for left, right in zip(boundaries, boundaries[1:]) if right - left >= 8]
    return register, manual_width, [], boxes, "manual"


def select_tilted_register(frame, crop, whole_width, rotation, adjustment, whole_digits, fraction_digits, detect_raw):
    if detect_raw:
        rotated = turn_crop(frame, adjustment, expand=False)
        layout = find_raw_digit_row(rotated, whole_digits, fraction_digits)
        if layout:
            bounds, width, boxes = layout
            return crop_register(rotated, bounds), width, boxes[:whole_digits], boxes[whole_digits:], "raw_auto"
    left, top, right, bottom = crop
    width, height = right - left, bottom - top
    angle = rotation + adjustment
    adjusted_whole = max(1, round(whole_width * rotated_width(width, height, angle) /
                                  rotated_width(width, height, rotation)))
    return select_register(frame, None, crop, adjusted_whole, angle, whole_digits, fraction_digits)


def hidden_reflection_slots(rules, source):
    """Slots permanently hidden by a reflection (marked by the user or found by the setup)."""
    marked = rules.get("setup_reflection")
    if (not rules.get("reflection_estimate_enabled") or not isinstance(marked, dict)
            or marked.get("source") != setup_source_id(source)):
        return []
    positions = marked.get("positions")
    if not isinstance(positions, list) or not all(type(slot) is int and slot >= 0 for slot in positions):
        return []
    return positions[:2]


def hidden_roller_cadence(interval_minutes, rules, source, history):
    """Shorter check interval while a reflection hides a slow roller, so it can be filled (0.5.10)."""
    slots = hidden_reflection_slots(rules, source)
    if not slots:
        return interval_minutes
    return hidden_roller_interval(interval_minutes, slots, rules["integer_digits"], rules["decimals"],
                                  hidden_roller_flow(history, rules["max_flow_lph"]))


def manual_reading_anchor(rules, zone):
    """The reading entered by hand (fallback value with time) as an anchor, if any."""
    value, stamp = str(rules.get("fallback_value") or ""), rules.get("fallback_time")
    match = re.fullmatch(r"([0-9]{1,9})(?:[.,]([0-9]{1,3}))?", value)
    if not match or not stamp:
        return None
    try:
        return {"time": timestamp_epoch(stamp, zone),
                "value": int(match[1]) * 1000 + int((match[2] or "").ljust(3, "0"))}
    except (TypeError, ValueError):
        return None


def reading_entered_meanwhile(rules_at_start, rules_now):
    """True when the meter reading was entered or changed while a check was running."""
    keys = ("fallback_value", "fallback_time")
    return bool(rules_now.get("fallback_value") and rules_now.get("fallback_time")) and any(
        rules_at_start.get(key) != rules_now.get(key) for key in keys)


def newest_anchor(first, second, before):
    """The newest anchor before ``before`` – unless an older one shows a higher reading.

    0.5.30: a reading entered after a confirmed one but lower than it cannot be right (the
    meter never runs backwards). The newer entry won by its time alone and filled a hidden
    digit one cubic metre too low, so the shown reading stepped back. The higher, older
    reading stays the lower bound then; its older time only widens the reachable range.
    """
    candidates = [item for item in (first, second)
                  if isinstance(item, dict) and type(item.get("time")) in (int, float) and item["time"] < before]
    newest = max(candidates, key=lambda item: item["time"], default=None)
    valued = [item for item in candidates if type(item.get("value")) is int]
    highest = max(valued, key=lambda item: item["value"], default=None)
    if (newest is not None and highest is not None and type(newest.get("value")) is int
            and highest["value"] > newest["value"]):
        return highest
    return newest


def shadow_experiments(rules, manual, register, boxes, stable, light, forced):
    """Read the same register with each ticked experiment, only with spare CPU capacity."""
    names = experiments.enabled_experiments(rules)
    if not names or manual or register is None or len(boxes) < 3:
        return None
    load = experiments.host_load()
    if not system_idle():
        return {"skipped": "busy", "load": load}
    record = {"stable": stable, "load": load}

    def read_box(image, box):
        return read_digit(image, box, lambda picture, digits: read_register(
            picture, light, digits, profile=OCR_PROFILES[0], force_polarity=forced, isolated_digit=True))

    for name in names:
        try:
            if name == "perspective":
                record[name] = experiments.shadow_perspective(register, boxes, read_box)
            elif name == "seven_segment":
                started = time.monotonic()
                record[name] = {"reading": seven_segment.read_digits(register, boxes),
                                "seconds": round(time.monotonic() - started, 3)}
            elif name == "wheel_reader":
                # 0.6.1: the roller reader of VisionState reads along; compared on the digits the
                # check itself confirmed (a turning last roller is its strength).
                started = time.monotonic()
                result = wheel_shadow.read(register, boxes)
                if "reading" in result:
                    compared = len(re.sub(r"[^0-9?]", "", str(stable or "")))
                    result = {**result, "all_rollers": result["reading"],
                              "reading": result["reading"][:compared] if compared else result["reading"]}
                record[name] = {**result, "seconds": round(time.monotonic() - started, 3)}
            elif name == "paddle_reader":
                # 0.6.2: PP-OCR reads the whole row as one line of text, beside the single digits.
                started = time.monotonic()
                result = paddle_shadow.read(register, boxes)
                if "reading" in result:
                    compared = len(re.sub(r"[^0-9?]", "", str(stable or "")))
                    result = {**result, "all_rollers": result["reading"],
                              "reading": result["reading"][:compared] if compared else result["reading"]}
                record[name] = {**result, "seconds": round(time.monotonic() - started, 3)}
            elif name == "straighten":
                record[name] = experiments.shadow_straighten(
                    register, boxes, read_box,
                    (("wheel_reader", wheel_shadow.read), ("paddle_reader", paddle_shadow.read)))
        except (OSError, ValueError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
            record[name] = {"error": type(error).__name__}
    return record


def hidden_estimate_due(history, now):
    """When the check that fills a hidden digit is due, if sooner than the planned one (0.5.38)."""
    since = history.get("hidden_digit_since")
    if not history.get("hidden_digit_prompt") or type(since) not in (int, float):
        return None
    due = since + HIDDEN_ESTIMATE_AFTER + 5
    planned = history.get("next_check_at")
    if due <= now or (type(planned) in (int, float) and planned <= due):
        return None
    return due


def log_presort(attempt, image):
    """0.5.41, shadow mode only: would frames with more filled digit fields first have found it sooner?"""
    seen = list(attempt.presort_seen)
    ranks = presort_ranks(seen, attempt.candidate) if len(seen) >= 2 else None
    if ranks is None:
        return
    tested, presorted = ranks
    shadow_log.record("presort", image=image,
                      shadow={"rank": presorted, "fields": [fields for _, fields in seen]},
                      established={"rank": tested, "frames": len(seen), "confirmations": attempt.confirmations},
                      agree=presorted <= tested)


def orientation_shadow(picture, layout, rules):
    """0.5.37, shadow mode only: labels and red rollers versus the frame a setup saved."""
    try:
        with Image.open(io.BytesIO(picture)) as frame:
            frame.load()
            register, _, whole_boxes, fraction_boxes, _ = select_register(
                frame.convert("RGB"), None, layout.box, layout.width, layout.rotation,
                rules["integer_digits"], rules["fraction_digits"], digit_boxes=layout.digit_boxes)
        shadow, established, agree = orientation_check.check(
            picture, register, whole_boxes, fraction_boxes, layout.rotation, rules)
    except (OSError, ValueError, TypeError, KeyError, Image.DecompressionBombError) as error:
        shadow, established, agree = {"error": type(error).__name__}, None, None
    shadow_log.record("orientation", shadow=shadow, established=established, agree=agree)


def experiment_agrees(stable, result):
    """Whether an experiment read the same digits as the check itself, or None when no comparison."""
    if not isinstance(result, dict) or not result.get("reading"):
        return None
    stable_digits, digits = (re.sub(r"[^0-9?]", "", str(value or "")) for value in (stable, result["reading"]))
    if not stable_digits or "?" in stable_digits or "?" in digits:
        return None
    return stable_digits == digits


def log_experiments(record, job):
    """0.5.36: experiment results go to the shadow log; the debug log keeps only that one ran."""
    experiment = record.get("experiment")
    if not isinstance(experiment, dict) or experiment.get("skipped"):
        return record
    stable = experiment.get("stable")
    for name in experiments.EXPERIMENTS:
        if name in experiment:
            shadow_log.record(name, image=job.get("image"), shadow=experiment[name],
                              established={"reading": stable}, agree=experiment_agrees(stable, experiment[name]),
                              load=experiment.get("load"))
    return {**record, "experiment": {"shadow_log": sorted(name for name in experiments.EXPERIMENTS
                                                          if name in experiment)}}


def standstill_agrees(record, before, now):
    """Standstill measured versus the readings of both checks, or None when they cannot tell.

    0.5.43: compared on the positions both checks read; the whole cubic metres and at least one
    decimal must be read in both (with two compared decimals the third one is never read).
    """
    if not isinstance(record, dict) or type(record.get("stationary")) is not bool:
        return None
    pairs = []
    for value in (before, now):
        whole, _, fraction = str(value or "").partition(".")
        pairs.append((whole, fraction))
    (whole_a, fraction_a), (whole_b, fraction_b) = pairs
    if (not whole_a or len(whole_a) != len(whole_b) or not (whole_a + whole_b).isdigit()):
        return None
    common = [(a, b) for a, b in zip(fraction_a, fraction_b) if a.isdigit() and b.isdigit()]
    if not common:
        return None
    return record["stationary"] == (whole_a == whole_b and all(a == b for a, b in common))


def estimate_agrees(estimate, outcome, reading, decimals, integer_digits):
    """Whether the confirmed reading of the same check lies within the estimated range, or None."""
    if outcome not in SUCCESSFUL_CHECKS or type(decimals) is not int or not isinstance(estimate, dict):
        return None
    value = meter_prefix(reading, decimals, integer_digits)
    low, high = (meter_prefix(estimate.get(key), decimals, integer_digits) for key in ("lowest", "highest"))
    if None in (value, low, high):
        return None
    return low <= value <= high


IDLE_PENDING_NOTICE = "App läuft. Wartet auf die nächste automatische Prüfung. Im Hintergrund ist noch eine Nacharbeit offen."


def idle_job(reason, register, boxes, ocr, light, forced, image, now, skip=()):
    """What the waiting time may look at again: the register of the last check, already cut out.

    ``skip``: slots known to be hidden by a reflection; re-reading them costs time for nothing (0.5.15).
    """
    digits = re.sub(r"[^0-9?]", "", ocr or "")
    if reason not in idle_work.REASONS or register is None or not boxes:
        return None
    if reason == "unclear_check" and (len(digits) != len(boxes) or not any(
            digit == "?" and index not in skip for index, digit in enumerate(digits))):
        return None
    return {"reason": reason, "register": register, "boxes": list(boxes), "digits": digits, "stable": ocr,
            "light": light, "forced": forced, "image": image, "at": now, "skip": list(skip)}


def idle_step(job, rules, now, next_check, used, *, sample=None, on_start=None):
    """One small piece of work between two checks; returns (reads used so far, debug record or None).

    Works only with the picture of the last check (no new image, no light), only with a reason
    and only on an idle machine (``idle_work.budget``). The result is diagnostic: it goes to the
    debug log and never changes the meter reading.
    """
    allowed = idle_work.budget(now, job["at"], next_check,
                               system_monitor.snapshot() if sample is None else sample, job["reason"], used)
    if not allowed:
        return used, None
    if on_start is not None and not (job["reason"] == "experiment" and used):
        on_start(job)
    if job["reason"] == "experiment":
        if used:
            return used, None
        result = shadow_experiments(rules, False, job["register"], job["boxes"], job["stable"],
                                    job["light"], job["forced"])
        if not result or result.get("skipped"):
            return used, None
        return idle_work.MAX_READS_PER_WAIT, {"experiment": result}

    def read(picture, digits):
        # The second profile: the check itself already tried the first one on this picture.
        return read_register(picture, job["light"], digits, profile=OCR_PROFILES[1],
                             force_polarity=job["forced"], isolated_digit=True)

    unclear = [index for index, digit in enumerate(job["digits"])
               if digit == "?" and index not in job.get("skip", ())][:allowed]
    reread = [{"position": index + 1, "digit": read_digit(job["register"], job["boxes"][index], read)}
              for index in unclear]
    return used + len(reread), {"reread": reread}


def read_digit(register, box, read, trim_vertical=False):
    left, top, right, bottom = box
    if trim_vertical:
        # Keep the center of the roll and omit the edges of adjacent digits.
        margin = (bottom - top) // 8
        top += margin
        bottom -= margin
    try:
        return read(register.crop((left, top, right, bottom)), digits=1) or "?"
    except (OSError, subprocess.SubprocessError):
        return "?"


TEMPLATE_VETO_GAP = .02


def template_veto(register, box, digit, polarity, light_digits):
    """True when the digit templates clearly prefer another digit than the one Tesseract agreed on.

    Blurred 6 and 5 look alike for Tesseract; on the meter both profiles read a clear 6 as 5
    (20.11.), while the templates still ranked the 6 first. Such a frame is not trusted.
    """
    scores = glyph_scores(register, box, polarity, light_digits)
    if not scores or digit not in scores:
        return False
    best = glyph_match.ranked(scores)[0]
    if best == digit or {best, digit} in glyph_match.CONFUSABLE:
        # The templates themselves mix up 1 and 7 on this meter; they cannot veto there.
        return False
    return scores[best] - scores[digit] >= TEMPLATE_VETO_GAP


def single_digit_frames(boxes, index, size, *, last_roller=False):
    normalized = list(map(list, normalize_digit_boxes(boxes, size)))
    left, top, right, bottom = boxes[index]
    if last_roller and top == 0 and bottom == size[1]:
        # Full-height frames cannot move vertically. Try exposing more of either half of the wheel.
        margin = max(1, (bottom - top) // 14)
        yield left, top, right, bottom - margin
        yield left, top + margin, right, bottom
    # The last roller only turns; moving its frame sideways shows half a digit (a cut-off 9
    # reads as 4). It is centred on the roller beforehand and only moved up and down here.
    axes = (1,) if last_roller else (0,)
    for angle, shifted in local_geometry_trials(normalized, [index], axes=axes):
        if angle:
            break
        dx, dy = (round((moved - old) * length / 1000)
                  for moved, old, length in zip(shifted[index][:2], normalized[index][:2], size))
        dx = max(-left, min(dx, size[0] - right))
        dy = max(-top, min(dy, size[1] - bottom))
        yield left + dx, top + dy, right + dx, bottom + dy
    if not last_roller:
        # Then wider steps up to a quarter of the frame: on a slanted camera the frames of the
        # decimal rollers can sit that far beside the glyph (red border inside, digit cut off).
        width = right - left
        for fraction in (9, 6, 4):
            step = max(2, width // fraction)
            for dx in (-step, step):
                dx = max(-left, min(dx, size[0] - right))
                if dx:
                    yield left + dx, top, right + dx, bottom


def recover_single_digit(layout, pattern, current, whole_digits, fraction_digits, read, available, report, stop, accept,
                         veto=None):
    """Probe each missing slot on this register with nudged frames and two agreeing OCR profiles.

    Only the unclear positions are re-read; every other digit stays as read. All slots have to
    be filled, and the completed value still has to pass ``accept`` (reference, flow and
    previous reading), otherwise nothing changes.
    """
    register, width, whole_boxes, fraction_boxes = layout
    whole = whole_boxes or approximate_whole_boxes(width, register.height, whole_digits)
    boxes = [*whole, *fraction_boxes]
    if len(boxes) != whole_digits + fraction_digits:
        return None, 0
    attempted = 0
    filled = pattern
    moved = boxes.copy()
    positions = [position for position, char in enumerate(pattern) if char == "?"]
    for number, position in enumerate(positions):
        index = position - (position > whole_digits)
        seen = {boxes[index]}
        last_roller = fraction_digits > 0 and index == len(boxes) - 1
        final = number == len(positions) - 1
        found = False
        search = boxes
        if last_roller:
            centre = roll_center(register, boxes)
            left, top, right, bottom = boxes[index]
            if centre is not None and abs(centre - (left + right) / 2) > (right - left) / 8:
                dx = round(centre - (left + right) / 2)
                dx = max(-left, min(dx, register.width - right))
                search = [*boxes[:index], (left + dx, top, right + dx, bottom), *boxes[index + 1:]]
        frames = single_digit_frames(search, index, register.size, last_roller=last_roller)
        if search is not boxes:
            frames = chain([search[index]], frames)
        for box in frames:
            if attempted + 2 > available or stop():
                return None, attempted
            if box in seen or box[2] - box[0] < 8 or box[3] - box[1] < 12:
                continue
            seen.add(box)
            if glyph_clipped(register, box):
                # Part of a digit only: never read it, it would look like another digit.
                report(attempted, box, "unclear", position=position)
                continue
            report(attempted, position=position)
            first = read(box, OCR_PROFILES[0])
            attempted += 1
            if first not in "0123456789" or len(first) != 1 or stop():
                report(attempted, box, "unclear", position=position)
                continue
            report(attempted, position=position)
            second = read(box, OCR_PROFILES[1])
            attempted += 1
            if first != second or (veto is not None and veto(box, first)):
                report(attempted, box, "disagreement", position=position)
                continue
            candidate = filled[:position] + first + filled[position + 1:]
            if final and not accept(candidate + current[len(pattern):]):
                report(attempted, box, "agreement", position=position)
                continue
            report(attempted, box, "accepted" if final else "agreement", position=position)
            filled = candidate
            moved[index] = box
            found = True
            break
        if not found:
            return None, attempted
    return (filled + current[len(pattern):], moved[:whole_digits], moved[whole_digits:]), attempted


def glyph_scores(register, box, polarity, light_digits):
    """Template scores for one digit frame (second opinion next to Tesseract), {} on failure."""
    try:
        return glyph_match.digit_scores(register.crop(box), None if polarity == "auto" else light_digits)
    except (OSError, ValueError, ZeroDivisionError):
        return {}


_digit_pool = None
_digit_pool_lock = Lock()


MAX_DIGIT_WORKERS = 3


def usable_cores():
    cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        if quota != "max":
            cores = min(cores, max(1, int(quota) // int(period)))
    except (OSError, ValueError):
        pass
    return max(1, cores)


# 0.7.36: power-saving mode for small machines (a setting of the automatic checks).
POWER_SAVING_INTERVAL_MINUTES = 15
POWER_SAVING_SETUP_PAUSE = 20
POWER_SAVING_FINE_SEARCH_EVERY = 4
_power_saving = {"on": False}


def power_saving(rules):
    return isinstance(rules, dict) and rules.get("power_saving_enabled") is True


def power_saving_interval(minutes, rules):
    """The check interval in power-saving mode: never shorter than a quarter of an hour."""
    return max(minutes, POWER_SAVING_INTERVAL_MINUTES) if power_saving(rules) else minutes


def setup_capture_pause(pause, round_seconds, rules):
    """Pause before the next setup picture: in power-saving mode at least as long as the work on
    the last picture took, so the machine computes at most half of the time."""
    if not power_saving(rules):
        return pause
    return max(pause, POWER_SAVING_SETUP_PAUSE, round_seconds)


def digit_workers():
    """Parallel single-digit reads, sized by the free CPU and memory right now.

    0.5.47: at most three and always one core less than the machine has, so Home Assistant
    keeps a core of its own; fewer when the load is high or memory runs short (each Tesseract
    process needs up to about 100 MB).
    """
    if _power_saving["on"]:
        return 1
    cores = usable_cores()
    workers = min(MAX_DIGIT_WORKERS, cores - 1)
    try:
        workers = min(workers, int(cores - os.getloadavg()[0]))
    except (AttributeError, OSError):
        pass
    try:
        available = 0
        with open("/proc/meminfo", encoding="ascii") as meminfo:
            for line in meminfo:
                if line.startswith("MemAvailable:"):
                    available = int(line.split()[1]) * 1024
                    break
        if available:
            workers = min(workers, (available - 512 * 1024 ** 2) // (128 * 1024 ** 2))
    except (OSError, ValueError, IndexError):
        pass
    return max(1, workers)


def read_digits_parallel(tasks):
    """Run the single-digit reads of one row side by side and keep their order.

    Every digit costs several Tesseract starts; on a small machine a row took ten seconds and
    more. The reads are independent processes, so the cores can share them (0.5.0).
    ``tasks`` holds callables, or a ready result for a skipped digit.
    """
    global _digit_pool
    pending = [task for task in tasks if callable(task)]
    workers = digit_workers()
    if workers < 2 or len(pending) < 2:
        return [task() if callable(task) else task for task in tasks]
    with _digit_pool_lock:
        if _digit_pool is None:
            _digit_pool = ThreadPoolExecutor(max_workers=MAX_DIGIT_WORKERS, thread_name_prefix="digit")
        pool = _digit_pool
    # The pool is shared; this row uses only as many of its threads as the load allows now.
    gate = BoundedSemaphore(workers)

    def gated(task):
        with gate:
            return task()

    futures = [pool.submit(gated, task) if callable(task) else task for task in tasks]
    return [item.result() if isinstance(item, Future) else item for item in futures]


CELL_ROW_CONFUSABLE = {"1": "7", "7": "1"}


def read_visible_digits(register, integer_width, whole_boxes, fraction_boxes, light_digits, polarity, *, profile,
                        whole_digits=5, fraction_digits=3, deadline=None, prefer_boxes=False, recognize=None,
                        whole_range=None, glyphs=True, parallel=None, needed_fraction=None, assumed_whole="",
                        cell_row=None):
    """Read the register digit by digit; unclear digits come back as "?".

    ``cell_row``: compare with all cells read as one line (``read_cell_row``, 0.5.59) when a
    digit stays unclear. Default: only with the real OCR, not with a supplied test reader.

    ``needed_fraction``: decimal rollers beyond this count are not read at all and stay "?"
    (0.5.0). The routine check does not need them, and the last roller is the slowest to read.
    ``assumed_whole``: leading digits taken over from the confirmed reading instead of being
    read (``read_plan``); only used when every digit has its own frame.
    """
    # Real OCR calls are independent processes and may run side by side; a supplied reader
    # only when the caller says it is safe for threads.
    side_by_side = recognize is None if parallel is None else parallel
    if cell_row is None:
        cell_row = recognize is None
    recognize = recognize or read_register
    gather = read_digits_parallel if side_by_side else (
        lambda tasks: [task() if callable(task) else task for task in tasks])
    if polarity != "auto":
        light_digits = polarity == "light"

    def read(picture, digits=whole_digits):
        kwargs = {"deadline": deadline} if deadline is not None else {}
        return recognize(picture, light_digits, digits, force_polarity=polarity != "auto", profile=profile, **kwargs)

    glared = set()
    if glyphs and len(whole_boxes) == whole_digits:
        try:
            # A flash reflection makes Tesseract invent digits (e.g. a 7) in the washed-out frame.
            frames = [*whole_boxes, *fraction_boxes[:fraction_digits]]
            glared = set(glare_slots(register, frames)) | set(glyph_match.washed_out(register, frames))
        except (OSError, ValueError, ZeroDivisionError):
            glared = set()
    whole = None if prefer_boxes else read(register.crop((0, 0, integer_width, register.height)))
    if whole is not None and glared & set(range(whole_digits)):
        whole = None
    if whole is None:
        taken = assumed_whole if len(whole_boxes) == whole_digits and assumed_whole.isdigit() else ""
        glared -= set(range(len(taken)))
        cells = gather([
            taken[index] if index < len(taken) else
            "?" if index in glared else partial(read_digit, register, box, read, trim_vertical=not prefer_boxes)
            for index, box in enumerate(whole_boxes)])
        scores = []
        if glyphs and len(whole_boxes) == whole_digits:
            scores = [glyph_scores(register, box, polarity, light_digits) for box in whole_boxes]
            cells = [cell if index < len(taken) else "?" if index in glared else glyph_match.combine(cell, score)
                     for index, (cell, score) in enumerate(zip(cells, scores))]
        whole = "".join(cells).ljust(whole_digits, "?")
        if scores and whole_range is not None:
            anchored = glyph_match.anchored_whole(whole, scores, *whole_range)
            if not fraction_digits:
                # 0.7.0: a register without decimals (e.g. the rollers of a water meter) has no
                # digit that changes often. Its last two digits must really be read; taken from
                # the known reading they would confirm any place in the picture as the counter.
                kept = max(0, whole_digits - 2)
                anchored = anchored[:kept] + "".join(
                    "?" if seen == "?" else filled for seen, filled in zip(whole[kept:], anchored[kept:]))
            whole = anchored
        if (prefer_boxes and whole_digits >= 4 and whole.count("?") == 1 and len(whole_boxes) == whole_digits
                and not glared & set(range(whole_digits))):
            # Recover one weak cell with a tightly cropped row read. Keep
            # every independently read cell as a check on OCR alignment.
            top, bottom = min(box[1] for box in whole_boxes), max(box[3] for box in whole_boxes)
            inset = (bottom - top) // 40
            row_box = (whole_boxes[0][0], top + inset,
                       max(integer_width, whole_boxes[-1][2]), bottom - inset)
            try:
                row = read(register.crop(row_box))
                if row is None and row_box[0] > 0:
                    # Give a narrow leading digit slightly more background.
                    margin = max(1, (whole_boxes[0][2] - whole_boxes[0][0]) // 20)
                    row = read(register.crop((max(0, row_box[0] - margin), *row_box[1:])))
            except (OSError, subprocess.SubprocessError):
                row = None
            if row and len(row) == whole_digits and all(a == b or a == "?" for a, b in zip(whole, row)):
                whole = row
    unread = set() if needed_fraction is None else {
        whole_digits + index for index in range(max(0, needed_fraction), fraction_digits)}
    glared |= unread
    fraction_cells = gather([
        "?" if whole_digits + index in glared else partial(read_digit, register, box, read)
        for index, box in enumerate(fraction_boxes[:fraction_digits])])
    if glyphs:
        fraction_cells = ["?" if whole_digits + index in glared
                          else glyph_match.combine(cell, glyph_scores(register, box, polarity, light_digits))
                          for index, (cell, box) in enumerate(zip(fraction_cells, fraction_boxes))]
    if (glyphs and cell_row and len(whole_boxes) == whole_digits and len(whole) == whole_digits
            and "?" in whole + "".join(fraction_cells)):
        # 0.5.59: soft digits of a blurred picture that single-digit OCR misses or misreads
        # (a 9 as 4) are read as one line. Unclear cells are filled where every variant of the
        # line agrees, and a cell contradicting such a line is no longer trusted.
        frames = [*whole_boxes, *fraction_boxes[:len(fraction_cells)]]
        try:
            row = read_cell_row(register, frames, light_digits, force_polarity=polarity != "auto",
                                deadline=deadline)
        except (OSError, ValueError, subprocess.SubprocessError):
            row = None
        if row:
            kept = len(assumed_whole) if assumed_whole.isdigit() else 0
            cells = [*whole, *fraction_cells]
            for index, digit in enumerate(row):
                if index < kept or index in glared or digit == "?" or cells[index] == digit:
                    continue
                if cells[index] == CELL_ROW_CONFUSABLE.get(digit):
                    # A 1 or 7 read on its own is kept: the line itself confuses the two.
                    continue
                if cells[index] == "?" and digit in CELL_ROW_CONFUSABLE:
                    # The flag of a narrow 1 makes the line read 7 (29.11.): a 1 or 7 from the line
                    # is used only where the digit shapes also prefer it to its partner.
                    scores = glyph_scores(register, frames[index], polarity, light_digits)
                    if scores.get(digit, 0.0) <= scores.get(CELL_ROW_CONFUSABLE[digit], 0.0):
                        continue
                cells[index] = digit if cells[index] == "?" else "?"
            whole = "".join(cells[:whole_digits])
            fraction_cells = cells[whole_digits:]
    if glyphs and "?" in whole + "".join(fraction_cells) and digit_library.LIBRARY.digits:
        # 0.4.0: unclear cells compared with this meter's own learned digit shapes.
        bright = bool(light_digits)
        whole_cells = list(whole)
        if len(whole_cells) == whole_digits and len(whole_boxes) == whole_digits:
            for index, box in enumerate(whole_boxes):
                if whole_cells[index] == "?" and index not in glared:
                    learned = learned_digit(register, box, bright, polarity, light_digits)
                    if learned:
                        whole_cells[index] = learned
            whole = "".join(whole_cells)
        for index, box in enumerate(fraction_boxes[:fraction_digits]):
            if index < len(fraction_cells) and fraction_cells[index] == "?" and whole_digits + index not in glared:
                learned = learned_digit(register, box, bright, polarity, light_digits)
                if learned:
                    fraction_cells[index] = learned
    fraction = "".join(fraction_cells)
    return f"{whole}.{fraction.ljust(fraction_digits, '?')}" if fraction_digits else whole


def learned_digit(register, box, bright, polarity, light_digits):
    try:
        cell = register.crop(box)
        return digit_library.LIBRARY.fill(cell, bright, glyph_scores(register, box, polarity, light_digits))
    except (OSError, ValueError, ZeroDivisionError):
        return None


def learn_confirmed_digits(register, boxes, readings, value, light_digits, *, skip_last=False):
    """Teach the digit library from a confirmed check: cells all readings agree on."""
    rows = [str(item).replace(".", "").replace(",", "") for item in readings]
    target = str(value).replace(".", "").replace(",", "")
    if not rows or len(boxes) < len(target) - (1 if skip_last else 0):
        return 0
    cells = []
    for index, digit in enumerate(target):
        if index >= len(boxes) or (skip_last and index == len(target) - 1):
            break
        if digit.isdigit() and all(len(row) > index and row[index] == digit for row in rows):
            try:
                cells.append((register.crop(boxes[index]), digit))
            except (OSError, ValueError):
                continue
    return digit_library.LIBRARY.learn(cells, bool(light_digits)) if cells else 0


def glyph_whole_range(history, rules, zone, captured):
    """Whole cubic metres the meter can show at ``captured`` after the newest known reading.

    Used only as a hint to fill unclear whole digits; the reading itself is checked as before.
    """
    if type(captured) not in (int, float):
        return None
    consumption = history.get("consumption") or {}
    counted = ({"value": consumption["reading_litres"], "time": consumption["timestamp"]}
               if type(consumption.get("reading_litres")) is int
               and type(consumption.get("timestamp")) in (int, float) else None)
    anchor = newest_anchor(history.get("reflection_anchor"), counted, captured)
    anchor = newest_anchor(anchor, manual_reading_anchor(rules, zone), captured)
    bounds = anchor_bounds(anchor, captured, 3, rules.get("max_flow_lph"))
    return (bounds[0] // 1000, bounds[1] // 1000) if bounds else None


# Clockwise quarter turns of the camera picture (0.5.34) as lossless PIL transpositions.
QUARTER_TURNS = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}


def oriented_picture(content, mirrored=False, rotation=0):
    """The picture mirrored and/or turned clockwise by quarter turns, in its own format.

    The original comes back when nothing is to be done or the picture cannot be read.
    """
    turn = QUARTER_TURNS.get(rotation)
    if not mirrored and turn is None:
        return content
    try:
        with Image.open(io.BytesIO(content)) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                return content
            kind = "PNG" if image.format == "PNG" else "JPEG"
            turned = image.convert("RGBA" if kind == "PNG" else "RGB")
        if mirrored:
            turned = ImageOps.mirror(turned)
        if turn is not None:
            turned = turned.transpose(turn)
        with io.BytesIO() as buffer:
            turned.save(buffer, kind, **({} if kind == "PNG" else {"quality": 95}))
            return buffer.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError):
        return content


def mirrored_picture(content):
    """The picture mirrored left to right (0.5.31)."""
    return oriented_picture(content, mirrored=True)


# 0.7.6: large camera pictures. Frames, the search and every stored coordinate work on a picture
# of at most WORK_SIDE pixels, as they always did; only the digits are cut from the full picture.
WORK_SIDE = 800
DETAIL_MARK = b"amr-detail:"
DETAIL_KEEP = 4
_detail_pictures = {}
_detail_lock = Lock()


def working_picture(content):
    """A camera picture reduced to the working size, remembering the full picture for reading.

    Pictures that already fit, and pictures that cannot be read, come back unchanged.
    """
    try:
        with Image.open(io.BytesIO(content)) as image:
            if max(image.size) <= WORK_SIDE or image.format != "JPEG" or image.width * image.height > 2 * MAX_IMAGE_PIXELS:
                return content
            full = image.convert("RGB")
        small = full.copy()
        small.thumbnail((WORK_SIDE, WORK_SIDE), Image.Resampling.LANCZOS)
        key = hashlib.sha256(content).hexdigest()[:24].encode()
        with io.BytesIO() as buffer:
            small.save(buffer, "JPEG", quality=92, comment=DETAIL_MARK + key)
            reduced = buffer.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError):
        return content
    with _detail_lock:
        _detail_pictures[key] = (full, small.size)
        while len(_detail_pictures) > DETAIL_KEEP:
            _detail_pictures.pop(next(iter(_detail_pictures)))
    return reduced


def detail_picture(frame):
    """The full camera picture a working picture was reduced from, or None."""
    mark = frame.info.get("comment") if isinstance(getattr(frame, "info", None), dict) else None
    if not isinstance(mark, bytes) or not mark.startswith(DETAIL_MARK):
        return None
    with _detail_lock:
        kept = _detail_pictures.get(mark[len(DETAIL_MARK):])
    if kept is None or kept[1] != frame.size:
        return None
    return kept[0]


def mirror_capture(result, rules):
    """A captured picture (and its overlay) mirrored and turned the way the setup says.

    0.5.31: some cameras deliver the picture mirror-inverted; the digits then cannot be read in
    any rotation. 0.5.34: a camera hanging sideways or upside down is turned in quarter turns, so
    the counter lies upright for the search. Every picture after that is treated the same way.
    """
    mirrored, rotation = rules.get("image_mirrored") is True, rules.get("image_rotation") or 0
    if result is None:
        return result
    picture, drawn, sample = result
    if mirrored or rotation in QUARTER_TURNS:
        picture = oriented_picture(picture, mirrored, rotation)
        drawn = oriented_picture(drawn, mirrored, rotation) if drawn else drawn
    if not drawn:
        # A picture with a drawn overlay keeps its size: both must lie on top of each other.
        picture = working_picture(picture)
    if picture is result[0] and drawn is result[1]:
        return result
    return picture, drawn, sample


def wizard_camera_preview(source, token, zone, *, full_size=False, mirrored=False, rotation=0):
    mode = source["mode"]
    if mode == "slfork":
        base = source["url"].rstrip("/")
        try:
            picture = get_bytes(base + "/img_tmp/alg.jpg", timeout=5)
        except HTTPError as error:
            if error.code not in (404, 410):
                raise
            error.close()
            picture, _, _ = capture_edge_camera(base, zone)
    elif mode == "slfork_camera":
        picture, _, _ = capture_edge_camera(source["url"].rstrip("/"), zone)
    else:
        try:
            picture, _, _ = capture_camera(source["camera"], "", token, zone, timeout=5,
                                           light=capture_light(source, source["camera"], token))
        except OSError as error:
            reason = camera_problem(source["camera"], token, get_bytes)
            if reason:
                raise CameraOffline(reason) from error
            raise
    picture = oriented_picture(picture, mirrored, rotation)
    try:
        with Image.open(io.BytesIO(picture)) as frame:
            if frame.width * frame.height > MAX_IMAGE_PIXELS:
                raise ValueError("Kamerabild hat zu viele Pixel")
            return calibration_jpeg(frame, frame.size if full_size else (960, 720))
    except Image.DecompressionBombError as error:
        raise ValueError("Kamerabild hat zu viele Pixel") from error


def calibration_jpeg(frame, max_size):
    image = frame.convert("RGB")
    image.thumbnail(max_size, Image.Resampling.LANCZOS)
    with io.BytesIO() as buffer:
        image.save(buffer, "JPEG", quality=84)
        return buffer.getvalue()


def approximate_whole_boxes(width, height, count):
    return [(width * index // count, 0, width * (index + 1) // count, height)
            for index in range(count)]


def draw_test_preview(register, integer_width, whole_boxes, fraction_boxes, reading,
                      whole_digits=5, fraction_digits=3, readings=None, composed=False, pending=False, suspected_slots=(), visible_slots=None,
                      filled_slots=(), quiet_slots=()):
    """Mark OCR digit regions and the actual read characters for manual diagnostics.

    Green: a digit was read without observed variation; yellow: attempts disagreed
    or a digit position is suspected; red: the position remains unclear.
    The coordinates are approximate for manually configured crops without digit frames.
    They do NOT assert a match against the reference value.
    """
    annotated = register.convert("RGB")
    draw = ImageDraw.Draw(annotated)
    h, w = annotated.height, annotated.width
    if w <= 0 or h <= 0:
        raise ValueError("Leerer OCR-Ausschnitt")
    whole_width = max(1, min(integer_width, w))
    boxes = (list(whole_boxes[:whole_digits]) if len(whole_boxes) >= whole_digits
             else approximate_whole_boxes(whole_width, h, whole_digits))
    fraction = list(fraction_boxes[:fraction_digits])
    if fraction_digits and not fraction and whole_width < w:
        fraction = [
            (whole_width + (w - whole_width) * i // fraction_digits, 0,
             whole_width + (w - whole_width) * (i + 1) // fraction_digits, h)
            for i in range(fraction_digits)
        ]
    chars = (str(reading or "").split(".", 1)[0].ljust(whole_digits, "?")[:whole_digits]
             + str(reading or "").split(".", 1)[-1].ljust(fraction_digits, "?")[:fraction_digits]
             if fraction_digits and "." in str(reading or "")
             else str(reading or "").ljust(whole_digits, "?")[:whole_digits])
    uncertain = set()
    if composed:
        uncertain.update(index for index, char in enumerate(chars) if char.isdigit())
    elif readings:
        normalized = []
        for value in readings:
            parts = str(value or "").split(".", 1)
            digits = parts[0].ljust(whole_digits, "?")[:whole_digits]
            if fraction_digits:
                fraction_text = (parts[1] if len(parts) > 1 else "").ljust(fraction_digits, "?")[:fraction_digits]
                digits += fraction_text
            normalized.append(digits)
        for index, char in enumerate(chars):
            votes = [value[index] if index < len(value) else "?" for value in normalized]
            if char.isdigit() and any(vote != char for vote in votes):
                uncertain.add(index)
    stroke = max(2, min(6, w // 240))
    for idx, box in enumerate(boxes + fraction):
        if idx >= len(chars):
            break
        if visible_slots is not None and idx not in visible_slots:
            continue
        l, t, r, b = [int(coord) for coord in box]
        if not (0 <= l < r <= w and 0 <= t < b <= h):
            continue
        if pending:
            color = (71, 157, 194)
        elif idx in filled_slots:
            # 0.5.15: a hidden digit filled in from the meter reading is not a read digit.
            color = (241, 184, 54)
        elif idx in quiet_slots and not chars[idx].isdigit():
            # 0.5.15: a roller that was not compared (e.g. turning) is grey,
            # not alarm red – the check did not depend on it.
            color = (128, 140, 150)
        elif idx in uncertain or idx in suspected_slots:
            color = (241, 184, 54)
        else:
            color = (36, 170, 92) if chars[idx].isdigit() else (203, 65, 77)
        draw.rectangle((l, t, r - 1, b - 1), outline=color, width=stroke)
        # The label is drawn on a filled patch for contrast against the counter.
        label = str(idx + 1) if pending else chars[idx]
        draw.rectangle((l, t, min(r, l + max(15, w // 45)), min(b, t + 16)),
                       fill=color)
        draw.text((l + 3, t + 2), label, fill=(255, 255, 255))
    return annotated


def digit_field(picture, boxes, margin=DIGIT_FIELD_MARGIN):
    """The picture cut to the digit frames plus a small margin; None without frames."""
    frames = [tuple(int(value) for value in box) for box in boxes if box]
    if not frames:
        return None
    left, top = min(box[0] for box in frames), min(box[1] for box in frames)
    right, bottom = max(box[2] for box in frames), max(box[3] for box in frames)
    pad = round((bottom - top) * margin)
    area = (max(0, left - pad), max(0, top - pad),
            min(picture.width, right + pad), min(picture.height, bottom + pad))
    if area[2] <= area[0] or area[3] <= area[1]:
        return None
    return picture.crop(area).convert("RGB")


def transfer_jpeg(picture):
    rgb = picture.convert("RGB")
    for width in (640, 560, 480, 400, 320, 240, 160):
        resized = rgb.copy()
        resized.thumbnail((width, width), Image.Resampling.LANCZOS)
        for quality in (88, 78, 68, 58, 48):
            with io.BytesIO() as stream:
                resized.save(stream, format="JPEG", quality=quality, optimize=True)
                jpeg = stream.getvalue()
            if len(jpeg) <= MAX_TRANSFER_BYTES:
                return jpeg, resized.size
    raise ValueError("JPEG lässt sich nicht auf die Übertragungsgröße verkleinern")


def standalone_calibration_reference(rules, source, source_key, captured, previous):
    """Use a recent reading from this meter until a newer automatic reading takes over."""
    saved = rules.get("calibration_reference")
    if not isinstance(saved, dict) or saved.get("source") != calibration_source_id(source):
        return None
    stamp, precision = saved.get("time"), saved.get("precision")
    if (type(stamp) not in (int, float) or not 0 < captured - stamp <= FRESH_SAMPLE_AGE
            or type(precision) is not int or not rules["decimals"] <= precision <= rules["fraction_digits"]
            or saved.get("integer_digits") != rules["integer_digits"]
            or (previous.get("source") == source_key and previous.get("timestamp", 0) >= stamp)):
        return None
    reading = saved.get("reading")
    if meter_prefix(reading, precision, rules["integer_digits"]) is None:
        return None
    counter = accumulate_consumption({}, source_key, stamp, reading, precision,
                                     rules["max_flow_lph"], rules["integer_digits"])
    return {"counter": counter, "reading": reading, "image_id": saved.get("image_id")}


def atomic_write(destination, content, mode):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, delete=False) as handle:
        temp_path = Path(handle.name)
        try:
            handle.write(content)
            handle.close()
            os.chmod(temp_path, mode)
            temp_path.replace(destination)
        finally:
            temp_path.unlink(missing_ok=True)


def publish(data, jpeg, size, history, now, token, review_after=REVIEW_AFTER):
    digest = hashlib.sha256(jpeg).hexdigest()
    payload = {
        "state": data["esp_timestamp"],
        "attributes": {
            "friendly_name": "Meter OCR Kontrollbild" + LABEL_SUFFIX,
            **data,
            **rolling_summary(history, now, review_after),
            "decimal_places": history.get("comparison_decimals", 0),
            "ocr_display": history.get("ocr_value"),
            "ocr_status": history["status"],
            "ocr_value": history.get("ocr_value"),
            "width": size[0],
            "height": size[1],
            "jpeg_sha256": digest,
            "jpeg_base64": base64.b64encode(jpeg).decode("ascii"),
        },
    }
    publish_state(CORE_URL, payload, token)


def publish_check(history, now, token, review_after=REVIEW_AFTER):
    summary = rolling_summary(history, now, review_after)
    payload = {
        "state": "review_due" if summary["review_due"] else history["check_status"],
        "attributes": {"friendly_name": "Meter OCR Prüfstatus" + LABEL_SUFFIX,
                       **summary, **history.get("slfork_diagnostics", {})},
    }
    publish_state(f"http://supervisor/core/api/states/{CHECK_ENTITY}", payload, token)


def standalone_reading(camera, sample, ocr, decimals, previous, integer_digits=5):
    """Keep a majority reading only if it does not go backwards at shared precision."""
    latest = {"camera": camera, "reading": ocr, "decimals": decimals,
              "integer_digits": integer_digits, "image_time": sample["esp_timestamp"]}
    if (previous and previous["camera"] == camera
            and previous.get("integer_digits", integer_digits) == integer_digits):
        common = min(decimals, previous["decimals"])
        if meter_prefix(ocr, common, integer_digits) < meter_prefix(previous["reading"], common, integer_digits):
            return None
    return latest


def cautious_coarse_reading(ocr, readings, decimals, integer_digits=5):
    """The reading to show after a check that was confirmed with fewer decimals (0.7.27).

    ``decimals`` is the reduced precision. While the first roller left out passes from 9 to 0
    it carries the roller before it along; that one is then between two numbers and may be
    read as the higher one already (10727.8 shown, 10727.72 read fully a little later). Unless
    the single readings show the roller left out clearly away from that change, the lower of
    the two possible values is shown. The booking keeps using ``ocr``.
    """
    text = str(ocr or "")
    position = integer_digits + 1 + decimals
    if type(decimals) is not int or decimals < 1 or len(text) < position:
        return ocr
    seen = {str(value)[position] for value in readings or ()
            if len(str(value)) > position and str(value)[position].isdigit()}
    if seen and not seen & {"9", "0"}:
        return ocr
    prefix = meter_prefix(text, decimals, integer_digits)
    if prefix is None or prefix < 1:
        return ocr
    digits = str(prefix - 1).zfill(integer_digits + decimals)
    return digits[:-decimals] + text[integer_digits] + digits[-decimals:]


def confirmed_by_coarse(previous, lowered, ocr):
    """The shown reading with the picture time of a coarser check that confirmed it, or None.

    ``lowered`` carries the cautious value of that check, ``ocr`` what it really read: 10782.42
    shown and 10782.4 read keeps 10782.42 with the new time (0.7.28).
    """
    if not (isinstance(previous, dict) and isinstance(lowered, dict)):
        return None
    read = {**lowered, "reading": ocr}
    kept = keep_finer_reading(previous, read)
    return None if kept is read else kept


def keep_finer_reading(previous, latest):
    """A coarser check (trailing roller turning) must not step the shown reading back.

    10507.86 followed by a one-decimal 10507.8 keeps 10507.86 (support round 22.11.):
    the coarse value only confirms the finer one. A finer or higher reading replaces it.
    """
    if not (isinstance(previous, dict) and isinstance(latest, dict)):
        return latest
    digits = latest.get("integer_digits", 5)
    if (previous.get("camera") != latest.get("camera")
            or previous.get("integer_digits", digits) != digits
            or type(previous.get("decimals")) is not int or type(latest.get("decimals")) is not int
            or previous["decimals"] <= latest["decimals"]):
        return latest
    common = latest["decimals"]
    old_prefix = meter_prefix(previous.get("reading"), common, digits)
    if old_prefix is None or old_prefix != meter_prefix(latest.get("reading"), common, digits):
        return latest
    return {**previous, "image_time": latest.get("image_time", previous.get("image_time"))}


def shown_reading(history, camera):
    """The reading the meter sensor shows for this camera now, as (litres, step), or None.

    The last standalone reading, otherwise the booked value publish_standalone falls back to
    after a new setup or reset (0.5.30).
    """
    last = history.get("standalone_reading")
    if isinstance(last, dict) and last.get("camera") == camera:
        decimals = last.get("decimals")
        if type(decimals) is not int or not 0 <= decimals <= 3:
            return None
        prefix = meter_prefix(last.get("reading"), decimals, last.get("integer_digits", 5))
        return None if prefix is None else (prefix * 10 ** (3 - decimals), 10 ** (3 - decimals))
    counter = history.get("consumption")
    if not (isinstance(counter, dict) and isinstance(counter.get("source"), list)
            and camera in counter["source"] and type(counter.get("anchor_litres")) is int):
        return None
    litres, step = counter["anchor_litres"], counter.get("anchor_step") or counter.get("step_litres") or 1
    pending = counter.get("pending_litres")
    if type(pending) is int and pending > litres:
        litres, step = pending, counter.get("pending_step") or step
    return litres, step


def next_standalone(history, latest, lower_recovered=False):
    """The standalone reading to show after this check, or None to keep the shown one.

    0.5.30: the shown reading never steps back unless the consumption logic proved the
    higher reading a misread (lower_recovered). After a new setup a filled hidden digit
    showed 10513.42 although 10514.0 had been shown before.
    """
    shown = None if lower_recovered else shown_reading(history, latest.get("camera"))
    decimals = latest.get("decimals")
    if shown is not None and type(decimals) is int and 0 <= decimals <= 3:
        prefix = meter_prefix(latest.get("reading"), decimals, latest.get("integer_digits", 5))
        step = 10 ** (3 - decimals)
        if prefix is not None and prefix * step + max(step, shown[1]) <= shown[0]:
            return None
        # 0.7.34: a finer reading just below a coarser shown one (10800.8 shown after a check with
        # one decimal less, then 10800.79 read) does not step the shown reading back either; it
        # stays until a reading reaches it.
        if prefix is not None and step < shown[1] and prefix * step < shown[0]:
            return None
    return keep_finer_reading(history.get("standalone_reading"), latest)


def pointer_total(history):
    """The reading including the pointer dials as the pointer check last took it over, or None."""
    known = history.get("pointer_reading")
    if not isinstance(known, dict) or known.get("search") != POINTER_SEARCH:
        return None
    total = known.get("total")
    return total if type(total) in (int, float) and total >= 0 else None


def update_precise_consumption(history, kind):
    """0.7.19: keep the consumption to the litre for water meters with pointer dials.

    Changes ``history["precise_consumption"]`` only; the roller bookkeeping is not touched.
    """
    known = history.get("precise_consumption")
    state = None
    if kind == "water":
        total = pointer_total(history)
        litres = None if total is None else int(total * 1000 + 1e-6)
        _result, state = precise_total(history.get("consumption"), litres, known)
    if state is None:
        history.pop("precise_consumption", None)
    else:
        history["precise_consumption"] = state


def reading_with_pointers(history, value, captured, kind):
    """0.7.19: the reading of a water meter with pointer dials is shown including the pointers.

    ``value`` is the reading of the rollers as shown so far. The pointers are added when their
    last reading was taken over at or after that roller reading and fits to it. What was shown
    never steps back; when the rollers have moved on without the pointers, the rollers count.
    """
    total = pointer_total(history) if kind == "water" else None
    try:
        rollers = float(value)
    except (TypeError, ValueError):
        return value
    shown = history.get("reading_with_pointers")
    if type(shown) not in (int, float) or abs(shown - rollers) > 1.2:
        shown = None
    known = history.get("pointer_reading") if total is not None else {}

    def moment(value):
        """Image times are kept as seconds or as ISO text, depending on the source."""
        if type(value) in (int, float):
            return float(value)
        try:
            return datetime.fromisoformat(str(value)).timestamp()
        except (TypeError, ValueError):
            return None

    accepted, taken = moment(known.get("accepted_time")), moment(captured)
    fresh = (total is not None and accepted is not None
             and (taken is None or accepted >= taken - 1)
             and abs(total - rollers) <= 1.2)
    if fresh:
        best = max(total, shown or 0)
    elif shown is not None:
        best = max(shown, rollers)
    else:
        history.pop("reading_with_pointers", None)
        return value
    history["reading_with_pointers"] = best
    dials = known.get("dials") if total is not None else None
    places = dials if type(dials) is int and 1 <= dials <= 4 else 3
    return f"{best:.{places}f}"


def publish_standalone(history, camera, token, kind="gas"):
    last = history.get("standalone_reading")
    value = shown_rollers = "unavailable"
    captured = None
    is_fallback = False
    if last and last["camera"] == camera:
        digits = last.get("integer_digits", 5)
        value = last["reading"][:digits + (last["decimals"] + 1 if last["decimals"] else 0)]
        captured = last["image_time"]
        is_fallback = history.get("check_status") != "ocr_only"
        shown_rollers = value
        value = reading_with_pointers(history, value, captured, kind)
    else:
        # No reading yet after a new setup or reset: keep showing the last booked value
        # instead of "unavailable" (dashboards and statistics would show a gap).
        counter = history.get("consumption")
        if (isinstance(counter, dict) and isinstance(counter.get("source"), list)
                and camera in counter["source"] and type(counter.get("anchor_litres")) is int):
            litres, step = counter["anchor_litres"], counter.get("anchor_step") or counter.get("step_litres") or 1
            captured = counter.get("anchor_time")
            pending = counter.get("pending_litres")
            if type(pending) is int and pending > litres:
                # The newer reading was already shown before the reset; the sensor must not
                # step back to the older booked value (support round 21.11.).
                litres, step = pending, counter.get("pending_step") or step
                captured = counter.get("pending_time") or captured
            decimals = {1: 3, 10: 2, 100: 1}.get(step, 0)
            value = f"{litres / 1000:.{decimals}f}"
            is_fallback = True
    payload = {
        "state": value,
        "attributes": {"friendly_name": "Meter OCR Zählerstand" + LABEL_SUFFIX,
                       "unit_of_measurement": METER_KINDS.get(kind, METER_KINDS["gas"])[0],
                       "device_class": METER_KINDS.get(kind, METER_KINDS["gas"])[1], "source_camera": camera, "last_successful_image": captured,
                       "is_fallback": is_fallback},
    }
    if value != shown_rollers:
        payload["attributes"]["rollers"] = shown_rollers
    publish_state(f"http://supervisor/core/api/states/{OCR_ENTITY}", payload, token)


# 0.7.21: the pointers of one picture are read once and used twice - before the booking to
# check the rollers and afterwards for the reading with decimals.
_dial_readings = {}


def read_dials(history, picture, rules, rotation_adjustment=0, *, image=None):
    """The pointer dials of ``picture`` with what is known about them (cached per picture)."""
    upright = (rules.get("rotation") or 0) + (rules.get("rotation_fine") or 0) + (rotation_adjustment or 0)
    known = history.get("pointer_reading") if isinstance(history.get("pointer_reading"), dict) else {}
    # Order and turning direction of the dials are fixed once they are known: the usual build
    # after one reading, any other only after three readings that agree on it.
    votes = known.get("layout_votes") if isinstance(known.get("layout_votes"), dict) else {}
    usual = "0:" + pointer_dials.TURNS[0]
    fixed_key = usual if votes.get(usual) else next((key for key, count in votes.items() if count >= 3), None)
    fixed = None
    if fixed_key:
        reverse, _, turn = fixed_key.partition(":")
        fixed = {"reversed": reverse == "1", "turn": turn}
    # 0.7.17: readings of the earlier search are not carried on - they could hold a red
    # reflection as a dial. The turning direction learnt stays.
    if known and known.get("search") != POINTER_SEARCH:
        known = {"layout_votes": votes} if votes else {}
    if image is None:
        try:
            with Image.open(io.BytesIO(picture)) as opened:
                if opened.width * opened.height > MAX_IMAGE_PIXELS:
                    return None
                image = opened.convert("RGB")
        except (OSError, ValueError, Image.DecompressionBombError):
            return None
    # The dials found once are read where they stand, each against its own light.
    places = known.get("places") if isinstance(known.get("places"), dict) else None
    if places and places.get("size") != [image.width, image.height]:
        places = None
    key = (hashlib.sha1(picture).hexdigest(), round(upright, 2), fixed_key,
           json.dumps(places, sort_keys=True) if places else None)
    found = _dial_readings.get(key)
    if found is None:
        shapes = pointer_dials.find_pointers(image, places)
        found = (shapes, pointer_dials.read_pointers(shapes, upright, layout=fixed))
        _dial_readings.clear()
        _dial_readings[key] = found
    result = found[1]
    # 0.7.29: all dials but the coarsest found - its number follows from the stored total.
    wanted = known.get("dials") or 0
    if (result is not None and wanted >= 3 and len(result["digits"]) == wanted - 1
            and type(known.get("total")) in (int, float)
            and pointer_dials.trailing_dials(result["centres"], known.get("centres"))):
        result = pointer_dials.with_coarsest(result, known["total"]) or result
    return {"upright": upright, "known": known, "votes": votes, "fixed_key": fixed_key, "fixed": fixed,
            "places": places, "shapes": found[0], "result": result}


def moment_of(value):
    """Image times are kept as seconds or as ISO text, depending on the source."""
    if type(value) in (int, float):
        return float(value)
    try:
        return datetime.fromisoformat(str(value)).timestamp()
    except (TypeError, ValueError):
        return None


def rollers_by_pointers(history, picture, rules, reading, captured, rotation_adjustment=0):
    """0.7.21: check the whole cubic metres of the rollers against the pointer dials.

    Returns ``(reading, note)``. The reading comes back unchanged when it fits; the last roller
    is set to the number the pointers prove while it turns or lags; a reading higher than the
    pointers and the time since allow gets an unreadable last roller ("?"), so it is neither
    booked nor confirmed by a second picture. Only for water meters with pointer dials, whose
    rollers show whole cubic metres.
    """
    if (rules.get("meter_kind") != "water" or rules.get("fraction_digits") not in (0, None)
            or not isinstance(reading, str)):
        return reading, None
    # 0.7.29: a last roller that cannot be read (it turns for hours while the first dial runs
    # through its last numbers) is taken from the pointers, see below.
    unreadable = not reading.isdigit()
    if unreadable and not (reading.endswith("?") and 1 <= reading.count("?") <= 2
                           and len(reading) - reading.count("?") >= 2
                           and reading.replace("?", "").isdigit()):
        return reading, None
    known = history.get("pointer_reading") if isinstance(history.get("pointer_reading"), dict) else {}
    previous = known.get("total") if known.get("search") == POINTER_SEARCH else None
    if type(previous) not in (int, float):
        return reading, None
    # A run of lower readings that is being checked (correction of an earlier misread) is the
    # better reference: the stored total may be the misread.
    # 0.7.40: the stored total itself is kept as ``stored``. A filled last roller is worked out
    # from it alone, so a fill never gives less than the stored total: a single misread lower
    # number started such a series once, every following fill took that lower number, and the
    # fills themselves confirmed the misread as a correction.
    stored = previous
    series = history.get("lower_series")
    if isinstance(series, list) and series and isinstance(series[-1], list) and len(series[-1]) >= 2 \
            and type(series[-1][1]) is int and series[-1][1] // 1000 < int(previous):
        previous = series[-1][1] // 1000 + (previous % 1)
    # 0.7.22: the time of the last taken-over pointer reading (``at``, seconds) and the time of
    # this picture; without a picture time "now" - never a long default that would allow a jump.
    since = known.get("at") if type(known.get("at")) in (int, float) else moment_of(known.get("accepted_time"))
    now = moment_of(captured)
    if now is None:
        now = time.time()
    hours = max(0.0, (now - since) / 3600) if since is not None else 1.0
    # 0.7.23: the flow this meter really reaches (learnt like for the jump check), not the
    # configured maximum - with 6 m³/h half an hour would allow almost three cubic metres.
    flow = (jump_flow_limit(history, rules.get("max_flow_lph") or DEFAULT_FLOW_LPH) or DEFAULT_FLOW_LPH) / 1000
    dials = read_dials(history, picture, rules, rotation_adjustment)
    result = dials and dials["result"]
    # A coarsest dial worked out from the stored total that has just moved to its next number
    # is not yet confirmed (pointer_reading waits for the next reading): not used here.
    complete = (result is not None and len(result["digits"]) >= (known.get("dials") or 0)
                and not (result.get("completed") and result.get("crossed")))
    if unreadable:
        return roller_from_pointers(reading, stored, result if complete else None, hours, flow)
    read = int(reading)
    # 0.7.40: a reading that fits the stored total and the pointers is not made unreadable by a
    # lower series that lies two or more whole cubic metres below: that is no turning roller
    # read as its neighbour, the lower number was the misread.
    if (complete and previous < stored and int(stored) - int(previous) >= 2
            and read in pointer_dials.possible_wholes(stored, result["fraction"], hours, flow)):
        debug_log.record(kind="rollers_by_pointers", read=read, previous=round(stored, 4),
                         fraction=round(result["fraction"], 4), hours=round(hours, 2), how="fits_stored")
        return reading, None
    if not complete:
        # Without the pointers a roller step is taken only where the dials stood in the second
        # half of their turn; more than half a cubic metre needs the pointers or the time.
        # 0.7.22: and never more than can have run since the stored total.
        if (read > int(previous) and previous % 1 < .5 and hours * flow < .5) or \
                read > previous + hours * flow + pointer_dials.WHOLE_TOLERANCE:
            debug_log.record(kind="rollers_by_pointers", read=read, previous=round(previous, 4),
                             hours=round(hours, 2), how="no_pointers")
            return reading[:-1] + "?", "Rollen-Sprung ohne lesbare Zeiger, diesmal nicht übernommen."
        return reading, None
    whole, how = pointer_dials.whole_by_pointers(read, previous, result["fraction"], hours, flow)
    if how == "fits" and read == int(previous):
        return reading, None
    if how in ("fits", "lower"):
        debug_log.record(kind="rollers_by_pointers", read=read, previous=round(previous, 4),
                         fraction=round(result["fraction"], 4), hours=round(hours, 2), how=how)
        return reading, None
    debug_log.record(kind="rollers_by_pointers", read=read, previous=round(previous, 4),
                     fraction=round(result["fraction"], 4), hours=round(hours, 2), how=how, whole=whole)
    if whole is None:
        return reading[:-1] + "?", (f"Rollen {read} passen nicht zu den Zeigern (,"
                                    f"{str(round(result['fraction'], 4))[2:]}), diesmal nicht übernommen.")
    corrected = str(whole).zfill(len(reading))
    if len(corrected) != len(reading):
        return reading, None
    return corrected, f"Letzte Rolle nach den Zeigern: {read} -> {whole}."


def roller_from_pointers(reading, previous, result, hours, flow):
    """0.7.29: the unreadable last roller of ``reading`` (e.g. "0050?") from the pointer dials.

    Just before a full cubic metre the last roller stands between two numbers, with standing
    water for hours; every check ended unclear and the pointers were not looked at, so the
    consumption was booked hours late. The stored total and the pointers leave one whole number
    (the smallest that fits, never ahead); it is taken when the rollers that were read agree
    and the reading has moved on by no more than one small step. Returns ``(reading, note)``.
    """
    def unchanged(why):
        debug_log.record(kind="rollers_by_pointers", read=reading, previous=round(previous, 4),
                         fraction=round(result["fraction"], 4) if result else None,
                         hours=round(hours, 2), how=why)
        return reading, None

    if result is None:
        return unchanged("unreadable_no_pointers")
    wholes = pointer_dials.possible_wholes(previous, result["fraction"], hours, flow)
    if not wholes:
        return unchanged("unreadable_no_fit")
    whole = wholes[0]
    if whole + result["fraction"] - previous > pointer_dials.SMALL_STEP:
        return unchanged("unreadable_large_step")
    filled = str(whole).zfill(len(reading))
    if len(filled) != len(reading) or any(seen not in ("?", digit) for seen, digit in zip(reading, filled)):
        return unchanged("unreadable_rollers_differ")
    debug_log.record(kind="rollers_by_pointers", read=reading, previous=round(previous, 4),
                     fraction=round(result["fraction"], 4), hours=round(hours, 2), how="filled", whole=whole)
    return filled, f"Rolle(n) nach den Zeigern ergänzt: {reading} -> {filled}."


def take_back_roller_jump(updated, new_counter, picture, rules, rotation_adjustment=0):
    """0.7.21: take back a booked roller step that the pointer dials disprove.

    Runs when lower readings have proved the stored reading wrong (correction of a misread). On
    a water meter with pointer dials the earlier booking is taken back as well, when the step
    was whole cubic metres and the pointers stand where they stood: the rollers moved on in the
    picture only, no water ran. Returns the litres taken back (0 when nothing was changed).
    """
    if rules.get("meter_kind") != "water" or not isinstance(new_counter, dict):
        return 0
    # The lower reading proved correct (``floor``); the anchor still holds the misread.
    old, new = new_counter.get("anchor_litres"), new_counter.get("floor_litres")
    if type(old) is not int or type(new) is not int:
        return 0
    step = old - new
    if step <= 0 or step % 1000 or step > 3000:
        return 0
    known = updated.get("pointer_reading") if isinstance(updated.get("pointer_reading"), dict) else {}
    stored = known.get("total") if known.get("search") == POINTER_SEARCH else None
    dials = read_dials(updated, picture, rules, rotation_adjustment)
    result = dials and dials["result"]
    if type(stored) not in (int, float) or result is None:
        return 0
    fraction = result["fraction"]
    moved = (fraction - stored % 1 + .5) % 1 - .5
    if not -pointer_dials.WHOLE_TOLERANCE <= moved <= pointer_dials.WHOLE_TOLERANCE:
        return 0
    corrected_total = round(new // 1000 + max(fraction, stored % 1), len(result["digits"]))
    drop = int(round((stored - corrected_total) * 1000))
    total, start = new_counter.get("total_litres"), new_counter.get("start_total")
    if type(total) is int:
        new_counter["total_litres"] = max(start if type(start) is int else 0, total - step)
    # Counting goes on from the proved reading, not from the misread.
    new_counter.update(anchor_litres=new, anchor_time=new_counter.get("timestamp"),
                       anchor_step=new_counter.get("step_litres") or 1000, reading_litres=new)
    if type(new_counter.get("pending_litres")) is int and new_counter["pending_litres"] > new:
        new_counter.update(pending_litres=None, pending_time=None, pending_step=None)
    precise = updated.get("precise_consumption")
    if isinstance(precise, dict) and type(precise.get("total_litres")) is int and drop > 0:
        updated["precise_consumption"] = {**precise, "total_litres": max(0, precise["total_litres"] - drop)}
    pointer = dict(known)
    pointer.pop("pending", None)
    pointer.update(total=corrected_total, published=corrected_total)
    updated["pointer_reading"] = pointer
    if type(updated.get("reading_with_pointers")) in (int, float):
        updated["reading_with_pointers"] = corrected_total
    # The wrong number of the last roller may have been learnt as a digit shape: forget it
    # while it rests on a few pictures only.
    wrong = str(old // 1000)[-1]
    digit_library.LIBRARY.forget(wrong, digit_library.MIN_SAMPLES)
    debug_log.record(kind="roller_jump_taken_back", litres=step, pointer_litres=drop, total=corrected_total)
    print(f"Rollen-Sprung um {step // 1000} m³ zurückgenommen: die Zeiger standen still ({corrected_total} m³)")
    return step


def pointer_reading(history, picture, rules, reading, token, image_time, *, rotation_adjustment=0, publish=None):
    """Water meter: read the red pointer dials and publish the reading with decimals (0.7.0).

    ``reading`` is the text read from the rollers. The rollers stay the reading of the app; the
    pointers add the decimals in two sensors of their own. Returns a short remark for the check
    detail, "" when the meter has no readable pointers.
    """
    if rules.get("meter_kind") != "water":
        return ""
    publish = publish or publish_state
    try:
        with Image.open(io.BytesIO(picture)) as opened:
            if opened.width * opened.height > MAX_IMAGE_PIXELS:
                return ""
            image = opened.convert("RGB")
    except (OSError, ValueError, Image.DecompressionBombError):
        return ""
    dials = read_dials(history, picture, rules, rotation_adjustment, image=image)
    upright, known, votes = dials["upright"], dials["known"], dials["votes"]
    fixed_key, fixed, places = dials["fixed_key"], dials["fixed"], dials["places"]
    shapes, result = dials["shapes"], dials["result"]
    # The reading of this picture is used up; the next check reads its own picture.
    _dial_readings.clear()
    whole_text = str(reading or "").split(".")[0].split(",")[0]
    whole = int(whole_text) if whole_text.isdigit() else None
    # 0.7.29: ``result`` may hold the coarsest dial worked out from the stored total; what was
    # really seen in the picture is ``seen``.
    completed = bool(result and result.get("completed"))
    seen = result["seen"] if completed else result
    count = len(result["digits"]) if result else 0
    full = result is not None and count >= (known.get("dials") or 0)
    # The dials found once are kept with their places: with a pointer missing in between the
    # digits would shift. Only the finest dials may be missing (they lie at the edge of the
    # light) - or the coarsest one, whose number follows from the stored total.
    usable = result is not None and (full or pointer_dials.leading_dials(result["centres"], known.get("centres")))
    state = ("keine Zeiger gelesen" if result is None else "Zeiger unvollständig" if not usable
             else "gröbster Zeiger ergänzt" if completed else "vollständig" if full else "feinste Zeiger fehlen")
    debug_log.record(kind="pointer_dials", found=len(shapes), upright=round(upright, 1), whole=whole,
                     digits="".join(str(digit) for digit in result["digits"]) if result else None,
                     values=result["values"] if result else None, mismatch=result["mismatch"] if result else None,
                     angles=[round(shape["angle"]) for shape in shapes], fixed=fixed_key,
                     places=len(places["centres"]) if places else 0,
                     contrast=[round(shape["contrast"], 2) for shape in shapes if "contrast" in shape],
                     state=state)
    # 0.7.14: what the app takes for the pointers is drawn into a picture for the overview.
    try:
        drawn = pointer_dials.picture(image, shapes, seen, whole=whole)
        if drawn:
            atomic_write(POINTER_PICTURE, drawn, 0o600)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Zeigerbild konnte nicht gespeichert werden: {type(error).__name__}")
    if result is None:
        return ""
    if not usable:
        return "Zeiger: nicht alle Zeiger erkannt, Nachkommastellen diesmal ausgelassen."
    if fixed is None and result["mismatch"] > pointer_dials.MAX_MISMATCH:
        return ""
    fraction_text = f"{result['fraction']:.{count}f}"
    attributes = {"dials": count, "digits": "".join(str(digit) for digit in result["digits"]),
                  "pointer_values": result["values"], "mismatch": result["mismatch"], "last_image": image_time,
                  "coarsest_from_stored": completed}
    publish(f"http://supervisor/core/api/states/{POINTER_ENTITY}", {
        "state": fraction_text,
        "attributes": {"friendly_name": "Meter OCR Zeiger Nachkommastellen" + LABEL_SUFFIX,
                       "unit_of_measurement": "m³", "icon": "mdi:gauge", **attributes}}, token)
    previous = known.get("total") if type(known.get("total")) in (int, float) else None
    total = pointer_dials.combine(whole, result, previous)
    if total is None:
        return f"Zeiger: ,{fraction_text[2:]} (Rollen nicht sicher gelesen)."
    if previous is not None and full and 0 < previous - total <= POINTER_HOLD:
        # 0.7.20: read a trace lower with the water standing still - the stand stays.
        total = previous
    # 0.7.24: with the water standing still a trace higher was taken at once while a trace
    # lower was held: the reading crept up by 0.1 l per check. A rise below half a litre now
    # counts only as far as the last three readings all show it.
    raws = [value for value in (known.get("raws") or []) if type(value) in (int, float)][-2:] + [total]
    if previous is not None and full and 0 < total - previous < SMALL_RISE:
        total = max(previous, min(raws)) if len(raws) >= 3 else previous
    now = time.time()
    compared = dict(known)
    if previous is not None and not full:
        # Compare at the precision of this reading (fewer dials found than last time).
        compared["total"] = int(previous * 10 ** count + 1e-6) / 10 ** count
    # 0.7.29: a coarsest dial worked out that has moved to its next number waits for the next
    # reading - one misread finer pointer would look the same.
    accepted, settled = pointer_dials.settle(
        total, compared, now, step=0.0 if completed and result.get("crossed") else pointer_dials.SMALL_STEP,
        back=SMALL_RISE if completed else 0.0)
    if previous is not None and not full and accepted and abs(settled["total"] - compared["total"]) < 1e-9:
        settled["total"] = previous
    if full and not completed:
        key = f"{int(result['layout']['reversed'])}:{result['layout']['turn']}"
        settled["layout_votes"] = {**votes, key: min(9, votes.get(key, 0) + 1)} if accepted else votes
        settled.update(dials=count, centres=[list(centre) for centre in result["centres"]])
        radius = next((shape.get("radius") for shape in shapes if shape.get("radius")), None)
        if radius and not any(shape.get("stored") for shape in shapes):
            settled["places"] = {"centres": [list(centre) for centre in result["centres"]],
                                 "radius": round(radius, 1), "size": [image.width, image.height]}
    settled["search"] = POINTER_SEARCH
    settled["time"] = image_time
    if full:
        settled["raws"] = [round(value, count) for value in raws]
    history["pointer_reading"] = settled
    if not accepted:
        return (f"Zeiger: {total:.{count}f} m³ weicht deutlich vom letzten Stand ab und wartet auf die "
                "Bestätigung durch die nächste Prüfung.")
    settled["accepted_time"] = image_time
    shown = settled["total"]
    # 0.7.20: with the water standing still the finest pointer is read a little lower now and
    # then; the published reading sank by fractions of a litre and Home Assistant reported a
    # falling meter. Such small steps back are neither stored (above) nor shown. A larger step
    # back is a corrected misread and is shown.
    published = known.get("published")
    if type(published) in (int, float) and 0 < published - shown <= POINTER_HOLD:
        shown = published
    settled["published"] = shown
    # Shown with the places of the stored total when this reading added nothing to it.
    places = count if abs(shown - total) < 1e-9 or full else max(count, known.get("dials") or 0)
    publish(f"http://supervisor/core/api/states/{PRECISE_ENTITY}", {
        "state": f"{shown:.{places}f}",
        "attributes": {"friendly_name": "Meter OCR Zählerstand genau (mit Zeigern)" + LABEL_SUFFIX,
                       "unit_of_measurement": "m³", "device_class": "water", "state_class": "total_increasing",
                       **attributes}}, token)
    return f"Mit Zeigern: {shown:.{places}f} m³."


def pulse_check(history, latest, token, image_time, *, fetch=None, settings_path=None, kind="gas"):
    """Check a confirmed reading against the optional pulse counter and set its anchor (0.5.62).

    Returns a short remark for the check detail ("" when no counter is set or nothing could be
    compared). The photo stays the source of the reading; the pulses only confirm it.
    """
    settings = pulses.load_settings(settings_path or pulses.PULSE_SETTINGS)
    if not settings["entity"]:
        history.pop("pulse_counter", None)
        return ""
    decimals = latest.get("decimals")
    prefix = meter_prefix(latest.get("reading"), decimals, latest.get("integer_digits", 5)) \
        if type(decimals) is int and 0 <= decimals <= 3 else None
    counted = pulses.read_count(settings["entity"], token, fetch or get_bytes)
    if prefix is None or counted is None:
        return ""
    reading = prefix * 10 ** (3 - decimals) / 1000
    count, unit = counted
    state, verdict = pulses.on_reading(history.get("pulse_counter"), settings["entity"], reading, count, unit,
                                       image_time, settings["value"], step=10.0 ** -decimals)
    # The live sensor never steps back; a statistic would read that as a meter reset.
    state["published"] = max(reading, state.get("published") or 0.0)
    history["pulse_counter"] = state
    debug_log.record(kind="pulses", reading=round(reading, 3), count=count, unit=unit,
                     value=pulses.pulse_value(state, settings["value"], unit), verdict=verdict)
    return pulses.verdict_text(verdict, METER_KINDS.get(kind, METER_KINDS["gas"])[0])


def publish_pulse_reading(history, token, *, fetch=None, settings_path=None, kind="gas"):
    """Carry the reading forward between photos from the pulse counter (0.5.62)."""
    settings = pulses.load_settings(settings_path or pulses.PULSE_SETTINGS)
    state = history.get("pulse_counter")
    if not settings["entity"] or not state or state.get("entity") != settings["entity"]:
        return False
    counted = pulses.read_count(settings["entity"], token, fetch or get_bytes)
    if counted is None:
        return False
    count, unit = counted
    live = pulses.live_reading(state, count, unit, settings["value"])
    if live is None:
        return False
    state["published"] = live
    payload = {
        "state": f"{live:.3f}",
        "attributes": {"friendly_name": "Meter OCR Zählerstand live (Impulse)" + LABEL_SUFFIX,
                       "unit_of_measurement": METER_KINDS.get(kind, METER_KINDS["gas"])[0],
                       "device_class": METER_KINDS.get(kind, METER_KINDS["gas"])[1], "state_class": "total_increasing",
                       "pulses_since_reading": round(count - state["anchor_count"], 3),
                       "pulse_value": pulses.pulse_value(state, settings["value"], unit),
                       "last_photo_reading": state["anchor_value"]},
    }
    publish_state(f"http://supervisor/core/api/states/{PULSE_ENTITY}", payload, token)
    return True


def kept_on_reset(path, keep_statistics):
    """Files a factory reset with "keep statistics" leaves in place (0.5.58).

    Keeping the statistics means the same meter stays: besides the history, the digit library
    learned from that meter's pictures stays as well. Before, it was deleted, and a new setup
    could no longer read dim rollers that the checks had read reliably with the library.
    """
    return keep_statistics and Path(path).name in (HISTORY.name, "digit-library.json")


def factory_reset_history(history, keep_statistics=False):
    """Discard setup and checks while optionally retaining the verified consumption ledger."""
    if not keep_statistics:
        return {}
    # 0.5.29: the learned flow belongs to the meter, not to the setup: it stays as well.
    retained = {key: deepcopy(history[key]) for key in ("consumption", "consumption_statistics",
                                                       "consumption_periods", "flow_peaks", "flow_peak_samples",
                                                       "precise_consumption")
                if key in history}
    retained["statistics_preserved_after_reset"] = True
    return retained


def setup_save_fits(attempt, history, source_key, rules):
    """False when the frame the setup is about to save contradicts the counted reading (0.7.36).

    The counted reading is the consumption of this image source, or the one kept with the
    statistics over a factory reset (same meter). A reading typed in for this setup wins over it.
    """
    consumption = history.get("consumption")
    reading = attempt.save_reading()
    if (reading is None or not isinstance(consumption, dict)
            or not (consumption.get("source") == source_key
                    or history.get("statistics_preserved_after_reset") is True)):
        return True
    counted_at = next((consumption[key] for key in ("anchor_time", "timestamp")
                       if type(consumption.get(key)) in (int, float)), None)
    typed = attempt.known_reading
    if (isinstance(typed, dict) and type(typed.get("time")) in (int, float)
            and (counted_at is None or typed["time"] > counted_at)):
        return True
    litres, stamp, step = reading
    return setup_reading_fits(litres, stamp, step, consumption, rules.get("max_flow_lph"))


def publish_energy(history, token, rules):
    """Consumption in kWh, only once both billing factors are set."""
    consumption = history.get("consumption")
    if isinstance(consumption, dict) and isinstance(rules, dict):
        kwh = energy_kwh(consumption.get("total_litres"),
                         valid_energy_factor(rules.get("gas_state_factor"), STATE_FACTOR_RANGE),
                         valid_energy_factor(rules.get("calorific_value"), CALORIFIC_RANGE),
                         valid_energy_factor(rules.get("kwh_conversion_factor"), CONVERSION_RANGE))
        if kwh is not None:
            publish_state(f"http://supervisor/core/api/states/{ENERGY_ENTITY}", {
                "state": f"{kwh:.2f}",
                "attributes": {
                    "friendly_name": "Meter OCR Gasverbrauch gesamt (kWh)" + LABEL_SUFFIX,
                    "unit_of_measurement": "kWh", "device_class": "energy", "state_class": "total_increasing",
                    "zustandszahl": rules.get("gas_state_factor"), "brennwert_kwh_m3": rules.get("calorific_value"),
                    "umrechnungsfaktor": rules.get("kwh_conversion_factor"),
                },
            }, token)


def consumption_words(kind):
    """Name, device class and icon of the consumption sensors for the kind of meter (0.7.0)."""
    return {"water": ("Wasserverbrauch", "water", "mdi:water"),
            "electricity": ("Stromverbrauch", "energy", "mdi:flash")}.get(kind, ("Gasverbrauch", "gas", "mdi:fire"))


PERIOD_ENTITIES = {
    # period: (entity suffix, German label, English label)
    "day": ("heute", "heute", "today"),
    "month": ("diesen_monat", "diesen Monat", "this month"),
    "year": ("dieses_jahr", "dieses Jahr", "this year"),
}


def period_sensor_payloads(values, rules, zone):
    """State payloads of the day, month and year sensors (m³, kWh once factors are set, EUR once prices are set)."""
    payloads = {}
    for period, (suffix, label, _english) in PERIOD_ENTITIES.items():
        value = values.get(period)
        if not value:
            continue
        begin = value.get("begin")
        since = value.get("since")
        common = {"last_reset": datetime.fromtimestamp(begin, zone).isoformat() if begin is not None else None}
        if since is not None:
            # The app did not run for the whole period yet: counted only since then.
            common["gezaehlt_seit"] = datetime.fromtimestamp(since, zone).isoformat()
        word, device_class, icon = consumption_words(rules.get("meter_kind"))
        payloads[f"sensor.{NAMESPACE}_verbrauch_{suffix}"] = {
            "state": format_cubic_metres(value["litres"]) if value["litres"] else "0",
            "attributes": {"friendly_name": f"Meter OCR {word} {label}" + LABEL_SUFFIX,
                           "unit_of_measurement": METER_KINDS.get(rules.get("meter_kind"), METER_KINDS["gas"])[0],
                           "device_class": device_class, "state_class": "total",
                           "icon": icon, **common},
        }
        if value.get("kwh") is not None:
            payloads[f"sensor.{NAMESPACE}_verbrauch_{suffix}_kwh"] = {
                "state": f"{value['kwh']:.2f}",
                "attributes": {"friendly_name": f"Meter OCR Gasverbrauch {label} (kWh)" + LABEL_SUFFIX,
                               "unit_of_measurement": "kWh", "device_class": "energy", "state_class": "total",
                               **common},
            }
        if value.get("cost") is not None and rules.get("meter_kind") == "water":
            payloads[f"sensor.{NAMESPACE}_wasserkosten_{suffix}"] = {
                "state": f"{value['cost']:.2f}",
                "attributes": {"friendly_name": f"Meter OCR Wasserkosten {label}" + LABEL_SUFFIX,
                               "unit_of_measurement": "EUR", "device_class": "monetary", "state_class": "total",
                               "frischwasser_eur_m3": rules.get("water_fresh_price"),
                               "abwasser_eur_m3": rules.get("water_waste_price"),
                               "grundgebuehr_frischwasser_eur_jahr": rules.get("water_fresh_base"),
                               "grundgebuehr_abwasser_eur_jahr": rules.get("water_waste_base"), **common},
            }
        elif value.get("cost") is not None:
            payloads[f"sensor.{NAMESPACE}_gaskosten_{suffix}"] = {
                "state": f"{value['cost']:.2f}",
                "attributes": {"friendly_name": f"Meter OCR Gaskosten {label}" + LABEL_SUFFIX,
                               "unit_of_measurement": "EUR", "device_class": "monetary", "state_class": "total",
                               "arbeitspreis_ct_kwh": rules.get("gas_work_price"),
                               "grundpreis_eur_jahr": rules.get("gas_base_price"), **common},
            }
    return payloads


def gas_period_values(history, rules, now, zone):
    """Update the period bookkeeping in ``history``; returns the values and whether it must be saved."""
    consumption = history.get("consumption")
    if not isinstance(consumption, dict) or type(consumption.get("total_litres")) is not int:
        return {}, False
    update_precise_consumption(history, rules.get("meter_kind") if isinstance(rules, dict) else None)
    total = counted_litres(history)
    statistics = history.get("consumption_statistics")
    samples = statistics.get("samples", []) if isinstance(statistics, dict) else []
    state, changed = update_periods(history.get("consumption_periods"), total, now, zone, samples)
    if changed:
        history["consumption_periods"] = state
    values = period_costs(state, total, now, zone, rules)
    return values, changed


def publish_periods(history, token, rules, now, zone):
    """Publish consumption and costs of today, this month and this year. Returns True if ``history`` changed."""
    values, changed = gas_period_values(history, rules, now, zone)
    for entity, payload in period_sensor_payloads(values, rules if isinstance(rules, dict) else {}, zone).items():
        publish_state(f"http://supervisor/core/api/states/{entity}", payload, token)
    return changed


def publish_consumption(history, token, kind="gas"):
    consumption = history.get("consumption")
    if consumption is not None:
        word, device_class, _icon = consumption_words(kind)
        update_precise_consumption(history, kind)
        payload = {
            "state": format_cubic_metres(counted_litres(history)),
            "attributes": {
                "friendly_name": f"Meter OCR {word} gesamt" + LABEL_SUFFIX,
                "unit_of_measurement": METER_KINDS.get(kind, METER_KINDS["gas"])[0],
                "device_class": device_class,
                "state_class": "total_increasing",
            },
        }
        publish_state(f"http://supervisor/core/api/states/{CONSUMPTION_ENTITY}", payload, token)
        litres = counted_litres(history)
        if kind == "water" and type(litres) is int:
            publish_state(f"http://supervisor/core/api/states/{LITRE_ENTITY}", {
                "state": str(litres),
                "attributes": {
                    "friendly_name": f"Meter OCR {word} gesamt in Litern" + LABEL_SUFFIX,
                    "unit_of_measurement": "L",
                    "device_class": "water",
                    "state_class": "total_increasing",
                    "icon": "mdi:water",
                },
            }, token)


def publish_leak(history, token, kind, reminder=None):
    """0.7.25: Leckwarnung aus dem gebuchten Wasserverbrauch. Gibt True zurück, wenn ``history`` geändert wurde.

    Ausgewertet wird nur, wenn eine neue Ablesung gebucht wurde (Zeitpunkt der Ablesung, nicht
    der Runde), damit ausgefallene Prüfungen nicht wie ein Stillstand aussehen.
    """
    if kind != "water":
        return False
    counter = history.get("consumption")
    litres = counted_litres(history)
    if not isinstance(counter, dict) or type(litres) is not int:
        return False
    stamp = counter.get("timestamp")
    state = history.get("leak_watch")
    changed = False
    samples = state.get("samples") if isinstance(state, dict) else None
    if isinstance(stamp, (int, float)) and (
            not isinstance(state, dict) or state.get("stamp") != stamp
            or (samples and samples[-1][1] != litres)):
        state, _event = leak_watch.update(state, litres, stamp)
        state["stamp"] = stamp
        history["leak_watch"] = state
        changed = True
    if not isinstance(state, dict):
        return changed
    publish_state(f"http://supervisor/core/api/states/{LEAK_ENTITY}",
                  leak_watch.payload(state, LABEL_SUFFIX), token)
    if reminder is not None and state.get("notified") != state.get("alert"):
        if notify_leak(reminder, state):
            state["notified"] = state.get("alert")
            changed = True
    return changed


def notify_leak(reminder, state):
    """Hinweis in Home Assistant (und auf Wunsch aufs Handy) zur Leckwarnung; True, wenn gesendet."""
    alert = state.get("alert")
    try:
        if alert is None:
            reminder.call_service("persistent_notification.dismiss", {"notification_id": LEAK_NOTICE})
            return True
        title = f"{APP_NAME}: {leak_watch.TITLES[alert]}"
        text = leak_watch.message(state)
        reminder.call_service("persistent_notification.create",
                              {"notification_id": LEAK_NOTICE, "title": title, "message": text})
    except (OSError, KeyError) as error:
        print(f"Leckwarnung konnte nicht gesendet werden: {type(error).__name__}")
        return False
    if reminder.enabled:
        if reminder.push:
            try:
                reminder.call_service(reminder.push, {"title": title, "message": text,
                                                      "data": {"tag": LEAK_NOTICE, "ttl": 0, "priority": "high"}})
            except OSError as error:
                print(f"Leckwarnung aufs Handy fehlgeschlagen: {type(error).__name__}")
        if reminder.target:
            try:
                reminder.call_service("notify.send_message", {"title": title, "message": text,
                                                              "entity_id": reminder.target})
            except OSError as error:
                print(f"Leckwarnung an das Ziel fehlgeschlagen: {type(error).__name__}")
    return True


# 0.5.47: every state write creates an event and a recorder row in Home Assistant. An unchanged
# state is sent again only after this time (it also restores the sensors after a restart of
# Home Assistant that happened between two rounds).
STATE_REFRESH_SECONDS = 30 * 60
# After a failed write the waiting-time refresh pauses for growing steps, so a starting or
# overloaded Home Assistant is not hit again every round.
CORE_BACKOFF_STEPS = (30, 60, 120, 300)
_published_states = {}
_core_backoff = {"failures": 0, "until": 0.0}
_published_lock = Lock()
# 0.7.16: Home Assistant forgets states written over its REST API when it restarts. Until the
# next reading of the meter (after failed picture fetches during the restart that can take an
# hour) the dashboards showed "no reading". The last written body of every state is kept here,
# also after a failed write, and written again once Home Assistant has lost it.
_last_bodies = {}
STATE_WATCH_SECONDS = 60
# Only states written within this time come back; a state the app no longer writes stays gone.
STATE_RESTORE_MAX_AGE = 6 * 60 * 60


def core_backoff_active(now=None):
    """True while Home Assistant recently refused or missed a state write."""
    with _published_lock:
        return (time.monotonic() if now is None else now) < _core_backoff["until"]


def publish_state(url, payload, token):
    """Write one state to Home Assistant; returns False if it was unchanged and therefore skipped."""
    # 0.7.38: with the switch on, the MQTT service owns the sensor (unique ID); it must then not
    # be written directly as well.
    if mqtt_sensors.BRIDGE.deliver(url, payload, token):
        with _published_lock:
            _published_states.pop(url, None)
            _last_bodies.pop(url, None)
        return True
    body = json.dumps(payload).encode("utf-8")
    now = time.monotonic()
    with _published_lock:
        last = _published_states.get(url)
        if last is not None and last[0] == body and now - last[1] < STATE_REFRESH_SECONDS:
            system_monitor.count_state_write("skipped")
            return False
    request = Request(
        url, data=body, method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with open_core(request, timeout=10) as response:
            if response.status not in (200, 201):
                raise OSError(f"Home Assistant meldet HTTP {response.status}")
    except OSError:
        with _published_lock:
            # Home Assistant may have restarted and lost the states: send everything again later.
            _published_states.clear()
            _core_backoff["failures"] += 1
            step = CORE_BACKOFF_STEPS[min(_core_backoff["failures"], len(CORE_BACKOFF_STEPS)) - 1]
            _core_backoff["until"] = time.monotonic() + step
        system_monitor.count_state_write("failed")
        raise
    with _published_lock:
        _published_states[url] = (body, now)
        _last_bodies[url] = (body, now)
        _core_backoff.update(failures=0, until=0.0)
    system_monitor.count_state_write("sent")
    return True


def restore_lost_states(token, now=None):
    """0.7.16: write the recent states again when Home Assistant has lost them (restart).

    One recent state is checked; when Home Assistant answers 404 for it, all recent states are
    written again. Returns how many were written.
    """
    now = time.monotonic() if now is None else now
    if core_backoff_active(now):
        return 0
    with _published_lock:
        recent = [(url, body) for url, (body, stamp) in _last_bodies.items()
                  if now - stamp < STATE_RESTORE_MAX_AGE and not mqtt_sensors.BRIDGE.owns(url)]
    if not recent:
        return 0
    try:
        get_bytes(recent[0][0], token, timeout=5)
        return 0
    except HTTPError as error:
        if error.code != 404:
            return 0
    except (OSError, ValueError):
        return 0
    restored = 0
    for url, body in recent:
        request = Request(
            url, data=body, method="POST",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        try:
            with open_core(request, timeout=10) as response:
                if response.status not in (200, 201):
                    break
        except OSError:
            break
        restored += 1
        with _published_lock:
            _published_states[url] = (body, time.monotonic())
        system_monitor.count_state_write("sent")
    if restored:
        print(f"Home Assistant hatte die Sensoren verloren (Neustart) – {restored} wieder gesetzt")
    return restored


def keep_states(token, stop=None):
    """Background check every minute, see restore_lost_states."""
    while not (stop and stop.wait(STATE_WATCH_SECONDS)):
        if stop is None:
            time.sleep(STATE_WATCH_SECONDS)
        try:
            restore_lost_states(token)
        except Exception as error:  # noqa: BLE001 - the check must never end the app
            print(f"Sensoren konnten nicht wiederhergestellt werden: {type(error).__name__}")


def check_reminder(reminder, history, now, review_after=REVIEW_AFTER):
    before = json.dumps(history)
    try:
        reminder.sync(history, rolling_summary(history, now, review_after), now.timestamp())
    except (OSError, ValueError, WebSocketException) as error:
        print(f"Meter-OCR-Erinnerung konnte nicht aktualisiert werden: {type(error).__name__}")
    after = json.dumps(history)
    if after != before:
        try:
            atomic_write(HISTORY, after.encode("utf-8"), 0o600)
        except OSError as error:
            print(f"Meter-OCR-Erinnerung konnte nicht gespeichert werden: {type(error).__name__}")


SETUP_WAIT_NOTICE = "Automatik wartet auf die Einrichtung. Du kannst sie automatisch oder manuell abschließen."
SETUP_RETRY_NOTICE = ("Die Einrichtung hat noch keinen sicheren Rahmen gefunden. "
                      "Die App startet sie in wenigen Minuten automatisch neu.")
SETUP_RETRY_LONG_NOTICE = ("Die Einrichtung hat noch keinen sicheren Rahmen gefunden. "
                           "Die App versucht es stündlich von selbst erneut. Häufige Ursachen: "
                           "unscharfes Bild (Objektiv scharfstellen) oder eine Spiegelung des Blitzes auf den Ziffern.")
# A user-started setup that ended without result is restarted, so the app does not wait forever.
SETUP_RETRY_STATES = ("timeout", "image_timeout", "failed")


def automatic_inputs_ready(rules, source, history, *, legacy_crop=False):
    if not source["selected"]:
        return False
    if rules.get("meter_display") == "digital":
        return True  # 0.6.0: the digit row of a digital display is found with every check itself
    scope = setup_source_id(source)
    key = source_check_key(source)
    if (setup_deadlines(rules, source)[0] or history.get("consumption", {}).get("source") == key
            or (history.get("check_source") == key and history.get("last_match_at"))
            or history.get("manual_setup_source") == scope):
        return True
    saved_scope = rules.get("setup_input_source")
    if saved_scope is not None:
        return saved_scope == scope and bool(
            rules["crop_mode"] == "manual" or rules.get("fallback_value") and rules.get("fallback_time")
        )
    return history.get("check_source", key) == key and bool(
        rules["crop_mode"] == "manual" or rules.get("fallback_value") and rules.get("fallback_time") or legacy_crop
    )


# 0.7.0: called when the app ends, e.g. to stop the processes of further meters.
_shutdown_hooks = []


def install_shutdown_handler():
    """End cleanly when the Supervisor stops the app (0.5.47).

    The app runs as process 1 of its container, and process 1 ignores SIGTERM without a handler:
    the Supervisor then waited for its timeout and killed it hard. Now the main loop ends with
    SystemExit, so a file write in progress finishes or leaves the old file (atomic_write), and
    queued digit reads are dropped. The app also runs with a lower priority than Home Assistant.
    """
    def stop(signum, frame):
        print("App wird beendet.")
        with _digit_pool_lock:
            pool = _digit_pool
        if pool is not None:
            pool.shutdown(wait=False, cancel_futures=True)
        for stop_children in _shutdown_hooks:
            stop_children()
        raise SystemExit(0)

    try:
        signal.signal(signal.SIGTERM, stop)
    except ValueError:
        pass  # not the main thread (tests)
    try:
        os.nice(5)
    except OSError:
        pass


def main():
    install_shutdown_handler()
    Path(DATA_ROOT).mkdir(parents=True, exist_ok=True)
    raw_options = json.loads(OPTIONS.read_text(encoding="utf-8"))
    if SLOT != 1:
        # A further meter shares only the time zone; the old camera fields of the app
        # configuration belong to the first meter.
        raw_options = {key: value for key, value in raw_options.items() if key == "zeitzone"}
    # The Supervisor remains the source of truth for values edited in its UI.
    # It regenerates options.json. Record a versioned, normalized copy separately.
    snapshot = json.loads(EFFECTIVE_OPTIONS.read_text(encoding="utf-8")) if EFFECTIVE_OPTIONS.exists() else {}
    options = load_options(raw_options, snapshot)
    configured = bool(options.get("kamera_entitaet")) or options["esp_url"] != DEFAULTS["esp_url"]
    setup_pending = snapshot.get(
        "setup_pending", not configured and not EFFECTIVE_OPTIONS.exists() and not HISTORY.exists())
    atomic_write(EFFECTIVE_OPTIONS, json.dumps({
        "schema_version": SCHEMA_VERSION, "options": options, "setup_pending": setup_pending,
    }, indent=2).encode("utf-8"), 0o600)
    zone = ZoneInfo(options["zeitzone"])
    crop = tuple(int(part.strip()) for part in options["ausschnitt"].split(","))
    if len(crop) != 4:
        raise ValueError("ausschnitt erwartet links, oben, rechts, unten")
    token = os.environ["SUPERVISOR_TOKEN"]
    # 0.7.16: sensors lost in a restart of Home Assistant come back within a minute.
    Thread(target=keep_states, args=(token,), daemon=True, name="state-keeper").start()
    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else {}
    source_selected = configured or bool(history.get("last_epoch"))
    camera = (options.get("kamera_entitaet") or "").strip()
    reference = (options.get("referenz_entitaet") or "").strip()
    if camera and not CAMERA.fullmatch(camera):
        raise ValueError("kamera_entitaet muss eine Home-Assistant-Kamera sein")
    if reference and not REFERENCE.fullmatch(reference):
        raise ValueError("referenz_entitaet muss ein Home-Assistant-Sensor sein")
    configured_source = dict(mode="camera" if camera else "slfork", url=options["esp_url"],
                  camera=camera, reference=reference)
    default_source = dict(configured_source)
    initial_setup_pending = setup_pending
    initial_source_key = source_check_key(configured_source)
    try:
        configured_source = source_rules(json.loads(SOURCE_SETTINGS.read_text(encoding="utf-8")))
        source_selected = True
        setup_pending = False
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Bildquelle konnte nicht geladen werden: {type(error).__name__}")

    def get_source():
        return {**configured_source, "selected": source_selected}, setup_pending

    def save_source(values):
        nonlocal configured_source, setup_pending, source_selected
        validated = source_rules(values)
        if source_check_key(validated) != source_check_key(configured_source) and not auto_rules.get("setup_input_source"):
            save_auto_rules({**auto_rules, "setup_input_source": setup_source_id(get_source()[0])}, request_check=False)
        atomic_write(SOURCE_SETTINGS, json.dumps(validated).encode("utf-8"), 0o600)
        configured_source, setup_pending = validated, False
        source_selected = True

    # Two decimals by default (config.yaml); 3 means precision mode is on.
    default_decimals = options["vergleich_nachkommastellen"]
    default_attempts = options["ocr_versuche"]
    wake_worker = Event()
    automatic_request = handled_automatic_request = None

    def request_automatic_check(*, on_demand=False):
        nonlocal automatic_request
        automatic_request = (on_demand,)
        wake_worker.set()

    auto_rules = default_rules(options)
    default_auto_rules = dict(auto_rules)
    try:
        auto_rules = stored_rules(json.loads(AUTO_RULES.read_text(encoding="utf-8")), options)
        if auto_rules is None:
            auto_rules = dict(default_auto_rules)
            print("Ungültige gespeicherte Automatikregeln; verwende die App-Konfiguration.")
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError) as error:
        print(f"Automatikregeln konnten nicht geladen werden: {type(error).__name__}")

    def get_auto_rules():
        return dict(auto_rules)

    def save_auto_rules(values, *, request_check=True):
        nonlocal auto_rules, calibration_configuration
        updated_rules = changed_rules(auto_rules, values)
        atomic_write(AUTO_RULES, json.dumps(updated_rules, indent=2).encode("utf-8"), 0o600)
        view_preferences = VIEW_PREFERENCES
        if only_view_changed(auto_rules, updated_rules):
            # Hiding a hint must not look like a changed configuration to a running setup.
            calibration_configuration = carry_view_preferences(calibration_configuration, updated_rules)
        needs_check = any(updated_rules[key] != auto_rules.get(key) for key in updated_rules
                          if key not in view_preferences)
        view_changed = any(updated_rules[key] != auto_rules.get(key) for key in view_preferences)
        auto_rules = updated_rules
        if request_check and (needs_check or not view_changed):
            request_automatic_check()

    requested = Queue(maxsize=1)
    try:
        pause_state = json.loads(AUTO_PAUSED.read_text(encoding="utf-8"))
        auto_paused = {"value": isinstance(pause_state, dict) and pause_state.get("paused") is True}
    except (OSError, ValueError, AttributeError):
        auto_paused = {"value": False}

    def get_auto_paused():
        return auto_paused["value"]

    def save_auto_paused(value):
        if type(value) is not bool:
            raise ValueError("Pausenzustand muss wahr oder falsch sein")
        atomic_write(AUTO_PAUSED, json.dumps({"paused": value}).encode("utf-8"), 0o600)
        auto_paused["value"] = value
        if value:
            wake_worker.set()
        else:
            request_automatic_check()
    def save_language_modes(modes):
        atomic_write(LANGUAGE_MODES, json.dumps(modes).encode("utf-8"), 0o600)

    legacy_push = (options.get("push_dienst") or "").strip()
    if legacy_push and not PUSH_SERVICE.fullmatch(legacy_push):
        print("Handy-Push ist deaktiviert. Bitte den Dienst im Bereich Benachrichtigungen prüfen.")
        legacy_push = ""
    delivery = dict(enabled=bool(legacy_push), review_minutes=DEFAULT_REVIEW_MINUTES, delivery_hours=DEFAULT_DELIVERY_HOURS,
                    push=legacy_push, target="")
    default_delivery = dict(delivery)
    try:
        delivery = notification_rules(json.loads(NOTIFICATIONS.read_text(encoding="utf-8")))
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Benachrichtigungseinstellungen konnten nicht geladen werden: {type(error).__name__}")

    def get_delivery():
        return dict(delivery)

    def save_delivery(values):
        nonlocal delivery
        validated = notification_rules(values)
        atomic_write(NOTIFICATIONS, json.dumps(validated).encode("utf-8"), 0o600)
        delivery = validated

    reset_requested = Event()
    reset_lock = Lock()
    reset_result = {"value": "idle"}
    reset_mode = {"keep_statistics": False}

    def request_factory_reset(*, keep_statistics=False):
        if type(keep_statistics) is not bool:
            raise ValueError("Ungültige Werkreset-Variante")
        with reset_lock:
            if reset_result["value"] != "pending":
                reset_mode["keep_statistics"] = keep_statistics
                reset_result["value"] = "pending"
                reset_requested.set()
                wake_worker.set()
        return "pending"

    def skip_setup():
        nonlocal setup_pending
        setup_pending = False
        snapshot["setup_pending"] = False
        atomic_write(EFFECTIVE_OPTIONS, json.dumps(snapshot, indent=2).encode("utf-8"), 0o600)
        wake_worker.set()

    activity = {"state": "paused" if auto_paused["value"] else "waiting",
                "detail": ("Automatik pausiert. Manuelle Tests bleiben verfügbar." if auto_paused["value"] else
                           "Einrichtung erforderlich: Lege zuerst die Bildquelle fest." if setup_pending else
                           "App läuft. Wartet auf die nächste automatische Prüfung.")}

    # Live state of the background work for the overview box "Hintergrundarbeit anzeigen" (0.5.7).
    background_state = {"idle": None, "shadow": None, "recovery": None}
    # Register strip of the previous automatic check, for the standstill comparison (shadow mode).
    stationary_state = {"last": None}
    # 0.7.30, shadow mode: fills of single unclear digits waiting for the next confirmed reading.
    digit_fill_state = {}

    def idle_started(job):
        background_state["idle"] = {"state": "running", "reason": job["reason"], "image": job.get("image"),
                                    "stable": job.get("stable"), "at": time.time()}

    def idle_finished(job, record):
        background_state["idle"] = {"state": "done", "reason": job["reason"], "image": job.get("image"),
                                    "stable": job.get("stable"), "at": time.time(), **record}
        if isinstance(record.get("experiment"), dict):
            background_state["shadow"] = {"experiment": record["experiment"], "image": job.get("image"),
                                          "stable": job.get("stable"), "at": time.time()}

    def get_background_work(language="de"):
        pending = next((job for job in idle_state["jobs"] if job), None)
        return background_live.entries(background_state, calibration_status(),
                                       {"reason": pending["reason"], "image": pending.get("image")} if pending else None,
                                       activity.get("state") == "working", language)

    def set_activity(state, detail, *, completed=None, total=None, reading=None, candidates=None, readings=None):
        # readings: every attempt of the running check, for the per-digit table under "Prüfdetails".
        activity.update(state=state, detail=detail, updated_at=time.time(), completed=completed, total=total,
                        reading=reading, candidates=candidates, phase=activity_phase(state, detail),
                        readings=[str(value) for value in readings][-12:] if readings else None)

    def ready_for_automatic(rules, source):
        if setup_pending and history.get("statistics_preserved_after_reset"):
            return False
        explicit_crop = options["ausschnitt"] != DEFAULTS["ausschnitt"]
        return automatic_inputs_ready(rules, source, history, legacy_crop=explicit_crop and not setup_pending)

    # 0.6.5: aligning the camera – a live picture with the light kept on; no checks meanwhile.
    alignment = {"until": 0.0, "lights": {}, "light_at": 0.0}

    def end_alignment():
        if alignment["until"]:
            alignment["until"] = 0.0
            alignment_lights(alignment["lights"], get_source()[0], token, False)
            alignment["lights"] = {}
            debug_log.record(kind="alignment", state="ended")

    def control_alignment(action, key=None, value=None):
        """start / picture / stop / controls / set. "picture" returns (jpeg, values) and keeps the
        mode alive; "controls" lists the camera's picture settings, "set" changes one (0.7.35)."""
        source = get_source()[0] or {}
        camera = source.get("camera") or ""
        if action == "stop":
            end_alignment()
            return {"active": False}
        if not camera or not CAMERA.fullmatch(camera) or source.get("mode") in ("slfork", "slfork_camera"):
            raise ValueError("Alignment needs a Home Assistant camera")
        now = time.monotonic()
        if action == "light-test":
            # 0.7.36: one picture without and one with the light; checks wait meanwhile.
            if alignment["until"] or (calibration is not None and calibration.state in ("waiting", "testing")
                                      and not calibration.background):
                raise RuntimeError("Busy")
            alignment.update(until=now + LIGHT_TEST_SECONDS, lights={"switch": "", "light": ""})
            try:
                result = light_test(source, camera, token)
            finally:
                alignment.update(until=0.0, lights={})
            debug_log.record(kind="light_test", **result)
            return {"active": False, **result}
        if action == "start":
            if calibration is not None and calibration.state in ("waiting", "testing") and not calibration.background:
                raise RuntimeError("Setup is running")
            alignment["lights"] = {}
            lit = alignment_lights(alignment["lights"], source, token, True)
            alignment.update(until=now + ALIGNMENT_IDLE_SECONDS, light_at=now)
            debug_log.record(kind="alignment", state="started", permanent=bool(alignment["lights"].get("switch")))
            return {"active": True, "light": lit, "permanent": bool(alignment["lights"].get("switch"))}
        if not alignment["until"]:
            raise RuntimeError("Alignment is not active")
        alignment["until"] = now + ALIGNMENT_IDLE_SECONDS
        if action in ("controls", "set"):
            if action == "set":
                set_alignment_control(camera, token, key, value)
                debug_log.record(kind="alignment", state="setting", key=key)
                time.sleep(.4)  # the camera reports its new state a moment later
            return {"active": True, "controls": public_alignment_controls(alignment_controls(camera, token))}
        if not alignment["lights"].get("switch") and now - alignment["light_at"] >= ALIGNMENT_LIGHT_REPEAT:
            alignment_lights(alignment["lights"], source, token, True)
            alignment["light_at"] = now
        picture = get_bytes(f"http://supervisor/core/api/camera_proxy/{camera}", token, timeout=6)
        rules_now = get_auto_rules()
        picture = oriented_picture(picture, rules_now.get("image_mirrored") is True, rules_now.get("image_rotation") or 0)
        with Image.open(io.BytesIO(picture)) as frame:
            if frame.width * frame.height > MAX_IMAGE_PIXELS:
                raise ValueError("Kamerabild hat zu viele Pixel")
            content = calibration_jpeg(frame, (960, 720))
        return content, camera_diagnosis.picture_values(content)

    def get_automatic_activity():
        if not get_auto_paused() and not ready_for_automatic(get_auto_rules(), get_source()[0]):
            return {"state": "setup_wait",
                    "detail": SETUP_RETRY_NOTICE if setup_retry["job"] is not None else SETUP_WAIT_NOTICE}
        if not get_auto_paused() and automatic_request is not handled_automatic_request:
            detail = ("Automatische Prüfung angefordert." if automatic_request[0] else
                      "Einstellungen gespeichert. Prüfung startet gleich.")
            return {"state": "queued", "detail": detail}
        return dict(activity)

    settings_lock = RLock()
    calibration = None
    calibration_configuration = None
    # Tilt of each candidate layout, measured on the setup images: the coarse search finds the
    # digits in whole degrees, this gives the remaining fine angle to save with the layout.
    calibration_tilts = {}
    read_plan_state = {}
    idle_state = {"jobs": [], "used": 0, "turn": 0}  # work left by the last two checks, newest first
    calibration_next = 0.0
    calibration_worker = None
    setup_retry = {"job": None, "at": 0.0, "count": 0}
    # Checked once after each start of the app: restart an unfinished setup after an update.
    setup_autostart = {"pending": True, "build": app_build()}
    calibration_preview = {}
    calibration_images = {}
    # The newest picture of an automatic check. Background searches (eighth digit, frame
    # relocation, fine adjustment after the setup) only evaluate these pictures and never
    # request extra ones from the camera.
    automatic_capture = {"seq": 0, "result": None}
    calibration_preview_version = 0
    geometry_backup = HISTORY.with_name("geometry-backup.json")
    calibration_candidates_path = HISTORY.with_name("calibration-candidates.json")
    known_good_geometry_path = HISTORY.with_name("known-good-geometry.json")
    digit_library.LIBRARY = digit_library.DigitLibrary(HISTORY.with_name("digit-library.json"))

    def automatic_check_available():
        source, _ = get_source()
        calibrating = (calibration is not None and not calibration.background
                       and calibration.state in ("waiting", "testing"))
        return (not get_auto_paused() and not calibrating and activity["state"] != "working"
                and automatic_request is handled_automatic_request and ready_for_automatic(get_auto_rules(), source))

    def start_automatic_now():
        with settings_lock:
            if not automatic_check_available():
                return False
            request_automatic_check(on_demand=True)
            return True

    setup_store = SetupStore(known_good_geometry_path, calibration_candidates_path,
                             lambda *arguments: atomic_write(*arguments))
    known_good_scope, geometry_layout = setup_store.known_good_scope, setup_store.geometry_layout
    load_known_good_layout, remember_known_good_layout = setup_store.load_known_good_layout, setup_store.remember_known_good_layout
    candidate_scope = setup_store.candidate_scope
    load_calibration_candidates, save_calibration_candidates = setup_store.load_calibration_candidates, setup_store.save_calibration_candidates

    def read_geometry_backup():
        try:
            backup = json.loads(geometry_backup.read_text(encoding="utf-8"))
            return backup["rules"] if without_light(backup["source"]) == without_light(get_source()[0]) else None
        except (OSError, ValueError, TypeError, KeyError):
            return None

    def calibration_configuration_now():
        return get_auto_rules(), get_source()

    def calibration_tilt_key(layout):
        return (tuple(layout.box), layout.rotation, layout.width, tuple(map(tuple, layout.digit_boxes)))

    def save_calibration_layout(attempt, layout, *, provisional=False, verified=False, reflected=False):
        save_auto_rules(saved_layout_rules(
            get_auto_rules(), get_source()[0], attempt, layout, calibration_tilts.get(calibration_tilt_key(layout), []),
            provisional=provisional, verified=verified, reflected=reflected))

    glare_confirmed = {"id": None}
    # 0.5.31: "Steht auf dem Kopf?" during the setup; the worker turns the frames with its next picture.
    orientation_flip = {"requested": False}

    # 0.7.2: quarter turns of the picture the setup has made by itself in this setup.
    setup_auto_turn = {"count": 0}

    def control_calibration(action, limit, region=None, *, verification_id=None, trigger="user", reading=None):
        nonlocal calibration, calibration_configuration, calibration_next
        with settings_lock:
            if action == "repair":
                _, optimization_until = setup_deadlines(get_auto_rules(), get_source()[0])
                if time.time() < optimization_until:
                    return False
            running = calibration is not None and calibration.state in ("waiting", "testing") and not calibration.expired(time.monotonic())
            mirrored_restart = None
            if action in ("mirror", "turn-left", "turn-right"):
                # 0.5.31: a mirror-inverted camera picture cannot be read in any rotation. Mirror
                # every picture from now on and run this setup again from the start: all frames
                # found so far belong to the unmirrored picture. 0.5.34: the same for quarter turns
                # of the picture (a camera hanging sideways or upside down).
                if not running or calibration.background or calibration.intensive or calibration.automatic:
                    raise ValueError("No running setup to turn or mirror")
                rules_now = get_auto_rules()
                if action == "mirror":
                    changed = {"image_mirrored": rules_now.get("image_mirrored") is not True}
                else:
                    step = 90 if action == "turn-right" else 270
                    changed = {"image_rotation": ((rules_now.get("image_rotation") or 0) + step) % 360}
                save_auto_rules({**rules_now, **changed}, request_check=False)
                if trigger != "auto":
                    # The user has turned the picture: the app does not turn it again by itself.
                    setup_auto_turn["count"] = MAX_AUTO_TURNS
                mirrored_restart = calibration.limit, calibration.region
                calibration.state = "cancelled"
                calibration = None
                orientation_flip["requested"] = False
                running = False
                action = "start"
                limit, region = mirrored_restart
            if action in ("pause", "resume"):
                # 0.7.36: halt the running setup and go on later with everything found so far.
                if not running or calibration.background or calibration.automatic:
                    raise ValueError("No running setup to pause")
                if action == "pause":
                    calibration.pause(time.monotonic())
                else:
                    calibration.resume(time.monotonic())
                    calibration_next = time.monotonic()
                debug_log.record(kind="setup_pause", paused=action == "pause")
                wake_worker.set()
                return True
            if action == "cancel":
                if running:
                    calibration.state = "cancelled"
            elif action == "flip":
                if not running or calibration.background or calibration.intensive or calibration.automatic:
                    raise ValueError("No running setup to turn")
                # A second click before the next picture cancels the first.
                orientation_flip["requested"] = not orientation_flip["requested"]
                calibration_next = time.monotonic()
                wake_worker.set()
                return True
            elif action == "confirm-reflection":
                # 0.5.17: the user confirms the reflection and enters the
                # reading; the frame is taken with the next picture and the reading anchors the checks.
                prompt = calibration.glare_prompt() if running else None
                if not prompt or prompt["id"] != verification_id or reading is None:
                    raise ValueError("No matching reflection to confirm")
                value, stamp = reading
                save_auto_rules({**get_auto_rules(), "fallback_value": value, "fallback_time": stamp,
                                 "reflection_estimate_enabled": True}, request_check=False)
                # Saving the reading must not look like a changed configuration to the running setup.
                calibration_configuration = calibration_configuration_now()
                rules_now = get_auto_rules()
                calibration.known_reading = manual_reading_anchor(rules_now, zone)
                calibration.known_flow = rules_now.get("max_flow_lph") or 0
                calibration_next = time.monotonic()
                wake_worker.set()
                # 0.5.19: without a comparison sensor the visible whole digits were checked against
                # nothing. If they contradict the entered reading, the frame is not taken; the setup
                # keeps looking and asks again for a frame that fits.
                if calibration.visible_fits_known_reading(prompt.get("visible", ""), rules_now["integer_digits"],
                                                         time.time()):
                    glare_confirmed["id"] = verification_id
                    debug_log.record(kind="setup_glare_confirmed", positions=prompt["positions"])
                else:
                    calibration.drop_glare()
                    calibration.glare_mismatch = True
                    debug_log.record(kind="setup_glare_mismatch", positions=prompt["positions"],
                                     visible=prompt.get("visible", ""))
            elif action == "skip-verification":
                current_id = calibration.skippable_verification_id() if calibration else None
                if (not current_id or verification_id != current_id
                        or calibration_configuration_now() != calibration_configuration):
                    raise ValueError("No matching fine-check verification to skip")
                save_calibration_layout(calibration, calibration.candidate)
                calibration.state = "saved_without_verification"
                calibration.verification_pending = False
            elif action == "restore":
                backup = read_geometry_backup()
                if running or not backup:
                    raise ValueError("No available geometry backup")
                keys = ("crop_mode", "crop", "width", "rotation", "digit_boxes")
                save_auto_rules({**get_auto_rules(), **{key: backup[key] for key in keys},
                                 "crop_revision": str(time.time_ns()) if backup["crop_mode"] == "manual" else ""})
                calibration = None
                calibration_preview.clear()
                calibration_images.clear()
            else:
                source, pending = get_source()
                if pending or not source["selected"] or get_auto_paused():
                    raise ValueError("Choose a source and resume automatic checks first.")
                if not MIN_IMAGE_LIMIT <= limit <= MAX_IMAGES:
                    raise ValueError("Invalid calibration image limit")
                if get_auto_rules().get("meter_display") == "digital":
                    # 0.6.0: a digital display needs no frame from the roller search. Its digit row
                    # is found anew (the remembered row is dropped) and read with the next check.
                    if action in ("intensive", "relocate_last", "repair"):
                        return False
                    _digital_rows.clear()
                    request_automatic_check(on_demand=True)
                    debug_log.record(kind="setup_digital", trigger=trigger)
                    wake_worker.set()
                    return True
                now = time.monotonic()
                configuration = calibration_configuration_now()
                rules = configuration[0]
                # A repair confirms the frames with two decimals like a plain setup: the third
                # roller (glare, always turning) must not keep a moved camera from being found again.
                # 0.4.3: a setup that compares two decimals is the same plain setup. Before, only
                # three compared decimals got it; with two (the default after a factory reset) the
                # setup ran the strict path without the 0.4.2 corrections and never confirmed.
                # 0.4.4: and so is every setup of a meter with three decimal rollers, whatever
                # precision the routine checks compare (0 demanded all three decimals here).
                simplified, intensive = setup_flow.job_kind(rules, action)
                if running and (action == "repair" or (
                        calibration.limit == limit and calibration.region == region
                        and calibration.simplified == simplified and calibration.intensive == intensive
                        and configuration == calibration_configuration)):
                    return False
                repair = action == "repair"
                previous = (calibration.best if calibration and calibration_configuration[1][0] == source else None)
                if repair:
                    atomic_write(geometry_backup, json.dumps({"source": source, "rules": get_auto_rules()}).encode(),
                                 0o600)
                calibration, known_good = setup_flow.new_job(
                    action, limit, region, configuration, history, setup_store, previous, now,
                    simplified=simplified, intensive=intensive, make=Calibration)
                if mirrored_restart is not None:
                    # The frame confirmed earlier belongs to the unmirrored picture.
                    calibration.known_good_layout = calibration.previous_layout = None
                    known_good = None
                # 0.5.14 (B2): a digit marked as hidden by hand is known to
                # the setup from the first picture; before, only reflections it detected itself counted.
                calibration.marked_positions = tuple(hidden_reflection_slots(rules, source))
                # 0.5.19: a recently entered reading checks the whole digits of a frame with a hidden digit.
                entered = manual_reading_anchor(rules, zone)
                if entered is not None and 0 <= time.time() - entered["time"] <= 24 * 60 * 60:
                    calibration.known_reading = entered
                    calibration.known_flow = rules.get("max_flow_lph") or 0
                calibration_preview.clear()
                calibration_images.clear()
                calibration_configuration = configuration
                calibration_next = now
                # Who started which search: a setup must never start unnoticed.
                debug_log.record(kind="setup_start", action=action, trigger=trigger,
                                 region=bool(region), known_good=known_good is not None,
                                 decimals=rules["decimals"], simplified=simplified,
                                 mirrored=rules.get("image_mirrored") is True,
                                 image_rotation=rules.get("image_rotation") or 0)
            wake_worker.set()
            return True

    def calibration_status():
        with settings_lock:
            if calibration is None:
                return None
            status = calibration.status(time.monotonic())
            status["preview"] = dict(calibration_preview)
            status["flip_pending"] = bool(orientation_flip["requested"]) and status["state"] in ("waiting", "testing")
            status["image_mirrored"] = auto_rules.get("image_mirrored") is True
            status["image_rotation"] = auto_rules.get("image_rotation") or 0
            relocated_at = auto_rules.get("last_frame_relocated_at")
            if calibration.purpose == "relocate" and type(relocated_at) in (int, float):
                status["relocated_at"] = relocated_at
            if not status["seconds"] and status["state"] in ("waiting", "testing"):
                status["state"] = "timeout"
            elif (status["state"] == "waiting" and not calibration.background
                  and calibration.image_wait_expired(time.monotonic())):
                # A background fine search only gets the pictures of the routine checks
                # (about every 11 minutes) and keeps running; it is not an image timeout.
                status["state"] = "image_timeout"
            same_configuration = calibration_configuration_now() == calibration_configuration
            saved = status["state"] in ("saved", "saved_without_verification", "saved_stationary", "saved_reflection")
            saved_layout = (calibration.reflected_layout if status["state"] == "saved_reflection"
                            else calibration.candidate if saved else calibration.previous_layout)
            if saved_layout and (saved or (calibration.followup and same_configuration)):
                status["settings"] = {**saved_layout.settings(), "crop_revision": auto_rules["crop_revision"]}
            if same_configuration:
                status["skip_verification_id"] = calibration.skippable_verification_id()
            if status["state"] in ("failed", "timeout", "image_timeout") and calibration.best:
                status["proposal"] = calibration.best.settings()
            if calibration.fine_evidence and status["state"] in (
                    "failed", "timeout", "image_timeout", "saved_without_verification"):
                status["preview"] = dict(calibration.fine_evidence[1])
            return status

    def calibration_image(kind, version):
        with settings_lock:
            recent = next((content for revision, content in calibration_images.get(kind, ())
                           if str(revision) == version), None)
            if recent is not None:
                return recent
            if calibration and calibration.fine_evidence:
                _, preview, images = calibration.fine_evidence
                if str(preview.get(kind)) == version:
                    return images.get(kind)
            return None

    def run_calibration(active_rules, active_source, mode, base, camera, reference, source_key):
        nonlocal calibration, calibration_configuration, calibration_next, calibration_preview_version
        with settings_lock:
            now = time.monotonic()
            job = calibration
            if job is None or job.state not in ("waiting", "testing"):
                return False
            if job.expired(now):
                job.state = "timeout"
                return False
            if job.image_wait_expired(now) and not job.background:
                job.state = "image_timeout"
                return False
            if calibration_configuration_now() != calibration_configuration or get_auto_paused():
                job.state = "cancelled"
                return False
            configured_rules, (configured_camera, _) = calibration_configuration
            if job.paused_at is not None:
                return True
            if now < calibration_next or (active_rules, active_source) != (configured_rules, configured_camera):
                return True
            shared_result = None
            if job.background:
                if automatic_capture["seq"] <= job.automatic_seq or automatic_capture["result"] is None:
                    return True
                # Lowest priority: waiting-time work and shadow experiments first, and only with
                # spare CPU capacity. Otherwise the last digit stays open.
                if any(idle_state["jobs"]) or not system_idle():
                    return True
                if (power_saving(active_rules)
                        and automatic_capture["seq"] - job.automatic_seq < POWER_SAVING_FINE_SEARCH_EVERY):
                    # 0.7.36: in power-saving mode only every fourth check picture is searched.
                    return True
                job.automatic_seq = automatic_capture["seq"]
                picture, drawn, sample = automatic_capture["result"]
                shared_result = (picture, drawn, dict(sample))
            job.state = "testing"
            job.stage = "capture"
            if orientation_flip["requested"]:
                orientation_flip["requested"] = False
                # 0.5.32: turned on the shown job as well, so the page shows the new direction at
                # once and not only after this picture has been evaluated.
                if job.flip_orientation(active_rules["integer_digits"] + active_rules.get("fraction_digits", 3)):
                    print("Einrichtung: Ausrichtung auf Wunsch um 180° gedreht")
                    debug_log.record(kind="setup_flip", wrong_turns=list(job.wrong_turns))
            attempt = deepcopy(job)
            digital_found = {"now": False}
        if attempt.intensive:
            active_rules = {**active_rules, "decimals": 3}
        deadline = time.monotonic() + 30

        def stopped():
            # 0.5.32: "turn by 180°" ends the evaluation of this picture at once; the next picture
            # is taken right away in the turned direction.
            return (time.monotonic() >= deadline or calibration is not job or job.state != "testing"
                    or job.paused_at is not None or get_auto_paused() or orientation_flip["requested"])

        def fetch(url, token=None, timeout=8):
            if stopped():
                raise TimeoutError("Calibration stopped")
            return get_bytes(url, token, timeout=min(timeout, max(0.01, deadline - time.monotonic())))

        def report_calibration(stage, variant=None, rotation=None, positions=None):
            with settings_lock:
                if calibration is job and job.state == "testing":
                    job.stage, job.variant, job.rotation = stage, variant, rotation
                    job.attempts = attempt.attempts
                    job.row_found = attempt.row_found
                    job.agreement_threshold = attempt.agreement_threshold
                    calibration_preview["weak_positions"] = positions or []

        def report_image(kind, content, **details):
            nonlocal calibration_preview_version
            with settings_lock:
                if calibration is not job or job.state != "testing":
                    return
                calibration_preview_version += 1
                recent = calibration_images.setdefault(kind, [])
                recent.append((calibration_preview_version, content))
                del recent[:-2]
                if kind == "frame":
                    calibration_preview.clear()
                calibration_preview.update(details, **{kind: calibration_preview_version})

        result = None
        selected = None
        provisional = False
        reflected = False
        stream_pictures = []
        round_started = time.monotonic()
        round_log = {"fetch_seconds": None, "accepted_at": None, "error": None, "captured": False, "reads": [],
                     "orientation": []}
        try:
            if shared_result is not None:
                result = shared_result
            elif attempt.intensive and not attempt.stream_unavailable:
                stream_url = None
                stream_token = None
                if mode == "slfork_camera":
                    stream_url = base + "/camera?task=stream_flashlight"
                elif camera and not reference:
                    stream_url = f"http://supervisor/core/api/camera_proxy_stream/{camera}"
                    stream_token = token
                if stream_url:
                    try:
                        stream_pictures = read_last_wheel_stream(stream_url, token=stream_token, stop=stopped)
                    except (OSError, ValueError) as error:
                        if isinstance(error, HTTPError):
                            error.close()
                    if not stream_pictures and not stopped():
                        attempt.stream_unavailable = True
            if shared_result is not None:
                pass
            elif stream_pictures:
                result = capture_esp_snapshot(base, zone, "camera_stream", fetch=lambda _: stream_pictures[-1])
            elif mode == "slfork":
                result = capture(base, {}, fetch=fetch)
            elif mode == "slfork_camera":
                result = capture_edge_camera(base, zone, fetch=fetch)
            elif camera:
                result = capture_camera(camera, reference, token, zone, fetch=fetch,
                                        light=capture_light(get_source()[0], camera, token))
            result = mirror_capture(result, active_rules)
            round_log["fetch_seconds"] = time.monotonic() - round_started
            if result is not None and not stopped():
                round_log["captured"] = True
                picture, drawn, sample = result
                captured = sample_epoch(sample, zone, datetime.now(zone))
                if captured is not None:
                    if mode == "slfork":
                        sample.update(slfork_reference(sample, captured, zone, history.get("last_slfork_match", {})))
                    if attempt.simplified:
                        sample = {**sample, **{key: two_decimal_reading(sample[key])
                                              for key in ("raw_value", "actual_value") if key in sample}}
                    precision = attempt.precision(active_rules, sample.get("reference_required") is not False)
                    baseline = setup_flow.reading_baseline(
                        history, source_key, captured, attempt.followup_baseline, active_rules,
                        min(precision, configured_rules["decimals"]), zone)
                    glyph_range = glyph_whole_range(history, active_rules, zone, captured)
                    with Image.open(io.BytesIO(picture)) as frame:
                        if frame.width * frame.height > MAX_IMAGE_PIXELS:
                            raise ValueError("Kamerabild hat zu viele Pixel")
                        frame.load()
                        overlay = None
                        if drawn:
                            try:
                                with Image.open(io.BytesIO(drawn)) as marked:
                                    if marked.size == frame.size:
                                        overlay = marked.convert("RGB")
                            except (OSError, ValueError, Image.DecompressionBombError):
                                pass

                        previous_layout = None
                        frame_ready = False
                        readings = []
                        whole = active_rules["integer_digits"]
                        fraction = active_rules["fraction_digits"]
                        digit_cache = {}
                        digit_cache_lock = Lock()
                        calibration_ocr_env = {**os.environ, "OMP_THREAD_LIMIT": "1"}

                        def cached_digit(picture, light, digits, *, profile, **kwargs):
                            key = (picture.mode, picture.size, hashlib.sha256(picture.tobytes()).digest(),
                                   digits, profile)
                            with digit_cache_lock:
                                pending = digit_cache.get(key)
                                if pending is None:
                                    digit_cache[key] = future = Future()
                            if pending is not None:
                                return pending.result()
                            try:
                                value = read_register(picture, light, digits, profile=profile,
                                                      process_env=calibration_ocr_env, **kwargs)
                            except Exception as error:
                                future.set_exception(error)
                                raise
                            future.set_result(value)
                            return value

                        def on_image():
                            nonlocal frame_ready, deadline
                            now = time.monotonic()
                            round_log["accepted_at"] = now
                            deadline = now + attempt.remaining(now)
                            attempt.last_image_at = attempt.searching_since = now
                            with settings_lock:
                                job.searching_since = now
                                job.seen = attempt.seen.copy()
                            try:
                                report_image("frame", calibration_jpeg(frame, (720, 540)))
                                frame_ready = True
                            except (OSError, ValueError):
                                pass

                        def report_crop(layout, register, reading, *, last_only=False, tentative_last=False):
                            if not frame_ready:
                                return
                            box = layout.box
                            if attempt.image_hints is None:
                                try:
                                    hints = image_quality_hints(frame, layout)
                                except ValueError:
                                    hints = []
                                attempt.image_hints = hints
                                with settings_lock:
                                    if calibration is job and job.state == "testing":
                                        job.image_hints = hints
                            region = [box[0] / frame.width, box[1] / frame.height,
                                      (box[2] - box[0]) / frame.width, (box[3] - box[1]) / frame.height]
                            try:
                                digits = (reading or "").replace(".", "")
                                suspected = ()
                                if tentative_last:
                                    suspected = (whole + 2,)
                                elif len(digits) == whole + fraction and digits.count("?") == 1:
                                    # One open slot between or next to otherwise readable digits.
                                    suspected = (digits.index("?"),)
                                painted = "?" * whole + ".??" + (reading or "?") if last_only else reading
                                preview = draw_test_preview(
                                    *register[:4], painted, whole, fraction,
                                    readings=None if last_only else readings, pending=reading is None,
                                    suspected_slots=(whole + 2,) if last_only and reading == "?" else suspected,
                                    visible_slots=(whole + 2,) if last_only else None,
                                )
                                report_image("crop", calibration_jpeg(preview, (820, 300)),
                                             region=region, reading=reading, angle=layout.rotation, last_digit_only=last_only,
                                             approximate=not bool(layout.digit_boxes), method=layout.method, reason=None)
                            except (OSError, ValueError):
                                pass

                        def retain_preview(accepted=False):
                            if not (attempt.intensive and accepted and readings and readings[-1].isdigit()):
                                return
                            with settings_lock:
                                if calibration is not job or job.state != "testing":
                                    return
                                images = {}
                                for kind in ("frame", "crop"):
                                    version = calibration_preview.get(kind)
                                    content = calibration_image(kind, str(version)) if version else None
                                    if content is None:
                                        return
                                    images[kind] = content
                                attempt.retain_fine_evidence(100, True, calibration_preview, images)

                        def report_decision(reason):
                            with settings_lock:
                                if frame_ready and calibration is job and job.state == "testing":
                                    calibration_preview["reason"] = reason
                            retain_preview(accepted=reason in ("accepted", "verified"))

                        def report_regions(boxes):
                            regions = [[round(1000 * value / size) for value, size in
                                        zip(box, frame.size * 2)] for box in boxes]
                            with settings_lock:
                                if frame_ready and calibration is job and job.state == "testing":
                                    calibration_preview["regions"] = regions

                        def show_selected(layout, values):
                            nonlocal previous_layout
                            previous_layout = layout
                            readings[:] = values
                            report_crop(layout, register_for(layout), values[-1])
                            retain_preview()

                        def register_for(layout):
                            return select_register(
                                frame, None, layout.box, layout.width, layout.rotation, whole, fraction,
                                digit_boxes=layout.digit_boxes,
                            )

                        def recognize(layout, profile, register, ocr_deadline=None, *, full_precision=False,
                                      free=False):
                            # 0.5.35: ``free`` reads without the known reading's help (no whole cubic
                            # metres completed from it), to tell the right direction.
                            reduced = (attempt.simplified or active_rules["decimals"] == 2) and not full_precision
                            value = read_visible_digits(
                                *register[:4], options["helle_ziffern"], active_rules["polarity"], profile=profile,
                                whole_digits=whole, fraction_digits=2 if reduced else fraction,
                                deadline=deadline if ocr_deadline is None else ocr_deadline,
                                prefer_boxes=bool(layout.digit_boxes), recognize=cached_digit, cell_row=True,
                                whole_range=None if free else glyph_range, parallel=True,
                            )
                            return two_decimal_reading(value) if reduced else value

                        def read(layout, profile):
                            nonlocal previous_layout
                            register = register_for(layout)
                            if layout != previous_layout:
                                readings.clear()
                                previous_layout = layout
                                report_crop(layout, register, None)
                                if layout.digit_boxes and register[2]:
                                    try:
                                        tilt = digit_row_tilt(register[0], register[2])
                                    except (OSError, ValueError, ZeroDivisionError):
                                        tilt = None
                                    if tilt is not None and abs(tilt) <= 4:
                                        key = calibration_tilt_key(layout)
                                        calibration_tilts[key] = (calibration_tilts.get(key, []) + [tilt])[-9:]
                                        if len(calibration_tilts) > 40:
                                            calibration_tilts.pop(next(iter(calibration_tilts)))
                            reading = recognize(layout, profile, register)
                            readings.append(reading)
                            if len(round_log["reads"]) < SETUP_READ_LOG_LIMIT:
                                # Which frame read what: without this a failed setup could not be explained.
                                box = layout.box
                                round_log["reads"].append(
                                    f"{layout.method or 'frame'} {box[0]},{box[1]},{box[2]},{box[3]} "
                                    f"{layout.rotation}° P{OCR_PROFILES.index(profile) if profile in OCR_PROFILES else '?'} {reading}")
                            report_crop(layout, register, reading)
                            return reading

                        fine_deadline = None

                        def report_fine(variant, rotation, positions):
                            nonlocal fine_deadline
                            if fine_deadline is None:
                                fine_deadline = min(deadline, time.monotonic() + 12)
                            report_calibration("refine", variant, rotation, positions)

                        def orientation_score(layout, profile):
                            # 0.5.35: how well the free reading fits the meter; see orientation_agreement.
                            value = recognize(layout, profile, register_for(layout), fine_deadline, free=True)
                            score = orientation_agreement(value, glyph_range, whole)
                            if len(round_log["orientation"]) < SETUP_ORIENTATION_LOG_LIMIT:
                                box = layout.box
                                round_log["orientation"].append(
                                    f"{box[0]},{box[1]},{box[2]},{box[3]} {layout.rotation}° {value} {score:+d}")
                            return score

                        def read_calibration_slot(layout, index, profile):
                            register, width, whole_boxes, fraction_boxes, _ = register_for(layout)
                            if index < whole:
                                boxes = whole_boxes or approximate_whole_boxes(width, register.height, whole)
                            else:
                                boxes, index = fraction_boxes, index - whole
                            if index >= len(boxes):
                                return "?"
                            box = boxes[index]
                            if box[2] <= box[0]:
                                return "?"
                            polarity = active_rules["polarity"]
                            return read_digit(register, box, lambda picture, digits: cached_digit(
                                picture, options["helle_ziffern"] if polarity == "auto" else polarity == "light",
                                digits, profile=profile, force_polarity=polarity != "auto", deadline=fine_deadline))

                        def digital_probe():
                            """0.7.8: is this a digital display although rollers were chosen?

                            Looked at in the first pictures of a setup started by the user. It only
                            counts when every digit is read and the digits are the entered reading
                            or, without one, the same in two pictures.
                            """
                            if (attempt.automatic or attempt.background or attempt.intensive or attempt.region
                                    or len(attempt.seen) > DIGITAL_PROBE_IMAGES
                                    or active_rules.get("meter_display") == "digital"):
                                return False
                            light = bool(options["helle_ziffern"])
                            sharp = detail_picture(frame) or frame
                            try:
                                row = lcd.find_row(sharp, whole + fraction, light)
                                if row is None or len(row.boxes) != whole + fraction:
                                    return False
                                strip, boxes = lcd.row_strip(sharp, row)
                                digits = lcd.read_strip(strip, boxes, whole, light).replace(".", "")
                            except (OSError, ValueError, ZeroDivisionError, IndexError):
                                return False
                            wanted = known_window.wanted_readings(
                                attempt.known_reading, whole, active_rules["max_flow_lph"], time.time())
                            earlier, attempt.digital_seen = attempt.digital_seen, digits
                            if "?" in digits or len(digits) != whole + fraction:
                                return False
                            fits = digits[:whole] in wanted if wanted else earlier == digits
                            debug_log.record(kind="setup_digital_probe", reading=digits, fits=fits,
                                             entered=bool(wanted))
                            return fits

                        def known_window_step():
                            """0.7.2: find the digit row with the entered reading as a guide.

                            Only for a register without decimals. Returns a frame once the same
                            row showed the entered reading on two different pictures.
                            """
                            wanted = known_window.wanted_readings(
                                attempt.known_reading, whole, active_rules["max_flow_lph"], time.time())
                            if fraction or attempt.automatic or attempt.background or attempt.intensive:
                                return None
                            if not wanted:
                                # 0.7.4: no reading entered. Digits read at all are the only trace
                                # there is; none in three pictures turns the picture as well.
                                shown = str(calibration_preview.get("reading") or "")
                                attempt.window_evidence.append(sum(character.isdigit() for character in shown))
                                return None
                            ends = time.monotonic() + KNOWN_WINDOW_SECONDS

                            def with_row(layout, rect, turn=0):
                                rotation = layout.rotation + turn
                                box = layout.box
                                width = layout.width if not turn else rotated_width(
                                    box[2] - box[0], box[3] - box[1], rotation)
                                return Layout(box, rotation, width,
                                              known_window.uniform_boxes(rect, whole), "known_window")

                            def reader(layout, profile=OCR_PROFILES[0]):
                                def read_row(rect, turn=0):
                                    if stopped():
                                        return "?" * whole
                                    trial = with_row(layout, rect, turn)
                                    return read_visible_digits(
                                        *register_for(trial)[:4], options["helle_ziffern"], active_rules["polarity"],
                                        profile=profile, whole_digits=whole, fraction_digits=0,
                                        prefer_boxes=True, recognize=cached_digit, cell_row=False,
                                        whole_range=None, parallel=True)
                                return read_row

                            evidence = 0
                            window_reads = []

                            def logged(read_row):
                                def read_and_note(rect, turn=0):
                                    text = read_row(rect, turn)
                                    window_reads.append(f"{turn:+d}° {text}")
                                    return text
                                return read_and_note

                            def fitted(layout):
                                """0.7.12: the row laid onto the digits, read several ways and taken together."""
                                start = known_window.row_of(layout.digit_boxes)
                                if start is None:
                                    return None
                                rect = known_window.fit_row(register_for(layout)[0], start, whole)
                                if rect is None:
                                    return None
                                def judged(rect):
                                    wide = known_window.grown(rect, 1.08, 1.3)
                                    texts = []
                                    # 0.7.13: the two readers taken over from VisionState read the
                                    # fitted row first, when they are built in. They were trained on
                                    # such rollers and read blurred digits the text recognition
                                    # leaves open.
                                    try:
                                        fitted_register = register_for(with_row(layout, rect))
                                        cells = [*fitted_register[2], *fitted_register[3]]
                                        for read_rollers in (wheel_shadow.read, paddle_shadow.read):
                                            result = read_rollers(fitted_register[0], cells)
                                            reading = result.get("reading") if isinstance(result, dict) else None
                                            if (isinstance(reading, str) and len(reading) == whole
                                                    and all(sign.isdigit() or sign == "?" for sign in reading)):
                                                texts.append(reading)
                                    except (OSError, ValueError, TypeError, RuntimeError, IndexError) as error:
                                        print(f"Rollen-Leser in der Einrichtung nicht nutzbar: {type(error).__name__}")
                                    roller_reads = len(texts)
                                    shown, text = known_window.vote(texts, wanted) if texts else (False, "")
                                    for place, profile in ((rect, OCR_PROFILES[0]), (wide, OCR_PROFILES[0]),
                                                           (rect, OCR_PROFILES[1]), (wide, OCR_PROFILES[1])):
                                        if shown or time.monotonic() >= ends or stopped():
                                            break
                                        # A row seen one digit beside the counter is moved at once.
                                        if any(known_window.offset(seen, wanted) for seen in texts):
                                            break
                                        texts.append(reader(layout, profile)(place))
                                        shown, text = known_window.vote(texts, wanted)
                                    debug_log.record(kind="setup_known_window", step="fitted", shown=bool(texts) and shown,
                                                     reading=text if texts else "", box=list(layout.box),
                                                     rotation=layout.rotation, row=list(rect), reads=texts,
                                                     roller_reads=roller_reads)
                                    return bool(texts) and shown, text, texts

                                shown, text, texts = judged(rect)
                                if not shown:
                                    # 0.7.14: the digits fitted one place beside the counter (a thin 1 at
                                    # its end is less dark than the edge of its window): the readings
                                    # then show the entered number moved by one digit. The row is
                                    # moved by that digit and read again.
                                    jump = next((known_window.offset(seen, wanted) for seen in texts
                                                 if known_window.offset(seen, wanted)), 0)
                                    cell = (rect[2] - rect[0]) / whole
                                    moved = (round(rect[0] + jump * cell), rect[1], round(rect[2] + jump * cell), rect[3])
                                    if jump and moved[0] >= 0 and moved[2] <= 1000 and time.monotonic() < ends:
                                        rect = moved
                                        shown, text, texts = judged(rect)
                                return (with_row(layout, rect), text) if shown else None

                            if attempt.known_window is not None and attempt.known_window[1] != captured:
                                earlier = attempt.known_window[0]
                                again = fitted(earlier)
                                if again is not None:
                                    attempt.window_evidence.append(whole - again[1].count("?"))
                                    debug_log.record(kind="setup_known_window", step="confirmed", reading=again[1],
                                                     box=list(again[0].box), rotation=again[0].rotation)
                                    return again[0]
                                text = reader(earlier)(known_window.row_of(earlier.digit_boxes))
                                evidence = known_window.best_agreement(text, wanted)[0]
                                if known_window.accepts(text, wanted):
                                    attempt.window_evidence.append(evidence)
                                    debug_log.record(kind="setup_known_window", step="confirmed", reading=text,
                                                     box=list(earlier.box), rotation=earlier.rotation)
                                    return earlier
                                # 0.7.10: the same place counts, not the very same row. A digit at
                                # the edge is read in one picture and not in the next; a row
                                # beside the earlier one that shows the reading confirms it too.
                                rect, turn, text, best = known_window.search(
                                    known_window.row_of(earlier.digit_boxes), wanted, logged(reader(earlier)),
                                    min(ends, time.monotonic() + KNOWN_WINDOW_SECONDS / 2))
                                evidence = max(evidence, best)
                                if rect is not None:
                                    confirmed = with_row(earlier, rect, turn)
                                    attempt.window_evidence.append(evidence)
                                    debug_log.record(kind="setup_known_window", step="confirmed", reading=text,
                                                     box=list(confirmed.box), rotation=confirmed.rotation,
                                                     row=list(rect), reads=window_reads[:12])
                                    return confirmed
                                attempt.known_window = None
                            # 0.7.7: first the places a search in every direction found - a counter
                            # lying at any angle among other print. Searched once per setup.
                            if attempt.window_scan is None:
                                scan_started = time.monotonic()
                                attempt.window_scan = [
                                    Layout(tuple(box), rotation - 360 if rotation > 180 else rotation,
                                           rotated_width(box[2] - box[0], box[3] - box[1], rotation),
                                           known_window.uniform_boxes(row, whole), "known_window")
                                    for box, rotation, row in register_scan.places(frame, whole, stopped)]
                                debug_log.record(kind="setup_register_scan",
                                                 seconds=round(time.monotonic() - scan_started, 1),
                                                 places=[[list(place.box), place.rotation] for place in attempt.window_scan])
                            ranked = sorted((item for item in attempt.shortlist.items() if len(item[1]) == 3),
                                            key=lambda item: item[1][0], reverse=True)
                            for layout in [*attempt.window_scan,
                                           *(known_window.roomy(layout, frame.size) for layout, _score in ranked[:3])]:
                                if attempt.known_window is not None or time.monotonic() >= ends or stopped():
                                    break
                                start = known_window.row_of(layout.digit_boxes)
                                if start is not None:
                                    # 0.7.10: a row found upside down shows a few digits as well (a 0
                                    # stays a 0). Both ways are read once; the search goes on with
                                    # the way that shows more of the entered reading.
                                    twin = known_window.upside_down(layout)
                                    upright_text = logged(reader(layout))(start)
                                    twin_start = known_window.row_of(twin.digit_boxes)
                                    twin_text = logged(reader(twin))(twin_start)
                                    # 0.7.12: only on clear evidence - a single digit more read the
                                    # other way up turned a counter found the right way round.
                                    if (known_window.trace(twin_text, wanted) >= 4
                                            and known_window.trace(twin_text, wanted) >= known_window.trace(upright_text, wanted) + 3):
                                        debug_log.record(kind="setup_known_window", step="turned_over",
                                                         box=list(layout.box), rotation=twin.rotation,
                                                         upright=upright_text, turned=twin_text)
                                        layout, start = twin, twin_start
                                found = fitted(layout)
                                if found is not None:
                                    attempt.known_window = (found[0], captured)
                                    evidence = max(evidence, whole - found[1].count("?"))
                                    break
                                if start is None:
                                    register = register_for(layout)[0]
                                    window = glyph_register_layout(register, whole, 0)
                                    if window is None:
                                        continue
                                    start = (window.box[0] * 1000 // register.width, window.box[1] * 1000 // register.height,
                                             window.box[2] * 1000 // register.width, window.box[3] * 1000 // register.height)
                                reads_before = len(window_reads)
                                rect, turn, text, best = known_window.search(
                                    start, wanted, logged(reader(layout)),
                                    min(ends, time.monotonic() + KNOWN_WINDOW_SECONDS * 2 / 3))
                                evidence = max(evidence, best)
                                debug_log.record(kind="setup_known_window", step="found" if rect is not None else "searched",
                                                 reading=text, box=list(layout.box), rotation=layout.rotation,
                                                 turn=turn, row=list(rect) if rect is not None else list(start),
                                                 best=best, reads=window_reads[reads_before:][:12])
                                if rect is not None:
                                    attempt.known_window = (with_row(layout, rect, turn), captured)
                                elif best < 2 and layout in attempt.window_scan:
                                    # 0.7.9: a place of the search in every direction that shows no
                                    # trace of the entered reading is not a counter (other print, or
                                    # the row upside down). It is not tried again in this setup.
                                    attempt.window_scan = [place for place in attempt.window_scan if place != layout]
                            attempt.window_evidence.append(evidence)
                            return None

                        if attempt.intensive:
                            earlier_frames = []
                            for stream_picture in stream_pictures[:-1]:
                                try:
                                    with Image.open(io.BytesIO(stream_picture)) as earlier:
                                        if earlier.size == frame.size:
                                            earlier_frames.append(earlier.convert("RGB"))
                                except (OSError, ValueError, Image.DecompressionBombError):
                                    continue
                            transition = None
                            layout = attempt.candidate or attempt.previous_layout
                            if layout and not layout.digit_boxes:
                                register, _, whole_boxes, fraction_boxes, _ = register_for(layout)
                                boxes = normalize_digit_boxes([*whole_boxes, *fraction_boxes], register.size)
                                if len(boxes) == whole + fraction:
                                    layout = Layout(layout.box, layout.rotation, layout.width, boxes)
                            if layout and len(layout.digit_boxes) == whole + fraction:
                                def read_last(trial, profile):
                                    nonlocal previous_layout, transition
                                    register = register_for(trial)
                                    if trial != previous_layout:
                                        readings.clear()
                                        previous_layout = trial
                                        report_crop(trial, register, None, last_only=True)
                                    polarity = active_rules["polarity"]
                                    def recognize_digit(picture, digits, *, active_profile=profile):
                                        return cached_digit(
                                            picture, options["helle_ziffern"] if polarity == "auto" else polarity == "light",
                                            digits, profile=active_profile, force_polarity=polarity != "auto",
                                            deadline=deadline)

                                    digit_box = register[3][-1]
                                    if trial != layout and glyph_clipped(register[0], digit_box):
                                        # A moved frame that cuts the digit would read another digit.
                                        return "?"
                                    digit = read_digit(register[0], digit_box, recognize_digit)
                                    if trial == layout and earlier_frames:
                                        views = [turn_crop(crop_register(earlier, trial.box), trial.rotation)
                                                 for earlier in earlier_frames]
                                        previous = [read_digit(view, digit_box, recognize_digit) for view in views]
                                        observed = last_wheel_transition([*previous, digit])
                                        if observed:
                                            other = OCR_PROFILES[1] if profile == OCR_PROFILES[0] else OCR_PROFILES[0]
                                            cross_check = [read_digit(
                                                view, digit_box, partial(recognize_digit, active_profile=other)
                                            ) for view in [*views, register[0]]]
                                            if last_wheel_transition(cross_check) == observed:
                                                transition = observed
                                                digit = "?"
                                    readings.append(digit)
                                    report_crop(trial, register, digit, last_only=True)
                                    return digit

                                report_calibration("last_digit", rotation=layout.rotation)
                                if attempt.setup_last_digit and attempt.verification_pending:
                                    report_calibration("verify", rotation=layout.rotation)
                                    result_layout = attempt.verify(
                                        frame, sample, captured, active_rules, read, stopped,
                                        on_image=on_image, on_decision=report_decision,
                                    )
                                else:
                                    centre = None
                                    try:
                                        image, _, whole_px, fraction_px = register_for(layout)[:4]
                                        found = roll_center(image, [*whole_px, *fraction_px])
                                        if found is not None and image.width:
                                            centre = found * 1000 / image.width
                                    except (OSError, ValueError, TypeError, IndexError):
                                        centre = None
                                    result_layout = attempt.check_last_digit(
                                        frame, sample, captured, layout, whole, read_last,
                                        lambda: stopped() or transition is not None, on_image, report_decision,
                                        roll_center=centre,
                                    )
                                if transition:
                                    with settings_lock:
                                        if calibration is job and job.state == "testing":
                                            calibration_preview["wheel_transition"] = transition
                                    report_decision("roll_transition")
                                if result_layout is not None:
                                    if attempt.verification_pending:
                                        selected = result_layout
                                    else:
                                        attempt.begin_verification(time.monotonic())
                        elif attempt.verification_pending:
                            report_calibration("verify", rotation=attempt.candidate.rotation)
                            selected = attempt.verify(frame, sample, captured, active_rules, read, stopped,
                                                      on_image=on_image, on_decision=report_decision)
                        elif digital_probe():
                            digital_found["now"] = True
                        else:
                            report_calibration("search")
                            attempt.presort_shadow = shadow_log.enabled(active_rules, "presort") and not attempt.automatic
                            # 0.7.11: while a row that showed the entered reading waits for its
                            # second picture, the long roller search is left out: the picture goes
                            # straight to the confirmation, so more pictures fit into the setup.
                            candidate = None if (attempt.known_window is not None
                                                 and attempt.remember_image(frame, captured)) else attempt.examine(
                                frame, overlay, sample, captured,
                                {**active_rules, "learned_flow_lph": learned_flow_limit(
                                    history, active_rules["max_flow_lph"])},
                                read, stopped, baseline,
                                on_attempt=lambda variant, rotation: report_calibration("ocr", variant, rotation),
                                on_image=on_image, on_decision=report_decision,
                                refine_read=lambda layout, profile: recognize(
                                    layout, profile, register_for(layout), fine_deadline),
                                on_refine=report_fine,
                                on_regions=report_regions,
                                on_selected=show_selected,
                                read_slot=read_calibration_slot,
                                angle_read=read,
                                orientation_score=orientation_score,
                                on_angle=lambda variant, rotation: report_calibration("angle", variant, rotation),
                                on_shortlist=lambda variant, rotation: report_calibration(
                                    "shortlist", variant, rotation),
                            )
                            if attempt.presort_shadow:
                                log_presort(attempt, sample.get("esp_timestamp") or captured)
                            if candidate is None and not stopped():
                                try:
                                    candidate = known_window_step()
                                except (OSError, ValueError, ZeroDivisionError) as error:
                                    print(f"Suche mit bekanntem Stand nicht möglich: {type(error).__name__}")
                            if candidate is not None:
                                if attempt.automatic:
                                    attempt.begin_verification(time.monotonic())
                                else:
                                    selected = candidate
                            elif attempt.stationary_crop_ready():
                                selected = attempt.candidate
                                provisional = True
                            elif (glare_confirmed["id"] and attempt.glare_prompt()
                                  and attempt.glare_prompt()["id"] == glare_confirmed["id"] and attempt.confirm_glare()):
                                glare_confirmed["id"] = None
                                selected = attempt.reflected_layout
                                provisional = reflected = True
                            elif attempt.reflection_crop_ready():
                                selected = attempt.reflected_layout
                                provisional = reflected = True
                        if attempt.reference_reading is not None and attempt.counter.get("timestamp") == captured:
                            attempt.reference_image_id = hashlib.sha256(picture).hexdigest()
        except (OSError, ValueError, TypeError, Image.DecompressionBombError) as error:
            round_log["error"] = type(error).__name__
            print(f"Selbsteinrichtung konnte die Aufnahme nicht prüfen: {type(error).__name__}")
        setup_entries = []
        with settings_lock:
            now = time.monotonic()
            setup_entries = setup_round_log(attempt, round_log, round_started, now)
            for entry in setup_entries:
                entry["reason"] = calibration_preview.get("reason")
                entry["reading"] = calibration_preview.get("reading")
                if entry.get("kind") == "setup_image":
                    attempt.rounds.append({"image": entry["images"], "reason": entry["reason"],
                                           "reading": entry["reading"], "seconds": entry["round_s"],
                                           "confirmations": max(attempt.confirmations, attempt.glare_hits())})
                    del attempt.rounds[:-12]
            if attempt.searching_since is not None:
                attempt.spent += now - attempt.searching_since
                attempt.searching_since = None
                attempt.last_image_at = now
            if calibration is not job or job.state != "testing":
                return True
            # 0.7.36: a pause pressed while this picture was evaluated belongs to the shown job.
            attempt.paused_at, attempt.started = job.paused_at, max(attempt.started, job.started)
            if digital_found["now"]:
                # 0.7.8: the display is digital. The roller search ends; a digital display needs
                # no frame, its digit row is found with every check.
                save_auto_rules({**get_auto_rules(), "meter_display": "digital"}, request_check=False)
                attempt.state = "cancelled"
                setup_entries.append(setup_end_log(attempt, now))
                calibration = attempt
                _digital_rows.clear()
                request_automatic_check(on_demand=True)
                debug_log.record(kind="setup_digital", trigger="auto")
                print("Selbsteinrichtung: Digitalanzeige erkannt, Anzeigeart umgestellt")
                write_setup_log(setup_entries)
                wake_worker.set()
                return True
            if (attempt.shortlist != job.shortlist and attempt.shortlist
                    and calibration_configuration_now() == calibration_configuration):
                try:
                    scope = candidate_scope(calibration_configuration, attempt.region,
                                            attempt.simplified, attempt.intensive)
                    save_calibration_candidates(scope, attempt.shortlist)
                except OSError:
                    print("Zwischenkandidaten konnten nicht gespeichert werden.")
            if selected and not setup_save_fits(attempt, history, source_key, get_auto_rules()):
                # 0.7.36: a frame whose reading contradicts the counted consumption is never
                # saved, however often it was confirmed; the search goes on without it.
                print("Selbsteinrichtung: Rahmen passt nicht zum gezählten Stand und wird verworfen")
                debug_log.record(kind="setup_implausible", provisional=provisional, reflected=reflected,
                                 known_good=selected == attempt.known_good_layout)
                attempt.drop_candidate(selected)
                selected, provisional, reflected = None, False, False
            if attempt.expired(now):
                attempt.state = "timeout"
            elif calibration_configuration_now() != calibration_configuration or get_auto_paused():
                attempt.state = "cancelled"
            elif selected:
                try:
                    # A verified seven-digit setup is committed BEFORE any
                    # optional eighth-digit check. The fine check is independent
                    # of normal automatic consumption readings.
                    save_calibration_layout(attempt, selected, provisional=provisional,
                                            verified=not provisional, reflected=reflected)
                    if reflected and attempt.auto_reflection:
                        # Fire and Forget: a reflection found by the app is remembered like a marked one.
                        save_auto_rules({**get_auto_rules(), "reflection_estimate_enabled": True,
                                         "setup_reflection": {
                                             "source": setup_source_id(active_source),
                                             "positions": list(attempt.reflected_positions),
                                             **selected.settings(), "automatic": True}},
                                        request_check=False)
                        debug_log.record(kind="setup_glare", positions=list(attempt.reflected_positions),
                                         visible=(attempt.auto_glare or {}).get("visible"))
                    if not provisional and not attempt.automatic:
                        remember_known_good_layout(get_auto_rules(), active_source, selected)
                        history["setup_first_check_revision"] = get_auto_rules()["crop_revision"]
                        # The setup itself confirmed the reading three times.
                        history["last_match_at"] = time.time()
                    attempt.state = "saved_reflection" if reflected else "saved_stationary" if provisional else "saved"
                    if shadow_log.enabled(get_auto_rules(), "orientation") and not attempt.automatic:
                        # 0.5.37, shadow mode only: do labels and red rollers agree with the saved frame?
                        try:
                            saved_picture = picture
                        except NameError:
                            saved_picture = None
                        if saved_picture:
                            Thread(target=orientation_shadow, args=(saved_picture, selected, dict(get_auto_rules())),
                                   daemon=True).start()
                    if (attempt.simplified and not provisional and not reflected and not attempt.automatic
                            and get_auto_rules()["decimals"] == 3):
                        calibration = Calibration(
                            limit=attempt.limit, started=now, intensive=True,
                            background=True, followup=True, previous_layout=selected,
                            duration=TIME_LIMIT, attempt_limit=MAX_ATTEMPTS,
                        )
                        calibration_configuration = calibration_configuration_now()
                        calibration_next = now + LAST_DIGIT_CAPTURE_INTERVAL
                        wake_worker.set()
                        setup_entries.append(setup_end_log(attempt, now))
                        write_setup_log(setup_entries)
                        return True
                except (OSError, ValueError):
                    attempt.state = "save_failed"
            elif len(attempt.seen) >= attempt.limit or attempt.search_exhausted():
                attempt.state = "failed"
            else:
                attempt.state = "waiting"
                attempt.stage = "verify_wait" if attempt.verification_pending else "waiting"
            if attempt.state not in ("waiting", "testing"):
                setup_entries.append(setup_end_log(attempt, now))
                setup_auto_turn["count"] = 0
            calibration = attempt
            if (attempt.state == "waiting" and not attempt.verification_pending and attempt.known_window is None
                    and not (attempt.automatic or attempt.background or attempt.intensive) and attempt.region is None
                    and setup_auto_turn["count"] < MAX_AUTO_TURNS
                    # 0.7.6: only while nothing that looks like a counter was found at all. A counter
                    # found but read badly is no reason to turn the picture away from it.
                    and not attempt.shortlist
                    and len(attempt.window_evidence) >= AUTO_TURN_IMAGES
                    and max(attempt.window_evidence[-AUTO_TURN_IMAGES:]) < AUTO_TURN_DIGITS):
                # 0.7.2: three pictures without a trace of the entered reading - the counter may
                # lie on its side. Turn the picture a quarter and search again, like the button does.
                try:
                    setup_auto_turn["count"] += 1
                    debug_log.record(kind="setup_auto_turn", turns=setup_auto_turn["count"],
                                     evidence=attempt.window_evidence[-AUTO_TURN_IMAGES:])
                    print("Selbsteinrichtung: keine Spur des eingegebenen Stands, Bild wird um 90° gedreht")
                    control_calibration("turn-right", 0, trigger="auto")
                    write_setup_log(setup_entries)
                    return True
                except ValueError:
                    pass
            capture_interval = LAST_DIGIT_CAPTURE_INTERVAL if attempt.intensive else (
                PERFECT_CONFIRMATION_INTERVAL if attempt.full_hits else CAPTURE_INTERVAL)
            if not attempt.background:
                capture_interval = setup_capture_pause(capture_interval, now - round_started, get_auto_rules())
            calibration_next = now if orientation_flip["requested"] else now + capture_interval
            wake_worker.set()
        write_setup_log(setup_entries)
        return True

    _, update_progress, reset_manual_progress = start_panel(
        HISTORY, DESTINATION, GOOD_IMAGE, requested, default_decimals, default_attempts,
        get_auto_rules, save_auto_rules, options["ausschnitt"], options["vorkomma_breite"], TEST_IMAGE,
        partial(load_preferences, LANGUAGE_MODES), save_language_modes, get_delivery, save_delivery, get_source, save_source,
        wake_worker.set, test_source_image=TEST_SOURCE_IMAGE, automatic_preview=AUTOMATIC_PREVIEW,
        request_factory_reset=request_factory_reset, get_reset_status=lambda: reset_result["value"],
        skip_setup=skip_setup,
        discover_sources=partial(discover_ha_sources, token),
        camera_alignment=control_alignment,
        get_camera_health=lambda: camera_health((get_source()[0] or {}).get("camera") or "", token),
        find_kit_cameras=partial(kit_camera.safe_pending, token),
        confirm_kit_camera=lambda flow_id: kit_camera.safe_add(token, flow_id, post=post_json),
        get_kit_extras=partial(kit_camera.safe_extras, token),
        set_kit_extra=partial(kit_camera.safe_set_extra, token),
        get_wizard_image=lambda source, **options: wizard_camera_preview(
            source, token=token, zone=zone, mirrored=get_auto_rules().get("image_mirrored") is True,
            rotation=get_auto_rules().get("image_rotation") or 0, **options),
        real_demo=partial(demo.run_real_demo, select=select_register, read=read_visible_digits,
                          draw=draw_test_preview),
        synthetic_demo=partial(demo.run_demo, draw=draw_test_preview),
        get_activity=get_automatic_activity, get_background_work=get_background_work,
        get_auto_paused=get_auto_paused, save_auto_paused=save_auto_paused,
        settings_lock=settings_lock, get_calibration=calibration_status, control_calibration=control_calibration,
        get_calibration_image=calibration_image, has_calibration_backup=lambda: read_geometry_backup() is not None,
        statistics_zone=zone,
        can_start_automatic=automatic_check_available, start_automatic_check=start_automatic_now,
        meter_changed=(lambda: further_meters.sync()) if SLOT == 1 else None,
    )
    if SLOT == 1:
        further_meters = meters.Children()
        _shutdown_hooks.append(further_meters.stop_all)
        further_meters.watch()
    reminder = Reminder(token)
    pending_image = None
    startup = True
    published_standalone = bool(history.get("standalone_reading"))
    print(f"{APP_NAME} gestartet")

    def perform_factory_reset():
        nonlocal history, configured_source, setup_pending, auto_rules, delivery, source_selected
        nonlocal pending_image, startup, published_standalone, snapshot
        nonlocal handled_automatic_request, calibration
        keep_statistics = reset_mode["keep_statistics"]
        retained_history = factory_reset_history(history, keep_statistics)
        try:
            if keep_statistics:
                # Persist the counter and samples before deleting any setup files.
                atomic_write(HISTORY, json.dumps(retained_history).encode("utf-8"), 0o600)
            reminder.clear_for_reset(history)
            paths = (
                HISTORY, AUTO_RULES, SOURCE_SETTINGS, NOTIFICATIONS, LANGUAGE_MODES,
                HISTORY.with_name("manual-test-settings.json"), DESTINATION, GOOD_IMAGE,
                TEST_IMAGE, TEST_SOURCE_IMAGE, AUTOMATIC_PREVIEW, AUTO_PAUSED, geometry_backup,
                calibration_candidates_path, known_good_geometry_path,
                HISTORY.with_name("digit-library.json"),
            )
            for path in paths:
                if kept_on_reset(path, keep_statistics):
                    continue
                path.unlink(missing_ok=True)
            if not keep_statistics:
                digit_library.LIBRARY.clear()
            idle_work.forget_images(HISTORY.parent)
            # Left over from the removed "Experimentell · Mehrere Zähler" field (≤ 0.3.2).
            HISTORY.with_name("experimental-meters.json").unlink(missing_ok=True)
            history = retained_history
            auto_paused["value"] = False
            configured_source = dict(default_source)
            setup_pending = True
            source_selected = configured
            auto_rules = dict(default_auto_rules)
            delivery = dict(default_delivery)
            pending_image = None
            startup = True
            published_standalone = False
            snapshot = {**snapshot, "setup_pending": True}
            atomic_write(EFFECTIVE_OPTIONS, json.dumps(snapshot, indent=2).encode("utf-8"), 0o600)
            handled_automatic_request = automatic_request
            reset_manual_progress()
            with settings_lock:
                calibration = None
                calibration_preview.clear()
                calibration_images.clear()
            reset_result["value"] = "done"
            # Support rounds need to see a deliberate reset (setups start without a known frame).
            debug_log.record(kind="factory_reset", keep_statistics=keep_statistics)
        except (OSError, ValueError, TypeError) as error:
            print(f"Werkreset konnte nicht abgeschlossen werden: {type(error).__name__}")
            reset_result["value"] = "failed"

    while True:
        wake_worker.clear()
        if reset_requested.is_set():
            reset_requested.clear()
            perform_factory_reset()
            continue
        with settings_lock:
            requested_automatic_check = automatic_request
            run_automatic_now = requested_automatic_check is not handled_automatic_request
            active_rules = get_auto_rules()
            active_source, _ = get_source()
        mode = active_source["mode"]
        interval_minutes = automatic_interval_minutes(active_rules["interval_minutes"], mode)
        esp_camera_only = mode == "slfork_camera"
        standalone = mode in ("esphome", "slfork_camera") or mode == "camera" and not active_source["reference"]
        base = active_source["url"].rstrip("/")
        camera = active_source["camera"] if mode not in ESP_ADDRESS_MODES else ""
        reference = active_source["reference"] if mode == "camera" else ""
        source_key = source_check_key(active_source)
        now = datetime.now(zone)
        stabilizing_until, optimization_until = setup_deadlines(active_rules, active_source)
        # Frames the user placed by hand stay as they are: no fine tuning, no learned shifts.
        optimization_paused = now.timestamp() < optimization_until
        frames_fixed = frames_locked(active_rules)
        adaptive = active_rules["adaptive_interval_enabled"] and not power_saving(active_rules)
        if adaptive:
            interval_minutes = suggested_interval(interval_minutes, history.get("adaptive_flow", {}), source_key, now.month)
        interval_minutes = stabilization_interval(interval_minutes, stabilizing_until, now.timestamp())
        interval_minutes = hidden_roller_cadence(interval_minutes, active_rules, active_source, history)
        interval_minutes = power_saving_interval(interval_minutes, active_rules)
        _power_saving["on"] = power_saving(active_rules)
        mqtt_sensors.BRIDGE.set_enabled(active_rules.get("mqtt_sensors_enabled") is True)
        history["failure_pause_minutes"] = active_rules.get("failure_pause_minutes", DEFAULT_FAILURE_PAUSE_MINUTES)
        if not run_automatic_now and reschedule_next_check(history, interval_minutes):
            try:
                atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
            except OSError as error:
                print(f"Prüfintervall konnte nicht in der Historie gespeichert werden: {type(error).__name__}")
        standalone_source = source_key[1] if standalone else ""
        source_changed = history.get("check_source", initial_source_key) != source_key
        if source_changed:
            pending_image = None
        active_delivery = get_delivery()
        review_after = active_delivery["review_minutes"] * 60
        reminder.configure(enabled=active_delivery["enabled"], push=active_delivery["push"], target=active_delivery["target"],
                           delay=active_delivery["delivery_hours"] * 60 * 60)
        stationary_partial = stationary_partial_active(active_rules, active_source)
        # 0.5.36: what the estimate of unclear decimals found on this check, for the shadow log.
        decimal_shadow = None
        # 0.7.30: what the single-digit fill would have read on this check (shadow mode only).
        digit_fill_shadow = None
        decimals = 2 if stationary_partial else active_rules["decimals"]
        precision_mode = active_rules["precision_mode"]
        integer_digits = active_rules["integer_digits"]
        fraction_digits = active_rules["fraction_digits"]
        max_attempts = active_rules["attempts"]
        remaining = history.get("next_check_at", 0) - now.timestamp()
        try:
            manual_options = requested.get_nowait()
        except Empty:
            manual_options = None
        manual = manual_options is not None
        request_id = manual_options["request_id"] if manual else None
        # 0.5.57: what this check costs (OCR starts, processor seconds, memory), for the debug log.
        check_started = check_cost.begin()
        if manual:
            update_progress(request_id, "running", "Lade Zählerbild und Referenzdaten …")
        # A fine search that finds nothing for hours gives up instead of
        # running forever. A running background search for the last roller ends here.
        if (not manual and calibration is not None and calibration.background
                and calibration.purpose != "relocate" and calibration.state in ("waiting", "testing")):
            with settings_lock:
                rules_now = get_auto_rules()
                tracked = (history.get("eighth_digit_search_scope"), history.get("eighth_digit_search_since"))
                if not eighth_digit_given_up(history, rules_now) and note_eighth_digit_search(
                        history, rules_now, now.timestamp()):
                    calibration.state = "gave_up"
                    debug_log.record(kind="eighth_digit_given_up", images=len(calibration.seen),
                                     attempts=calibration.attempts)
                    print("Letzte Rolle nach mehreren Stunden nicht gefunden – die App prüft weiter mit einer Nachkommastelle weniger")
                if calibration.state == "gave_up" or tracked != (
                        history.get("eighth_digit_search_scope"), history.get("eighth_digit_search_since")):
                    try:
                        atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
                    except OSError as error:
                        print(f"Suchzeit der letzten Rolle konnte nicht gespeichert werden: {type(error).__name__}")
        # The initial seven-digit setup is persistent, but the optional fine
        # search itself is in memory. Resume it after restarts and after failed
        # or timed-out searches, without suspending normal seven-digit checks.
        if (not manual and not get_auto_paused()
                and (calibration is None or calibration.state not in ("waiting", "testing")
                     or calibration.expired(time.monotonic()))):
            with settings_lock:
                if (get_auto_rules() == active_rules and get_source()[0] == active_source
                        and not get_auto_paused()):
                    try:
                        gave_up_before = eighth_digit_given_up(history, active_rules)
                        if resume_optional_eighth_digit(
                                history, active_rules, active_source, now.timestamp(),
                                lambda: control_calibration("intensive", DEFAULT_LIMIT, trigger="eighth_digit")):
                            atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
                        elif not gave_up_before and eighth_digit_given_up(history, active_rules):
                            debug_log.record(kind="eighth_digit_given_up", images=0, attempts=0)
                            atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
                    except (OSError, ValueError, TypeError) as error:
                        print(f"Hintergrundprüfung der achten Ziffer konnte nicht erneut starten: {type(error).__name__}")
                    try:
                        if relocate_last_digit_due(history, active_rules, now.timestamp()):
                            history["last_digit_relocate_at"] = now.timestamp() + EIGHTH_DIGIT_RETRY_SECONDS
                            history.pop("last_digit_relocate_due", None)
                            if control_calibration("relocate_last", DEFAULT_LIMIT, trigger="relocate"):
                                print("Rahmen der letzten Stelle sitzt vermutlich daneben – suche ihn im Hintergrund neu")
                            atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
                    except (OSError, ValueError, TypeError) as error:
                        print(f"Neue Suche der letzten Stelle konnte nicht starten: {type(error).__name__}")
        if (not manual and calibration is not None and calibration.state in ("waiting", "testing")
                and time.monotonic() >= calibration_next
                and (not calibration.background
                     or (not startup and remaining > LAST_DIGIT_CAPTURE_INTERVAL
                         and not run_automatic_now))
                and (calibration_worker is None or not calibration_worker.is_alive())):
            calibration_worker = Thread(target=run_calibration,
                                        args=(active_rules, active_source, mode, base, camera, reference, source_key),
                                        daemon=True, name="meter-calibration")
            calibration_worker.start()
        if (not manual and calibration is not None and not calibration.automatic
                and not calibration.background
                and calibration.state in ("waiting", "testing")):
            wake_worker.wait(timeout=LAST_DIGIT_CAPTURE_INTERVAL if calibration.intensive else CAPTURE_INTERVAL)
            continue
        if alignment["until"] and not manual:
            if time.monotonic() >= alignment["until"]:
                end_alignment()
            else:
                set_activity("paused", "Kamera wird ausgerichtet. Die Prüfungen laufen danach weiter.")
                wake_worker.wait(timeout=5)
                continue
        if get_auto_paused() and not manual:
            set_activity("paused", "Automatik pausiert. Manuelle Tests bleiben verfügbar.")
            wake_worker.wait(timeout=15)
            continue
        if not manual and not ready_for_automatic(active_rules, active_source):
            job = calibration
            build = setup_autostart["build"] if setup_autostart["pending"] else ""
            setup_autostart["pending"] = False
            if setup_autostart_due(history, build, job, setup_attempted_before):
                # After an update the setup restarts on its own (Fire and Forget), once per version.
                history["setup_autostart_build"] = build
                setup_retry.update(job=None, count=0)
                try:
                    atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
                    if control_calibration("setup", DEFAULT_LIMIT, trigger="update"):
                        print("Neue App-Version: Selbsteinrichtung startet automatisch neu.")
                        debug_log.record(kind="setup_autostart", build=build)
                        continue
                except (OSError, ValueError):
                    print("Selbsteinrichtung konnte nach dem Update nicht automatisch starten.")
            if (job is not None and job.simplified and not job.automatic and not job.background
                    and not job.intensive and job.state in SETUP_RETRY_STATES):
                if setup_retry["job"] is not job:
                    setup_retry.update(job=job, at=time.monotonic() + setup_retry_delay(setup_retry["count"]))
                if time.monotonic() >= setup_retry["at"]:
                    setup_retry.update(job=None, count=setup_retry["count"] + 1)
                    try:
                        control_calibration("setup", job.limit, trigger="retry")
                    except (OSError, ValueError):
                        print("Selbsteinrichtung konnte nicht automatisch neu gestartet werden.")
                    continue
                set_activity("setup_wait", SETUP_RETRY_NOTICE if setup_retry["count"] < SETUP_RETRY_LIMIT
                             else SETUP_RETRY_LONG_NOTICE)
            else:
                setup_retry["job"] = None
                set_activity("setup_wait", SETUP_WAIT_NOTICE)
            wake_worker.wait(timeout=2)
            continue
        setup_retry.update(job=None, count=0)
        if setup_autostart["pending"] and not manual:
            setup_autostart["pending"] = False
            build = setup_autostart["build"]
            if setup_autostart_due(history, build, calibration, last_setup_unfinished):
                # The last setup did not finish: a new version tries again on its own.
                history["setup_autostart_build"] = build
                try:
                    atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
                    if control_calibration("setup", DEFAULT_LIMIT, trigger="update"):
                        print("Neue App-Version: unterbrochene Selbsteinrichtung startet automatisch neu.")
                        debug_log.record(kind="setup_autostart", build=build, reason="unfinished")
                        continue
                except (OSError, ValueError):
                    print("Selbsteinrichtung konnte nach dem Update nicht automatisch starten.")
        setup_autostart["pending"] = False
        if remaining > 0 and not startup and not manual and not source_changed and not run_automatic_now:
            set_activity("waiting", SEVENTH_DIGIT_WAIT_NOTICE if history.get("seventh_digit_wait") else
                         FRESH_OCR_NOTICE if history.get("fresh_ocr_retry_at") else
                         REFLECTION_RECHECK_NOTICE if history.get("reflection_retry_at") else
                         STANDALONE_PENDING_NOTICE if history.get("check_status") == STANDALONE_PENDING
                         else IDLE_PENDING_NOTICE if any(idle_state["jobs"]) and calibration is None
                         else "App läuft. Wartet auf die nächste automatische Prüfung.")
            # Refresh status after a Home Assistant restart, even between checks. Unchanged states
            # are skipped (publish_state); after a failed write this waits for the backoff (0.5.47).
            if "check_status" in history and not core_backoff_active():
                try:
                    publish_check(history, now, token, review_after)
                    if pending_image is not None:
                        publish(*pending_image, history, now, token, review_after)
                        pending_image = None
                    if standalone or published_standalone:
                        publish_standalone(history, standalone_source, token, get_auto_rules().get("meter_kind", "gas"))
                        published_standalone = standalone
                    publish_pulse_reading(history, token, kind=get_auto_rules().get("meter_kind", "gas"))
                    publish_consumption(history, token, get_auto_rules().get("meter_kind", "gas"))
                    publish_energy(history, token, get_auto_rules())
                    if publish_periods(history, token, get_auto_rules(), time.time(), zone):
                        atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
                    if publish_leak(history, token, get_auto_rules().get("meter_kind", "gas"), reminder):
                        atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
                except OSError as error:
                    print(f"Prüfstatus konnte nicht übertragen werden: {error}")
                check_reminder(reminder, history, now, review_after)
            waiting = next((job for job in idle_state["jobs"] if job), None)
            # The background search for the last roller must not block the
            # waiting-time work (shadow experiments, re-reads). Only a real setup does.
            if waiting is not None and (calibration is None or calibration.background
                                        or calibration.state not in ("waiting", "testing")):
                idle_state["used"], idle_record = idle_step(
                    waiting, active_rules, time.time(), time.time() + remaining, idle_state["used"],
                    on_start=idle_started)
                if idle_record is not None:
                    idle_finished(waiting, idle_record)
                    idle_state["jobs"][idle_state["jobs"].index(waiting)] = None
                    debug_log.record(kind="idle", reason=waiting["reason"], image=waiting["image"],
                                     **log_experiments(idle_record, waiting))
            wake_worker.wait(timeout=min(remaining, RETRY_INTERVAL,
                                         CAPTURE_INTERVAL if calibration is not None
                                         and calibration.state in ("waiting", "testing") else RETRY_INTERVAL))
            continue

        if not manual:
            with settings_lock:
                requested_automatic_check = automatic_request
                run_automatic_now = requested_automatic_check is not handled_automatic_request
                set_activity("working", "Automatische Prüfung startet …")
                handled_automatic_request = requested_automatic_check
        keep_schedule = startup and remaining > 0 and not source_changed and not run_automatic_now
        startup = startup and manual
        on_demand = run_automatic_now and requested_automatic_check[0]
        data = None
        outcome = "capture_unavailable"
        source_history = dict(history)
        if source_changed:
            source_history["confirmations"] = []
            for field in ("last_epoch", "last_match_at", "failure_since", "failure_attempts", "retry_suppressed", "capture_failure_since",
                          "source_connection_status", "source_connection_detail",
                          "last_digit_failures",
                          "standalone_candidate",
                          "learned_rotation", "geometry_recovery",
                          "reflection_anchor", "reflection_pending", "reflection_estimate", "reflection_streak", "reflection_live_estimate",
                          "hidden_digit_prompt", "flow_peaks", "flow_peak_samples",
                          "reflection_rechecks", "reflection_retry_at", "fresh_ocr_retry_at", "ocr_candidates", "ocr_method",
                          "last_slfork_match", "last_reference", "last_reference_time",
                          "last_reference_is_fallback", "ocr_value", "ocr_readings"):
                source_history.pop(field, None)
        source_history["check_source"] = source_key
        updated = dict(source_history)
        validation_detail = None
        lower_recovered = False
        new_consumption = None
        new_standalone = None
        shown_lowered = False
        standalone_reference = None
        fine_update = None
        fine_rotation = None
        optimizer_saved = False
        local_trial = None
        shifted_trial = None
        recovery_log = None
        turning_roller = False
        restoring_local = False
        recover_geometry = False
        geometry_warning = False
        # Confirmations obtained with another precision are not valid evidence
        # for the newly chosen automatic comparison rules.
        format_changed = any(history.get(key, default) != value for key, default, value in (
            ("comparison_decimals", decimals, decimals),
            ("comparison_integer_digits", integer_digits, integer_digits),
            ("comparison_fraction_digits", fraction_digits, fraction_digits),
            ("precision_mode", False, precision_mode),
        ))
        if format_changed:
            updated["confirmations"] = []
            if history.get("comparison_integer_digits", integer_digits) != integer_digits:
                # A temporary precision change keeps the time of the last confirmed reading.
                updated.pop("last_match_at", None)
            updated.pop("last_digit_failures", None)
            for field in ("reflection_anchor", "reflection_pending", "reflection_estimate", "reflection_streak",
                          "reflection_live_estimate", "reflection_rechecks", "reflection_retry_at"):
                updated.pop(field, None)
            if history.get("comparison_integer_digits", integer_digits) != integer_digits:
                updated.pop("standalone_reading", None)
        if format_changed or run_automatic_now:
            updated.pop("standalone_candidate", None)
        updated["comparison_decimals"] = decimals
        updated["comparison_integer_digits"] = integer_digits
        updated["comparison_fraction_digits"] = fraction_digits
        updated["precision_mode"] = precision_mode
        updated["check_detail"] = "Bild oder Messwert fehlt. Verbindung prüfen."
        manual_result = {"status": "capture_unavailable", "detail": updated["check_detail"]}
        diagnostics = {}
        sample = None
        raw_fallback = False
        duplicate_cycle = False
        cached_standalone = False
        setup_finished_in_check = False
        reflection_recheck = None
        ocr_candidates = []
        ocr_method = None
        exhausted_ocr = False
        rotation_trials = 0
        decoded_test_image = False
        image_id = None
        automatic_preview_ready = False
        live_deadline = (time.monotonic() + LIVE_CAPTURE_WINDOW_SECONDS
                         if active_source["mode"] == "camera" else None)
        try:
            manual_upload = manual and bool(manual_options.get("image"))
            if manual_upload:
                update_progress(request_id, "running", "Testbild geladen – prüfe Ausschnitt und Ziffern …")
                result = (manual_options["image"], None, {
                    "esp_timestamp": datetime.now(zone).isoformat(),
                    "reference_required": False,
                    "image_source": "manual_upload",
                    "raw_value": None,
                    "actual_value": None,
                })
            else:
                if not manual:
                    set_activity("working", "Kamerabild wird angefordert …" if camera or esp_camera_only else
                                 "Die App wartet auf Bild und Messwerte vom ESP …")
                if camera:
                    def take_camera():
                        return capture_camera(
                            camera, reference, token, zone,
                            timeout=min(8, max(0.2, live_deadline - time.monotonic())) if live_deadline else 8,
                            light=capture_light(active_source, camera, token),
                        )

                    if manual:
                        result = take_camera()
                    else:
                        # 0.7.39: a camera that answers late now and then no longer costs a whole
                        # check interval; the fetch is repeated after a short pause.
                        def restart_window():
                            nonlocal live_deadline
                            if live_deadline is not None:
                                live_deadline = time.monotonic() + LIVE_CAPTURE_WINDOW_SECONDS

                        result = retry_capture(take_camera, before_retry=restart_window,
                                               stopped=get_auto_paused)
                elif esp_camera_only:
                    result = capture_edge_camera(base, zone)
                else:
                    result = capture(base, diagnostics)
            if mode == "slfork" and result is None and not slfork_cycle_failed(diagnostics):
                print("Noch kein ausgerichtetes SLFork-Bild verfügbar. Neuer Versuch in 10 Sekunden.")
                if not manual:
                    set_activity("working", "Die App wartet auf ein aktuelles Bild vom ESP …")
                time.sleep(10)
                result = capture(base, diagnostics)
            if mode == "slfork" and not manual_upload and (
                result is None or slfork_cycle_failed(diagnostics)
                or sample_epoch(result[2], zone, datetime.now(zone)) is None
            ):
                raw_fallback = True
                if manual:
                    update_progress(request_id, "running", SLFORK_RAW_NOTICE)
                else:
                    set_activity("working", SLFORK_RAW_NOTICE)
                result = capture_slfork_raw(base, zone)
            if not manual_upload:
                result = mirror_capture(result, active_rules)
            if result is not None and not manual and not manual_upload and not raw_fallback:
                with settings_lock:
                    automatic_capture.update(seq=automatic_capture["seq"] + 1, result=result)
            if result is not None:
                if not manual:
                    set_activity("working", "Bild wird vorbereitet.")
                    updated["source_connection_status"] = "stale" if raw_fallback else "connected"
                    updated["source_connection_detail"] = (
                        "Aufbereitetes ESP-Bild nicht nutzbar. Rohbild ohne ESP-Referenz geprüft." if raw_fallback else
                        "Kamera erreichbar. Frisches Bild empfangen." if camera or esp_camera_only else
                        "ESP erreichbar. Bild und Messwerte empfangen."
                    )
                if manual:
                    update_progress(request_id, "running", "Bild geladen – überprüfe Zeitstempel und Ziffernbereich …")
                picture, overlay, sample = result
                now = datetime.now(zone)
                captured = sample_epoch(sample, zone, now)
                if not manual and standalone and captured is not None:
                    image_id = hashlib.sha256(picture).hexdigest()
                    pending = updated.get("standalone_candidate") or standalone_calibration_reference(
                        active_rules, active_source, source_key, captured, history.get("consumption", {}),
                    )
                    if (pending and pending.get("image_id") == image_id
                            and pending["counter"]["source"] == source_key
                            and 0 <= captured - pending["counter"]["timestamp"] <= FRESH_SAMPLE_AGE):
                        cached_standalone = True
                        outcome = updated["status"] = STANDALONE_PENDING
                        updated["source_connection_status"] = "stale"
                        updated["source_connection_detail"] = "Home-Assistant-Kamera erreichbar; dieses Bild wurde bereits geprüft."
                        updated["check_detail"] = STANDALONE_PENDING_NOTICE
                        result = None
                if result is not None and not manual and (captured is None or captured <= updated.get("last_epoch", 0)):
                    updated["source_connection_status"] = "stale"
                    if captured is None:
                        updated["source_connection_detail"] = (
                            "ESP erreichbar, aber das Bild ist älter als 15 Minuten oder hat einen ungültigen Zeitstempel."
                            if not camera else "Kamera erreichbar, aber das Bild hat einen ungültigen Zeitstempel."
                        )
                    else:
                        updated["source_connection_detail"] = (
                            "ESP erreichbar. Seit der letzten Prüfung kam kein neues Bild; das vorhandene Bild ist noch nicht veraltet."
                            if not camera else "Home-Assistant-Kamera erreichbar; dieses Bild wurde bereits geprüft."
                        )
                    if (captured is not None and captured == updated.get("last_epoch")
                            and history.get("check_status") and not format_changed):
                        outcome = history["check_status"]
                        updated["check_detail"] = history["check_detail"]
                        duplicate_cycle = mode == "slfork" and not raw_fallback
                    else:
                        outcome = "stale_sample"
                        updated["check_detail"] = "Bild zu alt oder schon geprüft."
                    result = None
            if result is not None:
                image_time = captured if captured is not None else sample_timestamp(sample, zone)
                if mode == "slfork" and not manual_upload and not raw_fallback:
                    sample.update(slfork_reference(sample, image_time, zone, updated.get("last_slfork_match", {})))
                manual_reference = manual_options.get("manual_reference", "") if manual else ""
                apply_manual_reference(sample, manual_reference,
                                       manual_options["decimals"] if manual else decimals,
                                       integer_digits)
                with Image.open(io.BytesIO(picture)) as frame:
                    if frame.width * frame.height > MAX_IMAGE_PIXELS:
                        raise ValueError("Kamerabild hat zu viele Pixel")
                    if frame.format != "JPEG":
                        if not (camera or manual and manual_options.get("image")) or frame.format != "PNG":
                            raise ValueError("Das Kameraformat wird nicht unterstützt")
                        with io.BytesIO() as normalized:
                            frame.convert("RGB").save(normalized, "JPEG", quality=95)
                            picture = normalized.getvalue()
                    frame.load()
                    decoded_test_image = manual_upload
                    if manual:
                        atomic_write(TEST_SOURCE_IMAGE, picture, 0o600)
                    ocr_readings = []
                    ocr_error = None
                    local_enabled = False
                    detect_raw = False
                    rotation_adjustment = 0
                    rotation_key = None
                    try:
                        crop_rules = manual_options if manual else active_rules
                        manual_crop = crop
                        manual_width = options["vorkomma_breite"]
                        selected_overlay = overlay
                        rotation = 0
                        # SLFork's raw camera image can have completely different
                        # coordinates from its processed alg.jpg. Try detecting
                        # the digit strip on the full raw image first, even if
                        # the normal processed-image crop is saved manually.
                        # 0.5.55: an uploaded picture of another size (a phone photo) cannot use the
                        # frame of the camera picture; the counter is searched in it instead.
                        foreign_upload = manual_upload and uploaded_foreign(frame)
                        detect_raw = (crop_rules["crop_mode"] == "auto" or foreign_upload
                                      or (raw_fallback and not manual))
                        custom_boxes = crop_rules.get("digit_boxes") if not detect_raw else None
                        if crop_rules["crop_mode"] == "manual":
                            rotation = crop_rules.get("rotation", 0)
                            manual_width = crop_rules["width"]
                            manual_crop = crop_coordinates(crop_rules["crop"], manual_width, rotation)
                            selected_overlay = None
                        if not manual and selected_overlay is None and not custom_boxes:
                            rotation_key = [
                                *manual_crop, manual_width, rotation, detect_raw, integer_digits, fraction_digits,
                                raw_fallback,
                            ]
                            if active_rules["crop_revision"]:
                                rotation_key.append(active_rules["crop_revision"])
                            learned = updated.get("learned_rotation", {})
                            if isinstance(learned, dict) and learned.get("crop") == rotation_key:
                                rotation_adjustment = learned.get("adjustment", 0)
                            pending = updated.get("standalone_candidate", {})
                            if standalone and pending.get("crop") == rotation_key:
                                rotation_adjustment = pending.get("rotation_adjustment", rotation_adjustment)
                            if type(rotation_adjustment) is not int or abs(rotation_adjustment) > MAX_LEARNED_ROTATION:
                                rotation_adjustment = 0
                        base_adjustment = rotation_adjustment
                        # Whole degrees stay in ``rotation`` (saved geometry); the image itself is turned
                        # by the set 0.1° remainder plus the tilt the app measured over recent checks.
                        skew_key = None
                        skew_state = {}
                        view_rotation = rotation
                        if crop_rules["crop_mode"] == "manual" and not detect_raw:
                            view_rotation = rotation + valid_fine_rotation(crop_rules.get("rotation_fine", 0))
                            # Hand-placed frames are read exactly as placed: no learned extra tilt.
                            if not manual and custom_boxes and not frames_fixed:
                                # Not tied to the frame revision: re-placing a single frame (e.g. the
                                # last digit) keeps the learned tilt instead of starting from zero.
                                skew_key = [crop_rules["crop"], manual_width, rotation,
                                            valid_fine_rotation(crop_rules.get("rotation_fine", 0))]
                                skew_state = updated.get("skew")
                                if not isinstance(skew_state, dict) or skew_state.get("key") != skew_key:
                                    # New geometry: start from the tilt the setup measured.
                                    skew_state = initial_skew_state(skew_key, crop_rules.get("skew_seed"))
                                view_rotation += skew_offset(skew_state)

                        # 0.5.63: digital displays (LCD) are found and read with lcd.py.
                        digital_display = active_rules.get("meter_display") == "digital"

                        def prepare_register(original, current_overlay):
                            if base_adjustment and not digital_display:
                                return select_tilted_register(
                                    original, manual_crop, manual_width, view_rotation, base_adjustment,
                                    integer_digits, fraction_digits, detect_raw,
                                )
                            return select_register(
                                original, current_overlay, manual_crop, manual_width, view_rotation,
                                integer_digits, fraction_digits, detect_raw=detect_raw, digit_boxes=custom_boxes,
                                search_counter=manual_upload, digital=digital_display,
                            )

                        register, integer_width, whole_boxes, fraction_boxes, source = prepare_register(
                            frame, selected_overlay
                        )
                        if not manual:
                            # 0.5.33: the overview shows the cut-out of the running check at once
                            # ("Aktuelles Testbild"); the coloured result replaces it at the end.
                            try:
                                early_preview = draw_test_preview(
                                    register, integer_width, whole_boxes, fraction_boxes, None,
                                    integer_digits, fraction_digits, pending=True)
                                with io.BytesIO() as buffer:
                                    early_preview.save(buffer, "JPEG", quality=88, optimize=True)
                                    atomic_write(AUTOMATIC_PREVIEW, buffer.getvalue(), 0o600)
                            except (OSError, ValueError):
                                pass
                        tilt_measured, tilt_skip = None, None
                        if skew_key is None:
                            tilt_skip = ("user_frames" if frames_fixed else
                                         "no_frames" if crop_rules["crop_mode"] == "manual" else "auto_crop")
                        elif base_adjustment:
                            tilt_skip = "learned_rotation"
                        else:
                            try:
                                # All digits except the turning last roller. A digit whose right
                                # neighbour shows 8 or 9 is already lifted by the carry, so it is left out.
                                tilt_boxes = [*whole_boxes, *fraction_boxes][:max(0, integer_digits + fraction_digits - 1)]
                                counter_now = (source_history.get("consumption") or {}).get("reading_litres")
                                shown = (str(counter_now).zfill(integer_digits + 3)[:integer_digits + fraction_digits]
                                         if type(counter_now) is int else "")
                                lifted = {index for index in range(len(tilt_boxes))
                                          if index + 1 < len(shown) and shown[index + 1] in "89"}
                                tilt_measured = digit_row_tilt(register, tilt_boxes, skip=lifted)
                                tilt_skip = None if tilt_measured is not None else f"unmeasured:{len(whole_boxes)}"
                                updated["skew"] = note_skew(skew_state, tilt_measured)
                            except (OSError, ValueError, ZeroDivisionError) as error:
                                tilt_skip = type(error).__name__
                        read_state = {"register": register, "integer_width": integer_width,
                                      "whole_boxes": whole_boxes, "fraction_boxes": fraction_boxes,
                                      "source": source, "picture": picture, "captured": captured,
                                      "image_id": image_id, "attempts": 0, "frame_reads": []}
                        # An uploaded test picture is read as it is: no fresh camera picture between the attempts.
                        live_source = live_deadline is not None and not manual_upload

                        # Leading digits confirmed by a complete read are taken over (read_plan).
                        previous_counter = history.get("consumption")
                        assumed_whole = "" if manual or not custom_boxes or stationary_partial else read_plan.assumed_prefix(
                            read_plan_state, active_rules,
                            previous_counter if isinstance(previous_counter, dict)
                            and previous_counter.get("source") == source_key else None, time.time())

                        def roller_readers(layout):
                            """0.7.14: the reading of the roller reader, checked by the line reader, or None.

                            For counters with rollers and pointer dials set up with their own digit
                            frames. The roller reader gives every digit; it counts when the line
                            reader read at least all digits but one and contradicts none of them.
                            """
                            if (manual or not custom_boxes or fraction_digits
                                    or active_rules.get("meter_display") != "mixed"):
                                return None
                            try:
                                cells = [*layout[2], *layout[3]]
                                rollers = wheel_shadow.read(layout[0], cells).get("reading")
                                line = paddle_shadow.read(layout[0], cells).get("reading")
                            except (OSError, ValueError, TypeError, RuntimeError, IndexError, AttributeError):
                                return None
                            if not (isinstance(rollers, str) and rollers.isdigit() and len(rollers) == integer_digits
                                    and isinstance(line, str) and len(line) == integer_digits):
                                return None
                            read_by_line = sum(1 for sign in line if sign.isdigit())
                            if read_by_line < integer_digits - 1 or any(
                                    sign.isdigit() and sign != digit for sign, digit in zip(line, rollers)):
                                return None
                            return rollers

                        def read_layout(layout, profile):
                            if digital_display and read_state["source"] == "lcd":
                                # Seven segments are read from their fields, not by text recognition.
                                return lcd.read_strip(layout[0], [*layout[2], *layout[3]], integer_digits,
                                                      bool(options["helle_ziffern"]))
                            by_rollers = roller_readers(layout)
                            if by_rollers is not None:
                                # The text recognition used so far reads along in shadow mode: its
                                # reading is only written to the log beside the one that counts.
                                try:
                                    shadow = read_visible_digits(
                                        *layout[:4], options["helle_ziffern"], active_rules["polarity"], profile=profile,
                                        whole_digits=integer_digits, fraction_digits=fraction_digits, prefer_boxes=True)
                                except (OSError, ValueError) as error:
                                    shadow = type(error).__name__
                                debug_log.record(kind="reader_choice", reading=by_rollers, text_recognition=shadow,
                                                 same=shadow == by_rollers)
                                return by_rollers
                            return read_visible_digits(
                                *layout[:4], options["helle_ziffern"],
                                manual_options["polarity"] if manual else active_rules["polarity"],
                                profile=profile, whole_digits=integer_digits, fraction_digits=fraction_digits,
                                # Only the compared decimal places and one more roller (it shows whether
                                # the last compared roller is turning) are read in routine checks.
                                needed_fraction=None if manual else min(fraction_digits, decimals + 1),
                                assumed_whole=assumed_whole,
                                **({"prefer_boxes": True} if custom_boxes else {}),
                                whole_range=None if manual else glyph_whole_range(
                                    history, active_rules, zone, read_state["captured"]),
                            )

                        def read(profile):
                            if live_source and (manual or not standalone) and read_state["attempts"]:
                                remaining = live_deadline - time.monotonic()
                                if remaining <= 0:
                                    return "?"
                                latest = mirror_capture(capture_camera(
                                    camera, reference, token, zone,
                                    timeout=min(8, max(0.2, remaining)),
                                    light=capture_light(active_source, camera, token),
                                ), active_rules)
                                if latest is None:
                                    return "?"
                                latest_picture, latest_overlay, latest_sample = latest
                                latest_time = sample_epoch(latest_sample, zone, datetime.now(zone))
                                apply_manual_reference(latest_sample, manual_reference,
                                                       manual_options["decimals"] if manual else decimals,
                                                       integer_digits)
                                with Image.open(io.BytesIO(latest_picture)) as latest_frame:
                                    if latest_frame.width * latest_frame.height > MAX_IMAGE_PIXELS:
                                        raise ValueError("Kamerabild hat zu viele Pixel")
                                    if latest_frame.format != "JPEG":
                                        if latest_frame.format != "PNG":
                                            raise ValueError("Das Kameraformat wird nicht unterstützt")
                                        with io.BytesIO() as normalized:
                                            latest_frame.convert("RGB").save(normalized, "JPEG", quality=95)
                                            latest_picture = normalized.getvalue()
                                    latest_frame.load()
                                    if manual:
                                        atomic_write(TEST_SOURCE_IMAGE, latest_picture, 0o600)
                                    latest_register, latest_integer_width, latest_whole, latest_fraction, latest_source = prepare_register(
                                        latest_frame, latest_overlay,
                                    )
                                sample.clear()
                                sample.update(latest_sample)
                                read_state.update(register=latest_register,
                                                  integer_width=latest_integer_width,
                                                  whole_boxes=latest_whole, fraction_boxes=latest_fraction,
                                                  source=latest_source, picture=latest_picture,
                                                  captured=latest_time, frame_reads=[],
                                                  image_id=hashlib.sha256(latest_picture).hexdigest()
                                                  if standalone and not manual else None)
                            read_state["attempts"] += 1
                            observed = read_layout((
                                read_state["register"], read_state["integer_width"],
                                read_state["whole_boxes"], read_state["fraction_boxes"],
                            ), profile)
                            read_state["frame_reads"].append(str(observed))
                            return observed
                        if manual:
                            update_progress(request_id, "ocr", f"OCR-Prüfung gestartet (max. {manual_options['attempts']} Versuche).", 0)
                        def report_ocr(attempts, message):
                            if manual:
                                # Every reading so far, so the test shows the digits while it runs (0.5.0).
                                update_progress(request_id, "ocr", message, attempts,
                                                readings=list(read_state["frame_reads"])[-12:])
                            else:
                                running = "läuft" in message
                                current_attempt = attempts + 1 if running else attempts
                                set_activity("working", f"Zählerbild wird gelesen · Versuch {current_attempt} von {ocr_limit}",
                                             completed=attempts, total=ocr_limit,
                                             reading=ocr_readings[-1] if ocr_readings else None,
                                             readings=ocr_readings)
                        require_consensus = (raw_fallback and not manual_reference) or (standalone and not manual)
                        configured_attempts = manual_options["attempts"] if manual else max_attempts
                        if require_consensus:
                            configured_attempts = max(2, configured_attempts)
                        local_enabled = (not manual and not optimization_paused and not frames_fixed and not raw_fallback
                                         and active_rules["fine_alignment_enabled"] and crop_rules["crop_mode"] == "manual")
                        extra_attempts = (10 if not manual and not local_enabled and not optimization_paused
                                          and history.get("failure_attempts", 0) == 0
                                          and not history.get("retry_suppressed") else 0)
                        ocr_limit = min(15, configured_attempts + (5 if local_enabled else extra_attempts))
                        if live_source:
                            ocr_limit = min(ocr_limit, LIVE_CAPTURE_MAX_ATTEMPTS)
                        reserve_for_rotation = (2 * len(INTENSIVE_ROTATIONS)
                                                if extra_attempts and source != "auto" and not custom_boxes
                                                and not stationary_partial else 0)
                        regular_limit = min(configured_attempts, ocr_limit) if local_enabled else ocr_limit - reserve_for_rotation
                        regular_attempts = min(configured_attempts, regular_limit)
                        comparison_decimals = manual_options["decimals"] if manual else decimals
                        exact_partial = stationary_partial and not manual

                        def stop_ocr():
                            return (not manual and get_auto_paused()) or (live_source and time.monotonic() >= live_deadline)

                        digit_probe_enabled = not manual and not raw_fallback and not sample.get("reference_is_fallback")

                        def stop_before_extra_profile():
                            if stop_ocr():
                                return True
                            same_frame = read_state["frame_reads"]
                            if not digit_probe_enabled or not same_frame:
                                return False
                            if len(same_frame) == 1:
                                return live_source and missing_digit_pattern(same_frame[-1], comparison_decimals,
                                                                             integer_digits) is not None
                            return disputed_digit_pattern(same_frame, comparison_decimals, integer_digits) is not None

                        ocr, ocr_confirmed, ocr_attempts = read_with_retries(
                            read, sample, comparison_decimals,
                            progress=report_ocr,
                            max_attempts=regular_attempts,
                            trace=ocr_readings, standalone=require_consensus,
                            integer_digits=integer_digits,
                            extra_attempts=regular_limit - regular_attempts,
                            stop_before_attempt=stop_before_extra_profile,
                            force_all_attempts=manual,
                            profiles=lighting_ocr_profiles(register),
                            defer_composition=digit_probe_enabled,
                            exact_prefix=exact_partial,
                        )
                        regular_status, _ = compare_sample(sample, ocr, comparison_decimals,
                                                           ocr_confirmed=ocr_confirmed, integer_digits=integer_digits,
                                                           exact_prefix=exact_partial)
                        same_frame = read_state["frame_reads"]
                        observed = same_frame[-1] if same_frame else ""
                        pattern = disputed_digit_pattern(same_frame, comparison_decimals, integer_digits,
                                                         SHIFTED_DIGIT_POSITIONS)
                        # 0.6.7: unclear compared digits are filled when the roller reader and the row
                        # reader agree on them; standard for everyone since 0.6.8 (can be switched off).
                        fill_source = observed or ocr
                        if (not manual and regular_status != "match" and read_state.get("register") is not None
                                and experiments.extra_readers_active(active_rules)
                                and active_rules.get("meter_display") != "digital"):
                            reader_results = []
                            try:
                                filled_reading = experiments.reader_fill(
                                    fill_source, read_state["register"],
                                    [*read_state["whole_boxes"], *read_state["fraction_boxes"]],
                                    comparison_decimals, integer_digits, (wheel_shadow.read, paddle_shadow.read),
                                    seen=reader_results)
                            except (OSError, ValueError, TypeError, RuntimeError, KeyError):
                                filled_reading = None
                            if not filled_reading and shadow_log.enabled(active_rules, "digit_fill"):
                                # 0.7.30, shadow mode only: the same reader results, filled digit by digit.
                                single_fill = experiments.digit_fill(fill_source, reader_results,
                                                                     comparison_decimals, integer_digits)
                                if single_fill:
                                    digit_fill_shadow = {
                                        "reading": single_fill, "established": fill_source,
                                        "confidence": [result.get("confidence") for result in reader_results],
                                    }
                            if filled_reading and compare_sample(
                                    sample, filled_reading, comparison_decimals, integer_digits=integer_digits,
                                    exact_prefix=exact_partial)[0] in ("match", "ocr_only"):
                                shadow_log.record("reader_fill", image=str(read_state.get("captured") or ""),
                                                  shadow={"reading": filled_reading},
                                                  established={"reading": fill_source}, agree=None)
                                ocr, ocr_confirmed, ocr_readings = filled_reading, True, [filled_reading, filled_reading]
                                ocr_method = "reader_fill"
                                observed, pattern = filled_reading, None
                                regular_status = compare_sample(
                                    sample, ocr, comparison_decimals, ocr_confirmed=ocr_confirmed,
                                    integer_digits=integer_digits, exact_prefix=exact_partial)[0]
                        paused_now = not manual and get_auto_paused()
                        # 0.5.14 (B5): a digit known to be hidden is not rechecked
                        # intensively; that only cost time (about 70 s per check, recheck timed out).
                        hidden_known = (not manual and only_known_hidden_unclear(
                            observed or ocr, comparison_decimals, integer_digits,
                            hidden_reflection_slots(active_rules, active_source)))
                        # 0.5.50: only the last compared roller(s) unclear while gas flows: a turning
                        # roller. No intensive re-read (it timed out almost every time).
                        turning_roller = bool(
                            not manual and turning_tail_unclear(observed or ocr, comparison_decimals, integer_digits)
                            and meter_running(observed or ocr, comparison_decimals, integer_digits,
                                              history.get("reflection_anchor"), history.get("consumption"),
                                              read_state["captured"]))
                        near_hit = (digit_probe_enabled and regular_status != "match" and not hidden_known
                                    and not turning_roller
                                    and read_state["captured"] is not None and not sample.get("reference_is_fallback")
                                    and (pattern or not ocr_confirmed
                                         and missing_digit_pattern(observed, comparison_decimals, integer_digits,
                                                                   SHIFTED_DIGIT_POSITIONS))
                                    and not paused_now)
                        recovery_log = {"tried": near_hit}
                        if not near_hit:
                            recovery_log["reason"] = (
                                "matched" if regular_status == "match" else
                                "hidden_known" if hidden_known else
                                "turning_roller" if turning_roller else
                                "confirmed" if ocr_confirmed else
                                "disabled" if not digit_probe_enabled else
                                "paused" if paused_now else
                                "no_capture_time" if read_state["captured"] is None else
                                "fallback_reference" if sample.get("reference_is_fallback") else
                                "too_many_unclear")
                        if near_hit:
                            layout = tuple(read_state[key] for key in (
                                "register", "integer_width", "whole_boxes", "fraction_boxes",
                            ))
                            # Only digits that are really missing get extra reads, up to SHIFTED_DIGIT_READS.
                            budget = ocr_attempts + SHIFTED_DIGIT_READS
                            recovery_started = time.monotonic()
                            recovery_reads = ocr_attempts
                            # Own budget on the image already taken: the live capture window (fresh
                            # pictures for a moving meter) is usually used up by the regular reads.
                            # 0.4.0: planned from the measured seconds per read on this machine.
                            optimizer_state = updated.setdefault("optimizer", {})
                            if not isinstance(optimizer_state, dict):
                                optimizer_state = updated["optimizer"] = {}
                            recovery_seconds = max(DIGIT_RECOVERY_SECONDS, optimizer.recheck_seconds(optimizer_state))
                            digit_deadline = recovery_started + recovery_seconds

                            def stop_recovery():
                                return (not manual and get_auto_paused()) or time.monotonic() >= digit_deadline

                            def report_digit(attempts, box=None, evidence=None, position=None):
                                if box is not None and pattern:
                                    if position is None:
                                        position = pattern.index("?")
                                    candidate = {
                                        "position": position + (position < integer_digits), "box": box,
                                        "angle": view_rotation + base_adjustment, "evidence": evidence,
                                    }
                                    rank = {"accepted": 3, "agreement": 2, "disagreement": 1, "unclear": 0}
                                    ocr_candidates.append(candidate)
                                    ocr_candidates.sort(key=lambda entry: rank[entry["evidence"]], reverse=True)
                                    del ocr_candidates[3:]
                                set_activity("working", SINGLE_DIGIT_RECHECK, completed=ocr_attempts + attempts,
                                             total=budget, reading=observed, candidates=list(ocr_candidates))

                            if len(same_frame) == 1:
                                report_digit(0)
                                try:
                                    same_frame.append(read_visible_digits(
                                        *layout, options["helle_ziffern"], active_rules["polarity"],
                                        profile=OCR_PROFILES[1], whole_digits=integer_digits,
                                        fraction_digits=fraction_digits, prefer_boxes=bool(custom_boxes),
                                        deadline=digit_deadline,
                                    ))
                                except (OSError, subprocess.SubprocessError):
                                    pass
                                ocr_attempts += 1
                            pattern = (disputed_digit_pattern(same_frame, comparison_decimals, integer_digits,
                                                              SHIFTED_DIGIT_POSITIONS)
                                       or single_missing_digit(observed, same_frame, comparison_decimals, integer_digits,
                                                               SHIFTED_DIGIT_POSITIONS))
                            optimizable = (bool(custom_boxes) and crop_rules["crop_mode"] == "manual" and not detect_raw
                                           and not base_adjustment and not raw_fallback
                                           and read_state["picture"] is not None and len(same_frame) >= 2)
                            if optimizable and not stop_recovery():
                                # (1) angle ±1°/±2°, (2) decimal frames up/down – resumed on the next picture.
                                optimizer.plan(optimizer_state, geometry_check_key(active_rules, source_key))
                                planned = optimizer.next_trials(optimizer_state, optimizer.trials_per_image(optimizer_state))
                                required_slots = integer_digits + comparison_decimals
                                base_rows = list(same_frame[:2])
                                done = 0
                                trial_log = []
                                left, top, right, bottom = manual_crop
                                try:
                                    with Image.open(io.BytesIO(read_state["picture"])) as original:
                                        for trial in planned:
                                            if stop_recovery():
                                                break
                                            geometry = optimizer.trial_geometry(
                                                trial, view_rotation, custom_boxes, layout[0].height, integer_digits)
                                            done += 1
                                            if geometry is None:
                                                continue
                                            angle, boxes = geometry
                                            width = manual_width if angle == view_rotation else min(
                                                manual_width, rotated_width(right - left, bottom - top, angle))
                                            done_now, total = optimizer.progress(optimizer_state)
                                            set_activity("working", OPTIMIZER_STATUS.format(
                                                done=done_now + done, total=total, trial=optimizer.describe(trial)),
                                                completed=ocr_attempts, total=budget, reading=observed)
                                            try:
                                                trial_register = select_register(
                                                    original, None, manual_crop, width, angle,
                                                    integer_digits, fraction_digits, digit_boxes=boxes,
                                                )
                                                values = [read_layout(trial_register[:4], profile)
                                                          for profile in OCR_PROFILES[:2]]
                                            except (OSError, ValueError, subprocess.SubprocessError):
                                                continue
                                            ocr_attempts += 2
                                            trial_sure, base_sure, contradiction = optimizer.note_result(
                                                optimizer_state, trial, values, base_rows, required_slots)
                                            trial_log.append([trial, trial_sure, base_sure, contradiction])
                                            optimizer_state["height"] = layout[0].height
                                            prefix = meter_prefix(values[0], comparison_decimals, integer_digits)
                                            if (not contradiction and prefix is not None
                                                    and prefix == meter_prefix(values[1], comparison_decimals, integer_digits)
                                                    and compare_sample(sample, values[0], comparison_decimals,
                                                                       integer_digits=integer_digits,
                                                                       exact_prefix=exact_partial)[0] in ("match", "ocr_only")):
                                                ocr, ocr_confirmed, ocr_readings = values[0], True, values
                                                ocr_method = "optimizer"
                                                reg, width_now, whole_now, fraction_now, kind = trial_register
                                                read_state.update(register=reg, integer_width=width_now,
                                                                  whole_boxes=whole_now, fraction_boxes=fraction_now,
                                                                  source=kind)
                                                regular_status = compare_sample(
                                                    sample, ocr, comparison_decimals, integer_digits=integer_digits,
                                                    exact_prefix=exact_partial,
                                                )[0]
                                                break
                                except (OSError, ValueError, Image.DecompressionBombError):
                                    pass
                                optimizer.advance(optimizer_state, done)
                                done_now, total = optimizer.progress(optimizer_state)
                                recovery_log["plan"] = {"trials": trial_log, "done": done_now, "total": total,
                                                        "rounds": optimizer_state.get("rounds", 0),
                                                        "resume": done_now > 0 and done_now < total}
                                ocr_limit = max(ocr_limit, ocr_attempts)
                            if pattern and not ocr_confirmed:
                                register_for_digit = layout[0]
                                polarity = active_rules["polarity"]

                                def read_shifted(box, profile):
                                    return read_digit(register_for_digit, box, lambda picture, digits: read_register(
                                        picture, options["helle_ziffern"] if polarity == "auto" else polarity == "light",
                                        digits, profile=profile, force_polarity=polarity != "auto", deadline=digit_deadline,
                                        isolated_digit=True,
                                    ))

                                recovery, used = recover_single_digit(
                                    layout, pattern, observed, integer_digits, fraction_digits, read_shifted,
                                    budget - ocr_attempts, report_digit, stop_recovery,
                                    lambda candidate: compare_sample(
                                        sample, candidate, comparison_decimals, integer_digits=integer_digits,
                                        exact_prefix=exact_partial,
                                    )[0] in ("match", "ocr_only"),
                                    veto=lambda box, digit: template_veto(
                                        register_for_digit, box, digit, polarity,
                                        options["helle_ziffern"] if polarity == "auto" else polarity == "light"),
                                )
                                ocr_attempts += used
                                ocr_limit = budget
                                if recovery:
                                    ocr, whole, fraction = recovery
                                    ocr_confirmed, ocr_readings = True, [ocr, ocr]
                                    ocr_method = "shifted"
                                    read_state.update(whole_boxes=whole, fraction_boxes=fraction)
                                    shifted_trial = learnable_shift(
                                        local_enabled and bool(custom_boxes) and read_state["captured"] is not None,
                                        geometry_check_key(active_rules, source_key), rotation + rotation_adjustment,
                                        [*whole, *fraction], read_state["register"].size,
                                        meter_prefix(ocr, comparison_decimals, integer_digits))
                                    regular_status = compare_sample(
                                        sample, ocr, comparison_decimals, integer_digits=integer_digits,
                                        exact_prefix=exact_partial,
                                    )[0]
                            if not ocr_confirmed and custom_boxes and not stop_recovery():
                                # Still unclear: move the whole row of frames a little (the camera
                                # image shifts slightly between captures) and read again. Accept only
                                # two agreeing profiles, no cut-off digits and a plausible value.
                                register_now, width_now, whole_now, fraction_now = layout
                                boxes_now = [*whole_now, *fraction_now]
                                if boxes_now:
                                    box_width = boxes_now[0][2] - boxes_now[0][0]
                                    box_height = boxes_now[0][3] - boxes_now[0][1]
                                    shifts = [(0, -max(1, box_height // 8)), (0, max(1, box_height // 8)),
                                              (-max(1, box_width // 10), 0), (max(1, box_width // 10), 0)]
                                    for dx, dy in shifts[:ROW_SHIFT_TRIALS]:
                                        if ocr_attempts + 2 > budget + ROW_SHIFT_READS or stop_recovery():
                                            break
                                        moved = [(left + dx, top + dy, right + dx, bottom + dy)
                                                 for left, top, right, bottom in boxes_now]
                                        if any(box[0] < 0 or box[1] < 0 or box[2] > register_now.width
                                               or box[3] > register_now.height for box in moved):
                                            continue
                                        # The last roller is allowed to be cut (it turns); the others not.
                                        if any(glyph_clipped(register_now, box) for box in moved[:-1]):
                                            continue
                                        moved_whole, moved_fraction = moved[:len(whole_now)], moved[len(whole_now):]
                                        try:
                                            values = [read_visible_digits(
                                                register_now, width_now, moved_whole, moved_fraction,
                                                options["helle_ziffern"], active_rules["polarity"], profile=profile,
                                                whole_digits=integer_digits, fraction_digits=fraction_digits,
                                                prefer_boxes=True, deadline=digit_deadline,
                                            ) for profile in OCR_PROFILES[:2]]
                                        except (OSError, subprocess.SubprocessError):
                                            continue
                                        ocr_attempts += 2
                                        if (values[0] != values[1]
                                                or meter_prefix(values[0], comparison_decimals, integer_digits) is None
                                                or compare_sample(sample, values[0], comparison_decimals,
                                                                  integer_digits=integer_digits,
                                                                  exact_prefix=exact_partial)[0] not in ("match", "ocr_only")):
                                            continue
                                        ocr, ocr_confirmed, ocr_readings = values[0], True, values
                                        ocr_method = "row_shifted"
                                        read_state.update(whole_boxes=moved_whole, fraction_boxes=moved_fraction)
                                        shifted_trial = learnable_shift(
                                            local_enabled and read_state["captured"] is not None,
                                            geometry_check_key(active_rules, source_key), rotation + rotation_adjustment,
                                            moved, register_now.size,
                                            meter_prefix(ocr, comparison_decimals, integer_digits))
                                        regular_status = compare_sample(
                                            sample, ocr, comparison_decimals, integer_digits=integer_digits,
                                            exact_prefix=exact_partial,
                                        )[0]
                                        break
                                ocr_limit = max(ocr_limit, ocr_attempts)
                            recovery_spent = time.monotonic() - recovery_started
                            optimizer.note_read_time(optimizer_state, recovery_spent, ocr_attempts - recovery_reads)
                            recovery_log.update(
                                pattern=pattern or None, reads=ocr_attempts - recovery_reads,
                                seconds=round(recovery_spent, 1), budget=recovery_seconds,
                                read_s=optimizer_state.get("read_s"),
                                result=ocr_method if ocr_method in ("shifted", "row_shifted", "optimizer") else (
                                    "timeout" if time.monotonic() >= digit_deadline else "unclear"))
                        if digit_probe_enabled and not ocr_confirmed:
                            # A moving meter can show different digits on separate photographs.
                            ocr_readings = same_frame
                            counter = source_history.get("consumption")
                            counter = counter if isinstance(counter, dict) else {}
                            # The last confirmed reading rules out impossible whole digits (an 8 read as 6).
                            allowed = plausible_integer_digits(
                                counter.get("anchor_litres"), counter.get("anchor_time"), time.time(),
                                active_rules["max_flow_lph"], integer_digits,
                            )
                            ocr, ocr_confirmed = resolve_ocr_readings(
                                ocr_readings, comparison_decimals, integer_digits, standalone=require_consensus,
                                standalone_composition=True, allowed=allowed,
                            )
                            if allowed and not ocr_confirmed:
                                # The anchor itself may be a misread (20.11.: 10491.4 booked while the
                                # meter showed 10490.6). Readings that agree on a LOWER value must still
                                # reach the misread correction (lower_series) instead of being blanked.
                                plain, plain_confirmed = resolve_ocr_readings(
                                    ocr_readings, comparison_decimals, integer_digits,
                                    standalone=require_consensus, standalone_composition=True,
                                )
                                whole = (int(plain[:integer_digits]) if plain[:integer_digits].isdigit()
                                         and len(plain) >= integer_digits else None)
                                if whole is not None and whole < counter["anchor_litres"] // 1000:
                                    # Whole digits agree on a lower value; unclear trailing decimals are
                                    # handled by the coarser check below as usual.
                                    print(f"Lesung {plain} liegt unter dem gespeicherten Stand – zur Prüfung auf Lesefehler")
                                    ocr, ocr_confirmed = plain, plain_confirmed
                            if ocr_confirmed and ocr not in ocr_readings:
                                ocr_method = "composed"
                            regular_status = compare_sample(
                                sample, ocr, comparison_decimals, ocr_confirmed=ocr_confirmed, integer_digits=integer_digits,
                                exact_prefix=exact_partial,
                            )[0]
                        if local_enabled:
                            required = integer_digits + comparison_decimals
                            rows = [str(value).replace(".", "").replace(",", "")[:required] for value in ocr_readings]
                            weak = uncertain_slots(rows, required) if len(rows) >= 2 else []
                            if comparison_decimals == 3:
                                # Never move the last roller sideways (half digits); it has its own search.
                                weak = [slot for slot in weak if slot != required - 1]
                            if (regular_status not in ("difference", "ocr_unclear") or not 1 <= len(weak) <= 2
                                    or required - len(weak) < 3
                                    or comparison_decimals == 3 and weak == [required - 1]):
                                weak = []
                            local_key = geometry_check_key(active_rules, source_key)
                            issue = updated.setdefault("local_issue", {})
                            stamp = read_state["captured"] or sample_timestamp(sample, zone)
                            if read_state["captured"] is not None and note_local_issue(issue, local_key, stamp, weak):
                                options_iter = list(local_geometry_trials(custom_boxes or [], weak))
                                start = ((issue["count"] - 3) * 2) % len(options_iter)
                                variants = (options_iter[start:] + options_iter[:start])[:2]
                                with Image.open(io.BytesIO(read_state["picture"])) as original:
                                    for adjustment, trial_boxes in variants:
                                        if stop_ocr() or ocr_attempts + 2 > ocr_limit:
                                            break
                                        angle = view_rotation + base_adjustment + adjustment
                                        if not -180 <= angle <= 180:
                                            continue
                                        if adjustment:
                                            left, top, right, bottom = manual_crop
                                            width = min(manual_width, rotated_width(
                                                right - left, bottom - top, angle))
                                        else:
                                            width = manual_width
                                        trial = select_register(
                                            original, None, manual_crop, width, angle,
                                            integer_digits, fraction_digits, digit_boxes=trial_boxes,
                                        )
                                        set_activity("working", "Nachprüfung: Dieselben Ziffern waren wiederholt unklar.",
                                                     completed=ocr_attempts, total=ocr_limit,
                                                     reading=ocr_readings[-1] if ocr_readings else None,
                                                     readings=ocr_readings)
                                        values = [read_layout(trial, profile) for profile in OCR_PROFILES[:2]]
                                        ocr_attempts += len(values)
                                        prefix = meter_prefix(values[0], comparison_decimals, integer_digits)
                                        if prefix is None or prefix != meter_prefix(values[1], comparison_decimals, integer_digits):
                                            continue
                                        digits = str(prefix).zfill(required)
                                        if any(row[index] != digits[index] for index in range(required)
                                               if index not in weak for row in rows):
                                            continue
                                        if compare_sample(sample, values[0], comparison_decimals,
                                                          integer_digits=integer_digits,
                                                          exact_prefix=exact_partial)[0] not in ("match", "ocr_only"):
                                            continue
                                        ocr, ocr_confirmed, ocr_readings = values[0], True, values
                                        ocr_method = None
                                        reg, width, whole, fractions, kind = trial
                                        read_state.update(register=reg, integer_width=width, whole_boxes=whole,
                                                          fraction_boxes=fractions, source=kind)
                                        rotation_adjustment = base_adjustment + adjustment
                                        local_trial = (local_key, [rotation + rotation_adjustment, trial_boxes], prefix)
                                        break
                        if reserve_for_rotation and regular_status in ("difference", "ocr_unclear") and not stop_ocr():
                            with Image.open(io.BytesIO(read_state["picture"])) as original:
                                for delta in INTENSIVE_ROTATIONS:
                                    if stop_ocr() or ocr_attempts + 2 > ocr_limit:
                                        break
                                    adjustment = base_adjustment + delta
                                    if abs(adjustment) > MAX_LEARNED_ROTATION:
                                        continue
                                    try:
                                        tilted = select_tilted_register(
                                            original, manual_crop, manual_width, view_rotation, adjustment,
                                            integer_digits, fraction_digits, detect_raw,
                                        )
                                    except ValueError:
                                        continue
                                    tilted_readings = []

                                    def report_rotation(attempts, _):
                                        set_activity("working", INTENSIVE_ROTATION_STATUS,
                                                     completed=ocr_attempts + attempts, total=ocr_limit,
                                                     reading=(tilted_readings or ocr_readings or [None])[-1])

                                    value, confirmed, attempts = read_with_retries(
                                        lambda profile: read_layout(tilted, profile), sample, comparison_decimals,
                                        max_attempts=2, progress=report_rotation, trace=tilted_readings,
                                        standalone=require_consensus, integer_digits=integer_digits,
                                        stop_before_attempt=stop_ocr,
                                        exact_prefix=exact_partial,
                                    )
                                    ocr_attempts += attempts
                                    if attempts:
                                        rotation_trials += 1
                                    rotated_status, _ = compare_sample(
                                        sample, value, comparison_decimals, ocr_confirmed=confirmed,
                                        integer_digits=integer_digits, exact_prefix=exact_partial,
                                    )
                                    if rotated_status in ("match", "ocr_only"):
                                        ocr, ocr_confirmed = value, confirmed
                                        ocr_readings = tilted_readings
                                        ocr_method = "composed" if ocr not in tilted_readings else None
                                        reg, width, whole, fractions, kind = tilted
                                        read_state.update(register=reg, integer_width=width, whole_boxes=whole,
                                                          fraction_boxes=fractions, source=kind)
                                        rotation_adjustment = adjustment
                                        break
                        # 0.7.24: a confirmed reading whose first digit alone contradicts the last
                        # verified reading is a misread too (a "4" for a "1"); it goes through the
                        # same fill from the anchor, inside the reachable range.
                        first_misread = (not manual and ocr_confirmed and not raw_fallback and ocr_readings
                                         and read_state["captured"] is not None and leading_digit_misread(
                                             ocr_readings, history.get("reflection_anchor"), read_state["captured"],
                                             comparison_decimals, integer_digits, active_rules["max_flow_lph"]))
                        if first_misread:
                            ocr_confirmed = False
                        if (not manual and not ocr_confirmed and not raw_fallback and ocr_readings
                                and not sample.get("reference_is_fallback") and read_state["captured"] is not None):
                            anchor = history.get("reflection_anchor")
                            anchored = anchored_leading_digits(
                                ocr_readings, anchor, read_state["captured"], comparison_decimals,
                                integer_digits, active_rules["max_flow_lph"],
                            )
                            hidden_slots = hidden_reflection_slots(active_rules, active_source)
                            anchor_flow = active_rules["max_flow_lph"]
                            if not anchored and hidden_slots:
                                anchor = newest_anchor(anchor, manual_reading_anchor(active_rules, zone),
                                                       read_state["captured"])
                                # 0.5.17: every confirmed check is a fresh anchor too, so
                                # the hidden digit stays fillable from check to check without asking again.
                                counted_now = history.get("consumption") or {}
                                if (type(counted_now.get("reading_litres")) is int
                                        and type(counted_now.get("timestamp")) in (int, float)):
                                    anchor = newest_anchor(anchor, {"value": counted_now["reading_litres"],
                                                                    "time": counted_now["timestamp"]},
                                                           read_state["captured"])
                                # 0.5.30: the highest booked reading is a lower bound as well; a newer
                                # but lower entry or pending reading must not fill below it.
                                booked = [value for value in (counted_now.get("anchor_litres"),
                                                              counted_now.get("floor_litres")) if type(value) is int]
                                if booked and type(counted_now.get("anchor_time")) in (int, float):
                                    anchor = newest_anchor(anchor, {"value": max(booked),
                                                                    "time": counted_now["anchor_time"]},
                                                           read_state["captured"])
                                # 0.5.10: with the configured maximum flow several values of a hidden
                                # first decimal were always reachable and nothing was ever filled.
                                anchor_flow = hidden_roller_flow(history, active_rules["max_flow_lph"])
                                anchored = anchored_hidden_digits(
                                    ocr_readings, anchor, read_state["captured"], comparison_decimals,
                                    integer_digits, anchor_flow, hidden_slots,
                                )
                                partly_filled = None
                                if not anchored:
                                    # 0.5.11 (seen live: "10511.?3?"): while gas flows the last
                                    # roller is turning as well. Fill the hidden digit with fewer compared
                                    # decimals and leave the turning roller open; the check is then
                                    # confirmed one decimal coarser like any check with a turning roller.
                                    partly_filled = hidden_fill_with_turning_roller(
                                        ocr_readings, anchor, read_state["captured"], comparison_decimals,
                                        integer_digits, anchor_flow, hidden_slots)
                                    if partly_filled:
                                        print(f"Verdeckte Stelle aus eingetragenem/bestätigtem Stand ergänzt, "
                                              f"letzte Rolle dreht: {ocr} -> {partly_filled}")
                                        ocr, ocr_readings = partly_filled, [partly_filled] * len(ocr_readings)
                                        ocr_method = "anchored_hidden"
                                if anchored or partly_filled:
                                    updated.pop("hidden_digit_prompt", None)
                                    updated.pop("hidden_digit_since", None)
                                elif reading_entered_meanwhile(active_rules, get_auto_rules()):
                                    # 0.5.13: the reading was entered while this check
                                    # was already running with the old rules. Do not ask again; the next
                                    # check uses the entry.
                                    updated.pop("hidden_digit_prompt", None)
                                    request_automatic_check()
                                elif not hidden_fill_reachable(anchor, read_state["captured"], hidden_slots,
                                                               integer_digits, comparison_decimals, anchor_flow):
                                    # No verified or entered reading (or one too old to leave a single
                                    # possible value) to fill the hidden digit from: ask for the reading.
                                    asked = history.get("hidden_digit_since") or time.time()
                                    updated["hidden_digit_since"] = asked
                                    # 0.5.17: once a reading was entered, never ask again;
                                    # if the gap since the last confirmed reading is too long, estimate at once.
                                    entered_once = (manual_reading_anchor(active_rules, zone) is not None
                                                    or active_rules.get("hidden_digit_prompt_hidden"))
                                    if entered_once:
                                        asked = time.time() - HIDDEN_ESTIMATE_AFTER
                                        updated.pop("hidden_digit_prompt", None)
                                    else:
                                        updated["hidden_digit_prompt"] = {
                                            "positions": [slot + 1 for slot in hidden_slots], "time": time.time(),
                                            "image_time": read_state["captured"]}
                                    # 0.5.12: do not wait for the entry for ever. After
                                    # five minutes a hidden decimal is estimated (never full cubic metres).
                                    known = [value for value in (
                                        (history.get("consumption") or {}).get("reading_litres"),
                                        (anchor or {}).get("value")) if type(value) is int]
                                    estimate = (estimated_hidden_digits(
                                        ocr_readings, max(known, default=None), comparison_decimals,
                                        integer_digits, hidden_slots)
                                        if time.time() - asked >= HIDDEN_ESTIMATE_AFTER else None)
                                    if estimate:
                                        print(f"Verdeckte Nachkommastelle nach {HIDDEN_ESTIMATE_AFTER // 60} Minuten "
                                              f"ohne Eingabe geschätzt: {ocr} -> {estimate[0]}")
                                        ocr, ocr_readings = estimate[0], [estimate[0]] * len(ocr_readings)
                                        ocr_method = "estimated_hidden"
                                        updated["hidden_digit_estimated"] = {
                                            "positions": [slot + 1 for slot in estimate[1]], "time": time.time()}
                                        ocr_confirmed = "?" not in estimate[0]
                                        # The estimate stands in for the entry: no request while it works.
                                        updated.pop("hidden_digit_prompt", None)
                            if anchored:
                                anchored_readings, filled_positions = anchored
                                value, confirmed = resolve_ocr_readings(
                                    anchored_readings, comparison_decimals, integer_digits,
                                    standalone=require_consensus, standalone_composition=True,
                                )
                                if confirmed and within_anchor_bounds(
                                        value, anchor, read_state["captured"], comparison_decimals,
                                        integer_digits, anchor_flow):
                                    print(f"Führende Stelle(n) {', '.join(str(p + 1) for p in filled_positions)} "
                                          f"aus bestätigtem Stand ergänzt: {ocr} -> {value}")
                                    ocr, ocr_confirmed, ocr_readings = value, True, anchored_readings
                                    ocr_method = ("anchored_hidden" if hidden_slots and set(filled_positions) <= set(hidden_slots)
                                                  else "anchored")
                            flow_limit = learned_flow_limit(history, active_rules["max_flow_lph"])
                            slow_anchor = history.get("reflection_anchor")
                            slow = (None if ocr_confirmed else slow_roller_digit(
                                ocr_readings, slow_anchor, read_state["captured"], comparison_decimals,
                                integer_digits, flow_limit))
                            if slow:
                                slow_readings, _ = slow
                                value, confirmed = resolve_ocr_readings(
                                    slow_readings, comparison_decimals, integer_digits,
                                    standalone=require_consensus, standalone_composition=True,
                                )
                                if confirmed and within_anchor_bounds(
                                        value, slow_anchor, read_state["captured"], comparison_decimals,
                                        integer_digits, flow_limit):
                                    print(f"Erste Nachkommastelle aus bestätigtem Stand und Durchfluss "
                                          f"(≤ {flow_limit} l/h) ergänzt: {ocr} -> {value}")
                                    ocr, ocr_confirmed, ocr_readings = value, True, slow_readings
                                    ocr_method = "slow_roller"
                            # 0.5.19, shadow mode only: how well unclear decimals could be estimated from
                            # the last confirmed reading and the flow. Nothing is changed or published.
                            # 0.5.36: only with experimental functions on, logged at the end of the check
                            # in the shadow log beside what the check itself found.
                            if shadow_log.enabled(active_rules, "decimal_estimate") and not ocr_confirmed and not hidden_slots:
                                counted_now = history.get("consumption") or {}
                                if (type(counted_now.get("reading_litres")) is int
                                        and type(counted_now.get("timestamp")) in (int, float)):
                                    shadow = shadow_decimal_estimate(
                                        ocr_readings, {"value": counted_now["reading_litres"],
                                                       "time": counted_now["timestamp"]},
                                        read_state["captured"], comparison_decimals, integer_digits,
                                        hidden_roller_flow(history, active_rules["max_flow_lph"]))
                                    if shadow:
                                        decimal_shadow = {"read": ocr, **shadow}
                        register = read_state["register"]
                        integer_width = read_state["integer_width"]
                        whole_boxes = read_state["whole_boxes"]
                        fraction_boxes = read_state["fraction_boxes"]
                        source = read_state["source"]
                        picture = read_state["picture"]
                        captured = read_state["captured"]
                        image_id = read_state["image_id"]
                        image_time = captured if captured is not None else sample_timestamp(sample, zone)
                    except (OSError, ValueError, subprocess.SubprocessError) as error:
                        print(f"OCR-Bildprüfung fehlgeschlagen: {error}")
                        ocr_error = ("Ausschnitt ungültig. Koordinaten prüfen." if isinstance(error, ValueError)
                                     else "OCR fehlgeschlagen. Ziffernbereich prüfen.")
                        register, ocr, source = frame, None, "unavailable"
                        ocr_confirmed, ocr_attempts = True, 0
                    roller_note = None
                    if not manual and ocr and not ocr_error and active_rules.get("meter_kind") == "water":
                        read_rollers = ocr
                        try:
                            ocr, roller_note = rollers_by_pointers(history, picture, active_rules, ocr, captured,
                                                                   rotation_adjustment)
                        except Exception as error:  # the check of the rollers must never stop a check
                            print(f"Rollen konnten nicht mit den Zeigern geprüft werden: {type(error).__name__}")
                        if roller_note:
                            print(roller_note)
                            if "?" in ocr:
                                ocr_confirmed = False
                            elif "?" in read_rollers:
                                # 0.7.29: the unreadable roller follows from the pointers.
                                ocr_confirmed, ocr_method = True, "pointer_filled"
                    if not manual:
                        reading_status, _ = compare_sample(sample, ocr, decimals, ocr_confirmed=ocr_confirmed,
                                                           integer_digits=integer_digits, exact_prefix=stationary_partial)
                        reduced_precision = False
                        reduced_by = 0
                        coarse_held = False
                        drop = (unclear_trailing_decimals(ocr, decimals, integer_digits)
                                if reading_status == "ocr_unclear" and decimals > 0 and not ocr_error else 0)
                        if drop:
                            # The last one or two compared rollers are unreadable (typically turning
                            # while gas flows): accept this one check that much coarser instead of
                            # failing. The truncated value is a safe lower bound for booking.
                            coarse, coarse_confirmed = resolve_ocr_readings(
                                ocr_readings or [ocr, ocr], decimals - drop, integer_digits,
                                standalone=require_consensus, standalone_composition=True,
                            )
                            coarse_status, _ = compare_sample(sample, ocr, decimals - drop, ocr_confirmed=coarse_confirmed,
                                                              integer_digits=integer_digits, exact_prefix=True)
                            if coarse_confirmed and coarse_status in ("match", "ocr_only"):
                                print(f"Hintere {drop} Stelle(n) unklar ({ocr}), prüfe diesmal mit "
                                      f"{decimals - drop} Nachkommastelle(n)")
                                decimals -= drop
                                reduced_by = drop
                                reading_status, ocr_confirmed, reduced_precision = coarse_status, True, True
                        accept_reference = (
                            decimals == 3 and reading_status in ("difference", "ocr_unclear")
                            and last_digit_can_pass(updated, precision_mode)
                            and differs_only_at_last_digit(sample, ocr, ocr_readings, integer_digits)
                        )
                        if (reading_status == "match" or accept_reference
                                or ((standalone or raw_fallback) and reading_status == "ocr_only")):
                            for allow_lower in (False, True):
                                try:
                                    if standalone:
                                        # Plausibility against the last *confirmed* value lives in
                                        # accumulate_consumption; an unconfirmed misread must not block.
                                        shown_ocr = (cautious_coarse_reading(ocr, ocr_readings, decimals,
                                                                             integer_digits)
                                                     if reduced_precision else ocr)
                                        shown_lowered = shown_ocr != ocr
                                        new_standalone = standalone_reading(
                                            standalone_source, sample, shown_ocr, decimals, None, integer_digits,
                                        )
                                    # 0.5.49: a reading without a reference must be reachable from the last
                                    # confirmed one within the flow this meter really reaches.
                                    jump_limit = active_rules["max_flow_lph"]
                                    if (reading_status == "ocr_only" and not accept_reference and not allow_lower
                                            and not manual):
                                        jump_limit = jump_flow_limit(history, active_rules["max_flow_lph"])
                                        if jump_limit < active_rules["max_flow_lph"] and not jump_within_flow(
                                                ocr, history.get("reflection_anchor"), captured,
                                                decimals, integer_digits, jump_limit):
                                            debug_log.record(kind="jump_rejected", ocr=ocr, limit_lph=jump_limit,
                                                             anchor=history.get("reflection_anchor"))
                                            raise ImplausibleReading(JUMP_FLOW_NOTICE)
                                    previous_consumption = history.get("consumption", {})
                                    if not previous_consumption and active_rules["fallback_value"]:
                                        fallback_prefix = meter_prefix(active_rules["fallback_value"], decimals,
                                                                       integer_digits)
                                        fallback_time = active_rules["fallback_time"]
                                        if fallback_prefix is None or not fallback_time:
                                            raise ImplausibleReading("Fallback-Wert passt nicht zur Zähleranzeige.")
                                        fallback_stamp = datetime.fromisoformat(fallback_time).replace(tzinfo=zone).timestamp()
                                        fallback_step = 10 ** (3 - decimals)
                                        fallback_litres = fallback_prefix * fallback_step
                                        previous_consumption = {
                                            "source": source_key, "timestamp": fallback_stamp,
                                            "reading_litres": fallback_litres, "anchor_litres": fallback_litres,
                                            "step_litres": fallback_step, "total_litres": 0,
                                        }
                                    setup_reference = standalone_calibration_reference(
                                        active_rules, active_source, source_key, captured, previous_consumption,
                                    ) if standalone else None
                                    if setup_reference and setup_reference.get("image_id") == image_id:
                                        setup_reference = None
                                    if setup_reference:
                                        setup_counter = setup_reference["counter"]
                                        accumulate_consumption(
                                            setup_counter, source_key, captured, ocr, decimals,
                                            active_rules["max_flow_lph"], integer_digits,
                                        )
                                        if previous_consumption.get("source") != source_key:
                                            if history.get("statistics_preserved_after_reset"):
                                                # A new image source establishes a fresh meter-reading baseline,
                                                # but must not reset the preserved cumulative consumption total.
                                                setup_counter["total_litres"] = previous_consumption.get("total_litres", 0)
                                            previous_consumption = setup_counter
                                    new_consumption = accumulate_consumption(
                                        previous_consumption, source_key, captured,
                                        sample["actual_value"] if accept_reference else ocr, decimals,
                                        jump_limit, integer_digits, allow_lower=allow_lower,
                                        confirmed=reading_status == "match" or accept_reference,
                                    )
                                    if setup_reference:
                                        standalone_reference = setup_reference
                                        updated.pop("standalone_candidate", None)
                                    elif standalone and reduced_precision:
                                        # 0.7.41: a reading confirmed with fewer decimals is neither shown
                                        # nor booked. A misread in exactly the compared roller would pass
                                        # such a check; only a complete check commits the reading. The
                                        # waiting first image stays for the next complete check.
                                        print(f"Verkürzt bestätigter Stand {ocr} wird erst nach einer "
                                              f"vollständigen Prüfung übernommen")
                                        debug_log.record(kind="coarse_held", ocr=ocr, decimals=decimals)
                                        coarse_held = True
                                        new_standalone = new_consumption = None
                                    elif standalone:
                                        candidate = updated.get("standalone_candidate")
                                        if (candidate and candidate.get("crop") == (rotation_key or custom_boxes)
                                                and candidate.get("image_id") not in (None, image_id)
                                                and 0 < captured - candidate["counter"]["timestamp"] <= FRESH_SAMPLE_AGE):
                                            accumulate_consumption(
                                                candidate["counter"], source_key, captured, ocr, decimals,
                                                active_rules["max_flow_lph"], integer_digits, allow_lower=allow_lower,
                                                require_consistent=True,
                                            )
                                            standalone_reference = candidate
                                            updated.pop("standalone_candidate", None)
                                        else:
                                            updated["standalone_candidate"] = {
                                                "counter": new_consumption, "reading": ocr, "crop": rotation_key or custom_boxes,
                                                "rotation_adjustment": rotation_adjustment, "image_id": image_id,
                                            }
                                            new_standalone = new_consumption = None
                                except ImplausibleReading as error:
                                    if (str(error) == LOWER_READING and not allow_lower and not raw_fallback
                                            and not accept_reference and captured is not None
                                            and plausible_lower_drop(history.get("consumption"), captured, ocr,
                                                                     decimals, active_rules["max_flow_lph"],
                                                                     integer_digits)):
                                        lower_series, lower_confirmed = track_lower_series(
                                            history.get("lower_series"), captured, ocr, decimals,
                                            active_rules["max_flow_lph"], integer_digits,
                                        )
                                        updated["lower_series"] = lower_series
                                        if lower_confirmed:
                                            print(f"Lesefehler-Korrektur: {len(lower_series)} stimmige niedrigere "
                                                  f"Ablesungen, übernehme {ocr}")
                                            debug_log.record(kind="correction", ocr=ocr, lower_series=len(lower_series))
                                            continue
                                        error = ImplausibleReading(LOWER_PENDING)
                                    ocr_confirmed = False
                                    rejected = standalone and updated.pop("standalone_candidate", None)
                                    validation_detail = (f"{STANDALONE_REJECTED_NOTICE} {error}" if rejected else str(error))
                                    new_standalone = new_consumption = None
                                else:
                                    if allow_lower:
                                        lower_recovered = True
                                        try:
                                            if take_back_roller_jump(updated, new_consumption, picture, active_rules,
                                                                     rotation_adjustment):
                                                roller_note = ROLLER_JUMP_TAKEN_BACK
                                        except Exception as error:  # never stop a check
                                            print(f"Rollen-Sprung nicht zurückgenommen: {type(error).__name__}")
                                    if new_consumption is not None:
                                        # Only a committed reading ends the series; with
                                        # standalone checks the second image commits.
                                        updated.pop("lower_series", None)
                                break
                        jpeg, size = transfer_jpeg(register)
                if sample.get("reference_is_fallback"):
                    validation_detail = fallback_detail(
                        sample, image_time, ocr, ocr_readings, history.get("consumption", {}),
                        source_key, active_rules["max_flow_lph"], integer_digits,
                    )
                if not manual and ocr_attempts and source != "unavailable":
                    try:
                        preview = draw_test_preview(
                            register, integer_width, whole_boxes, fraction_boxes, ocr,
                            integer_digits, fraction_digits, readings=ocr_readings,
                            composed=bool(ocr_readings and ocr not in ocr_readings),
                            filled_slots=(hidden_reflection_slots(active_rules, active_source)
                                          if ocr_method in ("anchored_hidden", "estimated_hidden") else ()),
                            quiet_slots=(range(integer_digits + decimals, integer_digits + fraction_digits)
                                         if locals().get("ocr_confirmed") else ()),
                        )
                        with io.BytesIO() as buffer:
                            preview.save(buffer, "JPEG", quality=88, optimize=True)
                            atomic_write(AUTOMATIC_PREVIEW, buffer.getvalue(), 0o600)
                            automatic_preview_ready = True
                        field = digit_field(preview, [*whole_boxes, *fraction_boxes])
                        if field is not None:
                            with io.BytesIO() as buffer:
                                field.save(buffer, "JPEG", quality=88, optimize=True)
                                atomic_write(DIGIT_FIELD_IMAGE, buffer.getvalue(), 0o644)
                        # 0.5.12: plain cut-out of the counter, without frames,
                        # shown below the request to enter the meter reading.
                        with io.BytesIO() as buffer:
                            register.convert("RGB").save(buffer, "JPEG", quality=90)
                            atomic_write(HISTORY.with_name("ocr-zaehlwerk.jpg"), buffer.getvalue(), 0o600)
                        if active_rules.get("experiments_enabled"):
                            # Plain digit strip (window only, no labels) for /testbild-streifen.
                            with io.BytesIO() as buffer:
                                register.convert("RGB").save(buffer, "PNG")
                                atomic_write(HISTORY.with_name("ocr-ziffernstreifen.png"), buffer.getvalue(), 0o600)
                    except (OSError, ValueError) as error:
                        print(f"Automatische OCR-Vorschau konnte nicht erstellt werden: {error}")
                if source == "manual":
                    unclear_detail = RAW_ROW_UNCLEAR if detect_raw else MANUAL_ROW_UNCLEAR
                    shown = str(ocr or "").replace(".", "")[:integer_digits + max(0, decimals)]
                    if not detect_raw and shown and shown.count("?") <= 3 and sum(ch.isdigit() for ch in shown) >= 4:
                        unclear_detail = PARTLY_UNCLEAR
                else:
                    unclear_detail = None
                if manual:
                    already_checked = (image_time == history.get("last_epoch")
                                       or image_time in history.get("confirmations", ()))
                    status, detail = compare_sample(sample, ocr, manual_options["decimals"],
                                                    ocr_confirmed=ocr_confirmed,
                                                    integer_digits=integer_digits)
                    if ocr_error:
                        detail = ocr_error
                    elif validation_detail:
                        detail = validation_detail
                    elif (manual_options["decimals"] == 3 and captured is not None
                          and status in ("difference", "ocr_unclear")
                          and differs_only_at_last_digit(sample, ocr, ocr_readings, integer_digits)):
                        detail = LAST_DIGIT_NOTICE
                        if ocr_attempts >= LAST_DIGIT_RETRIES:
                            status, detail = "match_with_warning", LAST_DIGIT_PASS
                    elif status == "match" and not manual_reference:
                        precise = common_exact_precision(
                            ocr, sample.get("reference", sample.get("actual_value")),
                            fraction_digits, integer_digits,
                        )
                        if precise is not None and precise > manual_options["decimals"]:
                            detail = (f"Bestätigt: Zählerstand und Referenzwert stimmen bis einschließlich "
                                      f"der {precise}. Nachkommastelle überein.")
                    elif status == "ocr_unclear":
                        detail = unclear_detail or explain_uncertain_positions(
                            ocr_readings, manual_options["decimals"], integer_digits)
                    if (ocr_attempts == len(ocr_readings) and ocr not in ocr_readings
                            and status in ("match", "ocr_only")):
                        detail = "Ziffern aus mehreren OCR-Versuchen zusammengesetzt. " + detail
                    if raw_fallback and status in ("match", "ocr_only"):
                        detail = SLFORK_RAW_SUCCESS + " " + detail
                    if status in SUCCESSFUL_CHECKS and not ocr_error and not validation_detail:
                        updated["next_check_at"] = datetime.now(zone).timestamp() + (
                            interval_minutes * 60
                        )
                    if not raw_fallback and manual_confirms_failed_auto(
                            history, sample, ocr, status=status, uploaded_image=manual_upload,
                            image_time=image_time,
                            reference_time=sample.get("reference_time"), source_key=source_key,
                            manual_decimals=manual_options["decimals"], auto_decimals=decimals,
                            ocr_confirmed=ocr_confirmed, integer_digits=integer_digits,
                            reference_overridden=bool(manual_reference)):
                        updated["check_status"] = "match"
                        updated["status"] = "match"
                        updated["check_detail"] = detail
                        updated["failure_since"] = None
                        updated.pop("failure_attempts", None)
                        updated.pop("retry_suppressed", None)
                        updated.pop("capture_failure_since", None)
                        updated["next_check_at"] = datetime.now(zone).timestamp() + interval_minutes * 60
                    preview_available = False
                    if ocr_attempts and source != "unavailable":
                        try:
                            preview = draw_test_preview(
                                register, integer_width, whole_boxes, fraction_boxes, ocr,
                                integer_digits, fraction_digits, readings=ocr_readings,
                                composed=bool(ocr_readings and ocr not in ocr_readings),
                            )
                            with io.BytesIO() as buffer:
                                preview.save(buffer, "JPEG", quality=88, optimize=True)
                                atomic_write(TEST_IMAGE, buffer.getvalue(), 0o600)
                            preview_available = True
                        except (OSError, ValueError) as error:
                            print(f"OCR-Testvorschau konnte nicht erstellt werden: {error}")
                    manual_result = {
                        "preview": preview_available,
                        "readings": ocr_readings,
                        "status": status,
                        "ocr_attempts": ocr_attempts,
                        "ocr": ocr,
                        "reference": sample.get("reference", sample["actual_value"]),
                        "reference_time": sample.get("reference_time"),
                        "reference_is_fallback": sample.get("reference_is_fallback", False),
                        "detail": detail,
                        "image_time": image_time,
                        "already_checked": already_checked,
                        "outside_window": captured is None,
                        "can_apply_crop": (manual_options["crop_mode"] == "manual"
                                           and ocr_attempts > 0 and preview_available),
                    }
                elif record_sample(updated, sample, ocr, zone, datetime.now(zone), decimals,
                                   ocr_confirmed=ocr_confirmed, integer_digits=integer_digits,
                                   readings=ocr_readings if not validation_detail else (),
                                   precision_mode=precision_mode, exact_prefix=stationary_partial):
                    atomic_write(DESTINATION, picture, 0o644)
                    if not automatic_preview_ready:
                        AUTOMATIC_PREVIEW.unlink(missing_ok=True)
                    outcome = updated["status"]
                    updated["ocr_candidates"] = ocr_candidates
                    updated["ocr_method"] = ocr_method if automatic_preview_ready else None
                    # 0.5.15: digits filled in (not read) are marked in the big meter reading.
                    updated["filled_slots"] = (hidden_reflection_slots(active_rules, active_source)
                                               if ocr_method in ("anchored_hidden", "estimated_hidden") else [])
                    if standalone and outcome == "ocr_only":
                        if standalone_reference is None:
                            outcome = updated["status"] = STANDALONE_PENDING
                            updated["check_detail"] = (COARSE_HELD_NOTICE if locals().get("coarse_held")
                                                       else STANDALONE_PENDING_NOTICE)
                        else:
                            updated["check_detail"] = STANDALONE_VERIFIED_NOTICE
                    if new_consumption is not None and not raw_fallback:
                        updated["consumption"] = new_consumption
                        updated["consumption_statistics"] = record_consumption_sample(
                            history.get("consumption_statistics", {}), setup_source_id(active_source), new_consumption,
                            preserve_on_source_change=bool(history.get("statistics_preserved_after_reset")),
                        )
                        updated.pop("statistics_preserved_after_reset", None)
                    if raw_fallback and outcome == "ocr_only":
                        updated["source_connection_detail"] = SLFORK_RAW_SUCCESS
                    if new_standalone is not None:
                        shown_next = next_standalone(history, new_standalone, lower_recovered)
                        if shown_next is None and locals().get("shown_lowered"):
                            # 0.7.27: the cautious value of a coarser check lies below the shown
                            # reading; that one simply stays. 0.7.28: where the check confirmed
                            # it, its time of the last successful picture moves on as before.
                            confirmed_shown = confirmed_by_coarse(history.get("standalone_reading"),
                                                                  new_standalone, ocr)
                            if confirmed_shown is not None:
                                updated["standalone_reading"] = confirmed_shown
                        elif shown_next is None:
                            print(f"Angezeigter Zählerstand bleibt: {new_standalone['reading']} liegt unter dem "
                                  f"bisher angezeigten Stand (kein bestätigter Lesefehler)")
                            debug_log.record(kind="standalone_kept", ocr=new_standalone["reading"],
                                             method=ocr_method)
                        else:
                            updated["standalone_reading"] = shown_next
                    if lower_recovered and new_consumption is not None and outcome in SUCCESSFUL_CHECKS:
                        updated["check_detail"] = LOWER_RECOVERED
                    if (locals().get("reduced_precision") and outcome in SUCCESSFUL_CHECKS
                            and not validation_detail and not lower_recovered):
                        updated["check_detail"] = (REDUCED_PRECISION2_NOTICE if locals().get("reduced_by") == 2
                                                   else REDUCED_PRECISION_NOTICE)
                    if ocr_method == "estimated_hidden" and outcome in SUCCESSFUL_CHECKS and not validation_detail:
                        updated["check_detail"] = HIDDEN_ESTIMATE_NOTICE
                    elif ocr_method == "anchored_hidden" and outcome in SUCCESSFUL_CHECKS and not validation_detail:
                        # B6: a passed check reads as passed; the limits are only a remark.
                        updated["check_detail"] = (HIDDEN_FILLED_TURNING_NOTICE if locals().get("reduced_precision")
                                                   else HIDDEN_FILLED_NOTICE)
                    updated["ocr_readings"] = ocr_readings if outcome == "ocr_unclear" else []
                    if outcome == "ocr_unclear" and updated["check_detail"] != LAST_DIGIT_NOTICE:
                        if not validation_detail and not ocr_error and only_last_compared_unclear(
                                ocr, comparison_decimals if "comparison_decimals" in locals() else decimals,
                                integer_digits):
                            unclear_detail = MOVING_DIGIT_NOTICE
                        elif (not validation_detail and not ocr_error and last_two_compared_unclear(
                                ocr, comparison_decimals if "comparison_decimals" in locals() else decimals,
                                integer_digits)):
                            unclear_detail = MOVING_DIGITS_NOTICE
                        updated["check_detail"] = (validation_detail or ocr_error or unclear_detail
                                                   or explain_uncertain_positions(ocr_readings, decimals, integer_digits))
                    elif validation_detail:
                        updated["check_detail"] = validation_detail
                    if ((locals().get("reduced_precision") and locals().get("reduced_by") == 1
                            and (outcome in SUCCESSFUL_CHECKS or locals().get("coarse_held")))
                            or updated.get("check_detail") == MOVING_DIGIT_NOTICE):
                        streak = updated.get("last_position_unclear_streak", 0)
                        # A turning roller says nothing about its frame (0.5.50).
                        streak = 0 if turning_roller else (streak if type(streak) is int else 0) + 1
                        updated["last_position_unclear_streak"] = streak
                        if streak >= FRAME_OFF_STREAK and not validation_detail and not lower_recovered:
                            relocatable = active_rules["decimals"] == 3 and active_rules["fraction_digits"] == 3
                            updated["check_detail"] = FRAME_OFF_NOTICE if relocatable else FRAME_OFF_WAIT_NOTICE
                            if relocatable:
                                updated["last_digit_relocate_due"] = True
                    elif outcome in SUCCESSFUL_CHECKS:
                        updated.pop("last_position_unclear_streak", None)
                    if outcome == "match":
                        if ocr_attempts == len(ocr_readings) and ocr not in ocr_readings:
                            updated["check_detail"] = "Ziffern aus mehreren OCR-Versuchen zusammengesetzt."
                        atomic_write(GOOD_IMAGE, picture, 0o644)
                        if mode == "slfork":
                            updated["last_slfork_match"] = {"reading": sample["actual_value"], "time": image_time}
                    if new_standalone is not None and outcome in SUCCESSFUL_CHECKS:
                        pulse_note = pulse_check(updated, new_standalone, token, image_time,
                                                 kind=get_auto_rules().get("meter_kind", "gas"))
                        if pulse_note:
                            updated["check_detail"] = " ".join(
                                part for part in (updated.get("check_detail"), pulse_note) if part)
                    if locals().get("roller_note") and outcome in SUCCESSFUL_CHECKS:
                        updated["check_detail"] = " ".join(
                            part for part in (updated.get("check_detail"), roller_note) if part)
                    if outcome in SUCCESSFUL_CHECKS and active_rules.get("meter_kind") == "water":
                        try:
                            pointer_note = pointer_reading(updated, picture, active_rules, ocr, token, image_time,
                                                           rotation_adjustment=rotation_adjustment)
                        except Exception as error:  # the new reader must never stop a check
                            pointer_note = ""
                            print(f"Zeiger konnten nicht gelesen werden: {type(error).__name__}")
                        if pointer_note:
                            updated["check_detail"] = " ".join(
                                part for part in (updated.get("check_detail"), pointer_note) if part)
                    data = {**sample, "crop_source": source, "ocr_attempts": ocr_attempts}
                    updated["ocr_rotation_adjustment"] = rotation_adjustment
                    if (not optimization_paused and not stationary_partial and not local_enabled
                            and rotation_key is not None and not raw_fallback
                            and (outcome == "match" or standalone_reference is not None and outcome == "ocr_only")):
                        updated["learned_rotation"] = {"crop": rotation_key, "adjustment": rotation_adjustment}
                    if rotation_adjustment:
                        data["ocr_rotation_adjustment"] = rotation_adjustment
                    manual_anchor = None
                    if active_rules["reflection_estimate_enabled"] and active_rules["fallback_value"]:
                        prefix = meter_prefix(active_rules["fallback_value"], decimals, integer_digits)
                        if prefix is not None and active_rules["fallback_time"]:
                            manual_anchor = {
                                "time": timestamp_epoch(active_rules["fallback_time"], zone),
                                "value": prefix * 10 ** (3 - decimals),
                            }
                    if (outcome == "ocr_only" and standalone_reference is not None
                            and type(image_time) in (int, float)):
                        # A reading confirmed with a second image counts as a confirmed comparison.
                        updated["last_match_at"] = image_time
                    track_reflection(
                        updated, ocr, ocr_readings, image_time,
                        verified=outcome == "match" or standalone_reference is not None and outcome == "ocr_only",
                        unclear=outcome == "ocr_unclear" and not validation_detail and not ocr_error,
                        decimals=decimals, integer_digits=integer_digits, max_flow_lph=active_rules["max_flow_lph"],
                        enabled=active_rules["reflection_estimate_enabled"], manual_anchor=manual_anchor,
                    )
                    setup_source = setup_source_id(active_source)
                    if (active_rules["reflection_estimate_enabled"] and mode != "slfork" and not raw_fallback
                            and outcome == "ocr_unclear" and not validation_detail and not ocr_error):
                        pattern = single_missing_digit(ocr, ocr_readings, decimals, integer_digits)
                        if pattern:
                            reflection_recheck = (setup_source, pattern, ocr, image_time,
                                                  integer_digits, fraction_digits)
                    if outcome in SUCCESSFUL_CHECKS or not active_rules["reflection_estimate_enabled"]:
                        updated.pop("reflection_rechecks", None)
                    verified = outcome == "match" or standalone_reference is not None and outcome == "ocr_only"
                    exhausted_ocr = (outcome in ("ocr_unclear", "difference") and not validation_detail
                                     and not ocr_error and ocr_attempts > 0 and not raw_fallback
                                     and ((outcome == "ocr_unclear" and not ocr_confirmed)
                                          or failed_angle_requires_fresh_image(rotation_trials, outcome)))
                    if (verified and not raw_fallback and not stabilizing_until
                            and active_rules.get("setup_pending_source") == setup_source):
                        whole, _, fraction = ocr.replace(",", ".").partition(".")
                        reading = f"{whole}.{fraction[:decimals]}" if decimals else whole
                        with settings_lock:
                            if get_auto_rules() == active_rules and get_source()[0] == active_source:
                                try:
                                    started = active_rules.get("setup_pending_started")
                                    finished = now.timestamp()
                                    duration = (round(finished - started) if type(started) in (int, float)
                                                and 0 < started <= finished else None)
                                    metrics = active_rules.get("setup_pending_metrics")
                                    if not isinstance(metrics, dict):
                                        metrics = {}
                                    save_auto_rules({
                                        **active_rules,
                                        "setup_completed": {
                                            "source": setup_source, "time": finished, "duration_seconds": duration,
                                            "frames_tested": metrics.get("frames_tested"),
                                            "images_checked": metrics.get("images_checked"),
                                        },
                                        "setup_pending_source": None, "setup_pending_started": None,
                                        "setup_pending_metrics": None,
                                        "calibration_reference": {
                                            "reading": reading, "time": image_time, "precision": decimals,
                                            "source": setup_source, "integer_digits": integer_digits,
                                            "image_id": image_id,
                                        },
                                    }, request_check=False)
                                except OSError:
                                    print("Abschluss der Einrichtung konnte nicht gespeichert werden.")
                                else:
                                    setup_finished_in_check = True
                                    stabilizing_until, _ = setup_deadlines(get_auto_rules(), active_source)
                                    interval_minutes = power_saving_interval(stabilization_interval(
                                        interval_minutes, stabilizing_until, now.timestamp()), active_rules)
                                    optimization_paused = True
                    # A frame that reads a value confirmed by a second picture is the starting point
                    # for any later setup (also when the setup wizard is run again).
                    if ((verified or outcome == "ocr_only") and not stationary_partial and source == "manual"
                            and active_rules["crop_mode"] == "manual" and not raw_fallback):
                        with settings_lock:
                            if get_auto_rules() == active_rules and get_source()[0] == active_source:
                                remember_known_good_layout(active_rules, active_source,
                                                           geometry_layout(active_rules, active_rules))
                        try:
                            # 0.4.0: learn this meter's digit shapes from cells both profiles agreed on.
                            library_learned = learn_confirmed_digits(
                                read_state["register"], [*read_state["whole_boxes"], *read_state["fraction_boxes"]],
                                ocr_readings or [], ocr,
                                options["helle_ziffern"] if active_rules["polarity"] == "auto"
                                else active_rules["polarity"] == "light",
                                skip_last=fraction_digits == 3)
                        except (OSError, ValueError, KeyError, TypeError, NameError):
                            library_learned = 0
                    if (adaptive and not optimization_paused and outcome in ("match", "ocr_only") and not raw_fallback
                            and not locals().get("reduced_precision") and decimals == fraction_digits):
                        # Learn the flow from the ESP value or, for camera sources, from the reading
                        # confirmed with a second image. Coarser partial checks are not used.
                        flow = updated.setdefault("adaptive_flow", {})
                        reference_value = sample.get("actual_value") if outcome == "match" else ocr
                        if (reference_value is not None and compare_sample(
                                sample, reference_value, fraction_digits, integer_digits=integer_digits)[0] in ("match", "ocr_only")):
                            observe_flow(flow, source_key, image_time, reference_value, fraction_digits,
                                         integer_digits, now.month, active_rules["max_flow_lph"])
                        interval_minutes = suggested_interval(
                            automatic_interval_minutes(active_rules["interval_minutes"], mode), flow, source_key, now.month,
                        )
                        interval_minutes = power_saving_interval(
                            hidden_roller_cadence(interval_minutes, active_rules, active_source, updated), active_rules)
                    local_backup = updated.get("local_geometry_backup", {})
                    if (not optimization_paused and not frames_fixed and (active_rules["fine_alignment_enabled"] or local_backup.get("optimizer"))
                            and local_backup.get("revision") == active_rules["crop_revision"]
                            and local_backup.get("source") == source_key and not raw_fallback):
                        if verified and local_trial is None:
                            local_backup["failures"] = 0
                        elif outcome in ("ocr_unclear", "difference") and not validation_detail and not ocr_error:
                            local_backup["failures"] = local_backup.get("failures", 0) + 1
                            if local_backup["failures"] >= 2:
                                fine_rotation = local_backup["rotation"]
                                fine_update = local_backup["digit_boxes"]
                                restoring_local = True
                                if local_backup.get("optimizer"):
                                    debug_log.record(kind="optimize_rollback", rotation=local_backup["rotation"],
                                                     reason="zwei Fehlprüfungen nach der Übernahme")
                    optimizer_state = updated.get("optimizer")
                    winner = (optimizer.best_trial(optimizer_state) if isinstance(optimizer_state, dict)
                              and optimizer_state.get("key") == geometry_check_key(active_rules, source_key) else None)
                    if (winner and fine_update is None and not optimization_paused and not frames_fixed and not raw_fallback
                            and active_rules.get("digit_boxes") and active_rules["crop_mode"] == "manual"):
                        geometry = optimizer.trial_geometry(
                            winner, active_rules["rotation"], active_rules["digit_boxes"],
                            optimizer_state.get("height") or 1000, integer_digits)
                        if geometry is not None:
                            fine_rotation, fine_update = geometry
                            optimizer_saved = True
                            debug_log.record(kind="optimize_saved", trial=winner, reason=optimizer.describe(winner),
                                             stats=optimizer_state["stats"].get(winner),
                                             old={"rotation": active_rules["rotation"],
                                                  "digit_boxes": active_rules["digit_boxes"]},
                                             new={"rotation": fine_rotation, "digit_boxes": fine_update})
                            updated["optimizer"] = {"read_s": optimizer_state.get("read_s")}
                    if local_trial is None and shifted_trial is not None:
                        # A frame shift that rescued this check is learned under the same rules as the
                        # local fine alignment: three fresh images, two meter readings, rollback on errors.
                        local_trial = shifted_trial
                    if (not optimization_paused and not frames_fixed and not raw_fallback and local_trial is not None and verified
                            and fine_update is None):
                        trial_key, geometry, prefix = local_trial
                        learning = updated.setdefault("local_improvement", {})
                        if note_local_improvement(learning, trial_key, image_time, geometry, prefix):
                            fine_rotation, fine_update = geometry
                    elif (fine_update is None and not optimization_paused
                          and active_rules["fine_alignment_enabled"] and not raw_fallback):
                        learning = updated.setdefault("fine_alignment", {})
                        key = [source_key, active_rules["crop"], active_rules["rotation"], active_rules["width"],
                               integer_digits, fraction_digits, active_rules["polarity"]]
                        failed = outcome in ("ocr_unclear", "difference")
                        if failed or verified:
                            fine_update = alignment_rollback(learning, key, active_rules["digit_boxes"], failed)
                    if not raw_fallback and not optimization_paused:
                        geometry_key = geometry_check_key(active_rules, source_key)
                        recovery = updated.setdefault("geometry_recovery", {})
                        geometry_warning = observe_geometry_failures(
                            recovery, geometry_key, image_time, outcome,
                            reading_problem=(not validation_detail and not ocr_error and ocr_attempts > 0
                                             and not updated.get("last_digit_failures")),
                        )
                        recover_geometry = geometry_warning and active_rules["self_repair_enabled"] and fine_update is None
                    updated.update(
                        last_reference=(standalone_reference["reading"] if standalone_reference else
                                        sample.get("reference", sample["actual_value"])),
                        last_reference_time=(standalone_reference["counter"]["timestamp"] if standalone_reference else
                                             sample.get("reference_time")),
                        last_reference_is_fallback=sample.get("reference_is_fallback", False),
                    )
                else:
                    outcome = "stale_sample"
                    updated["check_detail"] = "Bild zu alt oder schon geprüft."
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            print(f"Bildabruf fehlgeschlagen: {type(error).__name__}")
            if raw_fallback:
                manual_result["detail"] = SLFORK_RAW_FAILED
            if not manual and data is None:
                detail = manual_result["detail"]
                updated = {**source_history, "check_detail": detail}
                updated["source_connection_status"] = "error"
                updated["source_connection_detail"] = (
                    SLFORK_RAW_FAILED if raw_fallback else
                    (camera_problem(camera, token, get_bytes)
                     or "Home-Assistant-Kamera nicht erreichbar oder Bild unlesbar. Prüfe Kamera und Zugriff.")
                    if camera else "ESP nicht erreichbar oder Antwort unvollständig. Prüfe Adresse und Verbindung."
                )
                outcome = "capture_unavailable"

        now = datetime.now(zone)
        if manual:
            update_progress(request_id, "running", "Ergebnis wird gespeichert …",
                            manual_result.get("ocr_attempts", 0))
            manual_result.update(checked_at=now.timestamp(),
                                 settings={key: value for key, value in manual_options.items() if key != "image"},
                                 slfork_diagnostics=diagnostics)
            try:
                next_history = {**history, "manual_result": manual_result}
                unlock_automatic = (not ready_for_automatic(active_rules, active_source)
                                    and active_source.get("selected") and active_source == get_source()[0]
                                    and (decoded_test_image or manual_options.get("manual_reference")))
                if unlock_automatic:
                    next_history["manual_setup_source"] = setup_source_id(active_source)
                # A manual image that cannot clear an automatic incident must not
                # postpone its short retry or change its one-hour cooldown.
                if (manual_result.get("status") in SUCCESSFUL_CHECKS
                        and not history.get("failure_attempts") and not history.get("standalone_candidate")):
                    next_history["next_check_at"] = updated.get("next_check_at", history.get("next_check_at"))
                if (sample is not None and updated.get("check_status") == "match"
                        and history.get("check_status") != "match"):
                    for key in ("check_status", "status", "check_detail", "failure_since", "failure_attempts",
                                "retry_suppressed", "capture_failure_since", "next_check_at"):
                        if key in updated:
                            next_history[key] = updated[key]
                atomic_write(HISTORY, json.dumps(next_history).encode("utf-8"), 0o600)
                history = next_history
                if unlock_automatic:
                    request_automatic_check()
            except OSError as error:
                print(f"Manueller Test konnte nicht gespeichert werden: {type(error).__name__}")
                manual_result.update(status="storage_error", can_apply_crop=False, preview=False,
                                     detail="Das Prüfergebnis konnte nicht gespeichert werden.")
            update_progress(request_id, "done", "Prüfung beendet.",
                            manual_result.get("ocr_attempts", 0), now.timestamp(),
                            outcome=manual_result["status"], detail=manual_result["detail"],
                            preview=manual_result.get("preview", False),
                            can_apply_crop=manual_result.get("can_apply_crop", False),
                            readings=manual_result.get("readings", []),
                            ocr=manual_result.get("ocr"), reference=manual_result.get("reference"),
                            reference_time=manual_result.get("reference_time"),
                            reference_is_fallback=manual_result.get("reference_is_fallback", False),
                            image_time=manual_result.get("image_time"))
            continue
        if keep_schedule and not cached_standalone and data is None and history.get("next_check_at", 0) > now.timestamp():
            continue
        updated["slfork_diagnostics"] = diagnostics
        if (not duplicate_cycle and not cached_standalone
                and updated.pop("setup_first_check_revision", None) == active_rules["crop_revision"]):
            updated["setup_first_check_unclear"] = outcome not in (*SUCCESSFUL_CHECKS, STANDALONE_PENDING)
            if updated["setup_first_check_unclear"]:
                updated.pop("failure_attempts", None)
                updated.pop("failure_since", None)
                updated.pop("retry_suppressed", None)
        else:
            if not cached_standalone and not duplicate_cycle:
                updated.pop("setup_first_check_unclear", None)
        if cached_standalone:
            updated["check_status"] = STANDALONE_PENDING
            defer_duplicate_cycle(updated, now.timestamp(), interval_minutes)
            updated["next_check_at"] = now.timestamp() + STANDALONE_CACHED_CAPTURE_DELAY
        elif duplicate_cycle:
            defer_duplicate_cycle(updated, now.timestamp(), interval_minutes)
            if on_demand and not source_changed and history.get("next_check_at", 0) > now.timestamp():
                updated["next_check_at"] = history["next_check_at"]
        else:
            updated.pop("reflection_retry_at", None)
            updated.pop("fresh_ocr_retry_at", None)
            updated["failure_pause_minutes"] = active_rules.get("failure_pause_minutes", DEFAULT_FAILURE_PAUSE_MINUTES)
            schedule_next_check(updated, outcome, now.timestamp(), interval_minutes)
            if (on_demand and not source_changed and outcome in SUCCESSFUL_CHECKS
                    and not updated.get("seventh_digit_wait")
                    and history.get("check_status") in SUCCESSFUL_CHECKS
                    and history.get("next_check_at", 0) > now.timestamp()):
                updated["next_check_at"] = history["next_check_at"]
            if outcome != STANDALONE_PENDING and not setup_finished_in_check:
                updated["automatic_completed_at"] = now.timestamp()
            if updated.get("setup_first_check_unclear") and mode != "slfork":
                updated["next_check_at"] = now.timestamp() + 15
            if (exhausted_ocr and mode != "slfork" and updated.get("failure_attempts", 0) == 1
                    and not history.get("fresh_ocr_retry_at")):
                deadline = now.timestamp() + 15
                if deadline < updated["next_check_at"]:
                    updated["next_check_at"] = updated["fresh_ocr_retry_at"] = deadline
            if reflection_recheck is not None:
                delay = plan_reflection_recheck(
                    updated, *reflection_recheck, updated["next_check_at"] - now.timestamp(),
                )
                if delay is not None:
                    updated["next_check_at"] = updated["reflection_retry_at"] = now.timestamp() + delay
        estimate_due = hidden_estimate_due(updated, now.timestamp())
        if estimate_due is not None:
            # 0.5.38: the check after the countdown fills the hidden digit, not one minutes later.
            updated["next_check_at"] = estimate_due
        try:
            atomic_write(HISTORY, json.dumps(updated).encode("utf-8"), 0o600)
        except OSError as error:
            print(f"Automatik konnte die Prüfhistorie nicht speichern: {type(error).__name__}")
            startup = False
            wake_worker.wait(timeout=RETRY_INTERVAL)
            continue
        history = updated
        if fine_update is not None:
            with settings_lock:
                if get_auto_rules() == active_rules and get_source()[0] == active_source:
                    try:
                        revision = str(time.time_ns())
                        values = {**active_rules, "digit_boxes": fine_update, "crop_revision": revision}
                        if fine_rotation is not None:
                            values["rotation"] = fine_rotation
                            left, top, right, bottom = crop_coordinates(
                                active_rules["crop"], active_rules["width"], active_rules["rotation"])
                            values["width"] = min(active_rules["width"],
                                                  rotated_width(right - left, bottom - top, fine_rotation))
                        if stationary_partial:
                            values["stationary_partial_scope"] = setup_source_id([active_source, revision])
                        save_auto_rules(values, request_check=False)
                        if restoring_local:
                            updated.pop("local_geometry_backup", None)
                        elif fine_rotation is not None:
                            updated["local_geometry_backup"] = {
                                "revision": revision, "source": source_key, "rotation": active_rules["rotation"],
                                "digit_boxes": active_rules["digit_boxes"], "failures": 0,
                                "optimizer": optimizer_saved,
                            }
                        if fine_rotation is not None:
                            atomic_write(HISTORY, json.dumps(updated).encode("utf-8"), 0o600)
                    except (OSError, ValueError):
                        print("Feinjustierung konnte nicht gespeichert werden.")
        set_activity("waiting", FRESH_OCR_NOTICE if updated.get("fresh_ocr_retry_at") else
                     REFLECTION_RECHECK_NOTICE if updated.get("reflection_retry_at") else
                     "Die App wartet auf den nächsten Messzyklus des ESP …" if duplicate_cycle else
                     STANDALONE_PENDING_NOTICE if outcome == STANDALONE_PENDING else
                     "Letzte Prüfung beendet. Nächster Versuch nach kurzer Wartezeit."
                     if not updated.get("retry_suppressed") and outcome not in SUCCESSFUL_CHECKS else
                     "Letzte Prüfung beendet. Wartet auf das eingestellte Prüfintervall.")
        if data is not None:
            pending_image = (data, jpeg, size)
            print(f"Kontrollbild bereit: {data['esp_timestamp']} | Ausschnitt: {source} | "
                  f"OCR: {ocr or '?'} ({data['ocr_attempts']} Durchläufe) | "
                  f"SLFork: {data['actual_value']} | Ergebnis: {outcome}")
            local = locals()
            # 0.5.17: new reading methods are tested only in the pause between
            # two checks, never right after a check – that kept every check longer than needed.
            experiment = ({"skipped": "deferred"} if not manual and local.get("register") is not None
                          and experiments.enabled_experiments(active_rules) else None)
            library_filled = digit_library.LIBRARY.take_filled()
            if not manual:
                # Kept for work between the checks; never fetched specially for it (idle_work).
                idle_work.remember_check_image(HISTORY.parent, local.get("picture"),
                                               lambda *arguments: atomic_write(*arguments))
                # Left for the waiting time: an experiment the busy machine skipped, or digits
                # that stayed unclear. Only the newest check counts; older work is dropped.
                # 0.5.15: one task per pause, taking turns when several are due.
                idle_state["turn"] += 1
                idle_state["jobs"][:] = idle_work.keep_recent(idle_state["jobs"], idle_job(
                    # 0.7.36: power-saving mode leaves the work between the checks out.
                    "" if power_saving(active_rules) else idle_work.next_reason([
                        *(["unclear_check"] if "?" in (ocr or "") and not local.get("turning_roller") else []),
                        *(["experiment"] if experiment and experiment.get("skipped") else []),
                    ], idle_state["turn"]),
                    local.get("register"),
                    [*(local.get("whole_boxes") or []), *(local.get("fraction_boxes") or [])], ocr,
                    options["helle_ziffern"] if active_rules["polarity"] == "auto"
                    else active_rules["polarity"] == "light",
                    active_rules["polarity"] != "auto", data.get("esp_timestamp"), time.time(),
                    skip=hidden_reflection_slots(active_rules, active_source)))
                idle_state["used"] = 0
                taken_over = local.get("assumed_whole") or ""
                planned = read_plan.after_check(read_plan_state, active_rules, outcome, taken_over, ocr, time.time())
                read_plan_state.clear()
                read_plan_state.update(planned)
            shadow_on = shadow_log.enabled(active_rules, "standstill")
            if not shadow_on:
                stationary_state["last"] = None
            elif not manual and local.get("register") is not None:
                # Shadow mode only: measure whether the rollers stood still
                # since the previous check; nothing is decided from it yet.
                stationary_record = None
                try:
                    current_strip = {"register": local["register"].copy(), "image": data.get("esp_timestamp"),
                                     "ocr": ocr,
                                     "boxes": [tuple(box) for box in [*(local.get("whole_boxes") or []),
                                                                      *(local.get("fraction_boxes") or [])]]}
                    stationary_record = stationary.compare(stationary_state["last"], current_strip)
                    before = (stationary_state["last"] or {}).get("ocr")
                    stationary_state["last"] = current_strip
                except (AttributeError, OSError, ValueError, TypeError):
                    stationary_state["last"] = None
                if isinstance(stationary_record, dict):
                    shadow_log.record("standstill", image=data.get("esp_timestamp"), shadow=stationary_record,
                                      established={"before": before, "now": ocr},
                                      agree=standstill_agrees(stationary_record, before, ocr))
            if not manual and shadow_log.enabled(active_rules, "digit_fill"):
                for review in experiments.review_digit_fill(
                        digit_fill_state, outcome, ocr, local.get("comparison_decimals") or 0, integer_digits,
                        candidate=local.get("digit_fill_shadow"), image=data.get("esp_timestamp")):
                    shadow_log.record("digit_fill", image=review.get("image"),
                                      shadow={"reading": review.get("reading"),
                                              "confidence": review.get("confidence")},
                                      established={"reading": review.get("established"),
                                                   "before": review.get("before"), "after": review.get("after")},
                                      agree=review.get("agree"))
            if not manual and local.get("decimal_shadow"):
                shadow_log.record("decimal_estimate", image=data.get("esp_timestamp"), shadow=local["decimal_shadow"],
                                  established={"outcome": outcome, "reading": ocr, "method": local.get("ocr_method")},
                                  agree=estimate_agrees(local["decimal_shadow"], outcome, ocr,
                                                        local.get("comparison_decimals"), integer_digits))
            if not manual:
                if isinstance(experiment, dict):
                    background_state["shadow"] = {"experiment": experiment, "image": data.get("esp_timestamp"),
                                                  "stable": ocr, "at": time.time()}
                if isinstance(local.get("recovery_log"), dict):
                    background_state["recovery"] = {"recovery": local["recovery_log"], "ocr": ocr,
                                                    "image": data.get("esp_timestamp"), "at": time.time()}
            debug_log.record(
                assumed_whole=(local.get("assumed_whole") or None) if not manual else None,
                image_hints=(register_light_hints(local["register"])
                             if not manual and local.get("register") is not None else None),
                library={"filled": library_filled, "learned": local.get("library_learned", 0),
                         "samples": digit_library.LIBRARY.samples()}
                if (library_filled or local.get("library_learned")) else None,
                experiment=experiment, recovery=local.get("recovery_log"),
                cost=check_cost.finish(check_started, kind="manual" if manual else "automatic"),
                kind="manual" if manual else "automatic", image=data.get("esp_timestamp"), crop=source,
                ocr=ocr, readings=local.get("ocr_readings"), attempts=data.get("ocr_attempts"),
                method=local.get("ocr_method"), outcome=outcome, detail=updated.get("check_detail"),
                compared_decimals=local.get("comparison_decimals"), reference=data.get("actual_value"),
                consumption=updated.get("consumption"), failures=updated.get("failure_attempts"),
                lower_series=len(updated.get("lower_series") or []) or None,
                tilt={"offset": skew_offset(updated.get("skew")),
                      "samples": len((updated.get("skew") or {}).get("samples", [])),
                      "measured": (round(local["tilt_measured"], 2)
                                   if type(local.get("tilt_measured")) is float else None),
                      "skip": local.get("tilt_skip"),
                      "angle": local.get("view_rotation")} if "view_rotation" in local else None,
            )
        try:
            publish_check(history, now, token, review_after)
            if pending_image is not None:
                publish(*pending_image, history, now, token, review_after)
                pending_image = None
            if standalone or published_standalone:
                publish_standalone(history, standalone_source, token, get_auto_rules().get("meter_kind", "gas"))
                published_standalone = standalone
            publish_pulse_reading(history, token, kind=get_auto_rules().get("meter_kind", "gas"))
            publish_consumption(history, token, get_auto_rules().get("meter_kind", "gas"))
            publish_energy(history, token, get_auto_rules())
            if publish_periods(history, token, get_auto_rules(), time.time(), zone):
                atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
            if publish_leak(history, token, get_auto_rules().get("meter_kind", "gas"), reminder):
                atomic_write(HISTORY, json.dumps(history).encode("utf-8"), 0o600)
        except OSError as error:
            print(f"Home Assistant konnte nicht aktualisiert werden: {error}")
        check_reminder(reminder, history, now, review_after)
        repair_started = False
        if recover_geometry:
            with settings_lock:
                if get_auto_rules() == active_rules and get_source()[0] == active_source and not get_auto_paused():
                    try:
                        repair_started = bool(control_calibration("repair", GEOMETRY_REPAIR_LIMIT, trigger="repair"))
                    except (OSError, ValueError) as error:
                        print(f"Automatische Nachjustierung nicht gestartet: {type(error).__name__}")
        if geometry_warning and reminder.enabled:
            message = ("Seit zwei Stunden schlagen die Prüfungen fehl. Die App sucht deshalb einmal selbst nach einem besseren Ziffernrahmen. "
                       "Die bisherigen Einstellungen sind gesichert. Das Ergebnis siehst du in der App."
                       if repair_started else "Die Ziffern werden seit mindestens zwei Stunden nicht sicher erkannt. "
                                              "Prüfe in der App Bildausschnitt, Fokus und Beleuchtung.")
            try:
                reminder.call_service("persistent_notification.create", {
                    "notification_id": f"{NAMESPACE}_geometry_repair",
                    "title": f"{APP_NAME}: Bildausschnitt prüfen",
                    "message": message,
                })
            except OSError as error:
                print(f"Nachjustierungs-Hinweis konnte nicht gesendet werden: {type(error).__name__}")



if __name__ == "__main__":
    main()
