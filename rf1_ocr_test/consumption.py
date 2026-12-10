"""Check automatic readings and keep a restart-safe cumulative gas consumption counter."""

from bisect import bisect_left, bisect_right
from datetime import datetime, time, timedelta
import re

from checks import FALLBACK_NOTICE, LOWER_PENDING_NOTICE, meter_prefix

DEFAULT_FLOW_LPH = 6_000
MAX_FLOW_LPH = 999_999_999

LOWER_READING = "Zählerstand liegt unter dem letzten gültigen Wert."
EXCESSIVE_INCREASE = "Zählerstand steigt schneller als der eingestellte Durchfluss erlaubt."
INVALID_TIME = "Messzeitpunkt liegt vor der letzten gültigen Messung."
FALLBACK_PLAUSIBLE = "OCR-Zuwachs plausibel. Warte auf den Abgleich."
FALLBACK_UNKNOWN_TIME = "Für die Plausibilitätsprüfung fehlt ein gültiger Messzeitpunkt."
FALLBACK_UNCLEAR_OCR = "OCR-Stand unsicher."
LOWER_RECOVERY_READINGS = 3
LOWER_RECOVERY_SECONDS = 15 * 60
LOWER_PENDING = LOWER_PENDING_NOTICE
LOWER_RECOVERED = ("Mehrere stimmige Ablesungen lagen unter dem gespeicherten Stand. Der höhere Wert war ein Lesefehler, "
                   "der Zählerstand wurde korrigiert.")


class ImplausibleReading(ValueError):
    """A reading conflicts with the last accepted observation."""


def format_cubic_metres(litres):
    whole, fraction = divmod(litres, 1000)
    return f"{whole}.{fraction:03d}".rstrip("0").rstrip(".") if fraction else str(whole)


# 0.7.19: water meters with pointer dials count to the litre. The rollers stay the booked
# reading; the pointers only add what has run since the rollers last moved.
PRECISE_EARLY_LITRES = 200   # a roller may show the next number this far before the dials pass 0
PRECISE_SPAN_LITRES = 1199   # the pointers of one roller step, with the same tolerance at the top


def precise_total(counter, pointer_litres, state):
    """Consumption to the litre from the roller total and the pointer dials: ``(litres, state)``.

    ``counter`` is the roller bookkeeping (``total_litres``, ``anchor_litres``), ``pointer_litres``
    the reading including the pointers in litres (None when there is none) and ``state`` what
    this function returned last time. The result starts at the roller total, so no sensor jumps
    when the pointers join, and it never falls. A pointer reading that does not belong to the
    booked roller reading is left out; once the rollers have clearly moved on without the
    pointers, the result follows the rollers. ``(None, None)`` means: count with the rollers.
    """
    if not isinstance(counter, dict):
        return None, None
    total, anchor = counter.get("total_litres"), counter.get("anchor_litres")
    if type(total) is not int or type(anchor) is not int:
        return None, None
    extra = pointer_litres - anchor if type(pointer_litres) is int else None
    if extra is not None and not -PRECISE_EARLY_LITRES <= extra <= PRECISE_SPAN_LITRES:
        extra = None
    known = state if isinstance(state, dict) else {}
    base, previous = known.get("base"), known.get("total_litres")
    floor = total - base if type(base) is int else None
    if (type(previous) is not int or floor is None
            or not floor - PRECISE_SPAN_LITRES <= previous <= floor + PRECISE_SPAN_LITRES + PRECISE_EARLY_LITRES):
        # First reading with pointers, or the roller total was set anew: start from the rollers.
        if extra is None:
            return None, None
        return total, {"base": extra, "total_litres": total}
    result = previous if extra is None else max(previous, floor + extra)
    if result < floor - PRECISE_EARLY_LITRES:
        result = floor
    return result, {**known, "base": base, "total_litres": result}


def period_costs(state, total_litres, now, zone, rules):
    """``period_values`` with the prices that belong to the kind of meter (0.7.19)."""
    rules = rules if isinstance(rules, dict) else {}
    if rules.get("meter_kind") == "water":
        per_m3, yearly = water_prices(rules)
        return period_values(state, total_litres, now, zone, base_price=yearly, volume_price=per_m3)
    factor = kwh_factor(valid_energy_factor(rules.get("gas_state_factor"), STATE_FACTOR_RANGE),
                        valid_energy_factor(rules.get("calorific_value"), CALORIFIC_RANGE),
                        valid_energy_factor(rules.get("kwh_conversion_factor"), CONVERSION_RANGE))
    return period_values(state, total_litres, now, zone, factor,
                         valid_price(rules.get("gas_work_price"), WORK_PRICE_RANGE),
                         valid_price(rules.get("gas_base_price"), BASE_PRICE_RANGE))


def counted_litres(history):
    """The consumption total the sensors and periods use: to the litre where it is kept."""
    counter = history.get("consumption") if isinstance(history, dict) else None
    if not isinstance(counter, dict):
        return None
    precise = history.get("precise_consumption")
    if isinstance(precise, dict) and type(precise.get("total_litres")) is int:
        return precise["total_litres"]
    return counter.get("total_litres")


def parse_flow_limit(text):
    match = re.fullmatch(r"([0-9]{1,6})(?:[.,]([0-9]{1,3}))?", text.strip())
    if not match:
        raise ValueError("Ungültiger maximaler Durchfluss")
    litres = int(match[1]) * 1000 + int((match[2] or "").ljust(3, "0"))
    if not 1 <= litres <= MAX_FLOW_LPH:
        raise ValueError("Der maximale Durchfluss muss größer als null sein")
    return litres


# Gas billing: kWh = m³ × Zustandszahl (state factor) × Brennwert (calorific value, kWh/m³).
STATE_FACTOR_RANGE = (0.8, 1.1)
CALORIFIC_RANGE = (8.0, 13.0)
# Some bills only state the finished conversion factor (Umrechnungsfaktor = Z × Hs).
CONVERSION_RANGE = (6.0, 14.0)


def parse_energy_factor(text, limits):
    """Optional factor from the settings form; empty means "not set"."""
    text = str(text or "").strip().replace(",", ".")
    if not text:
        return None
    if not re.fullmatch(r"[0-9]{1,2}(?:\.[0-9]{1,4})?", text):
        raise ValueError("Ungültiger Umrechnungswert")
    value = round(float(text), 4)
    if not limits[0] <= value <= limits[1]:
        raise ValueError("Umrechnungswert außerhalb des üblichen Bereichs")
    return value


def valid_energy_factor(value, limits):
    return round(float(value), 4) if type(value) in (int, float) and limits[0] <= value <= limits[1] else None


def kwh_factor(state_factor, calorific_value, conversion_factor=None):
    """kWh per m³: the bill's finished conversion factor, otherwise Zustandszahl × Brennwert."""
    if conversion_factor is not None:
        return conversion_factor
    if state_factor is None or calorific_value is None:
        return None
    return state_factor * calorific_value


def energy_kwh(total_litres, state_factor, calorific_value, conversion_factor=None):
    """Consumption in kWh, or None until the billing factors are set."""
    factor = kwh_factor(state_factor, calorific_value, conversion_factor)
    if type(total_litres) is not int or factor is None:
        return None
    return round(total_litres / 1000 * factor, 2)


def track_lower_series(series, stamp, reading, decimals, max_flow_lph, integer_digits=5):
    """Collect consecutive readings below the stored maximum and decide when they prove a misread.

    A gas meter cannot run backwards. A *single* lower reading is therefore rejected.
    If several later readings agree with each other (never falling, never faster than
    the maximum flow) over a minimum time span, the earlier higher value was a misread.
    Returns the updated series and whether the lower readings are confirmed.
    """
    prefix = meter_prefix(reading, decimals, integer_digits)
    if prefix is None or type(stamp) not in (int, float):
        return [], False
    step = 10 ** (3 - decimals)
    litres = prefix * step
    rows = [row for row in (series or []) if isinstance(row, list) and len(row) == 2]
    if rows:
        last_stamp, last_litres = rows[-1]
        if stamp <= last_stamp:
            return rows, False
        consistent = (last_litres - step <= litres
                      and litres - last_litres - step <= max_flow_lph * (stamp - last_stamp) / 3600)
        if not consistent:
            rows = []
    rows = [*rows, [stamp, litres]][-2 * LOWER_RECOVERY_READINGS:]
    confirmed = len(rows) >= LOWER_RECOVERY_READINGS and rows[-1][0] - rows[0][0] >= LOWER_RECOVERY_SECONDS
    return rows, confirmed


LOWER_DROP_MIN_LITRES = 2_000


def plausible_lower_drop(previous, stamp, reading, decimals, max_flow_lph, integer_digits=5):
    """Is a reading below the stored value close enough to be a correction of a misread?

    A misread booked shortly before is off by a digit step, not by thousands of cubic
    metres. A frame shifted by one digit ("04912" instead of "10491") must never be taken
    as a correction. Allowed: at least 2 m³, or twice the flow limit (at most the
    default 6 m³/h) over the time since the stored value was taken.
    """
    prefix = meter_prefix(reading, decimals, integer_digits)
    if prefix is None or not isinstance(previous, dict) or type(stamp) not in (int, float):
        return False
    stored = max(value for value in (previous.get("reading_litres"), previous.get("anchor_litres"),
                                     previous.get("pending_litres"), 0) if type(value) is int)
    stored_at = previous.get("timestamp")
    hours = max(0.0, stamp - stored_at) / 3600 if type(stored_at) in (int, float) else 0.0
    flow = min(max_flow_lph, DEFAULT_FLOW_LPH) if max_flow_lph else DEFAULT_FLOW_LPH
    limit = max(LOWER_DROP_MIN_LITRES, 2 * flow * hours)
    return 0 < stored - prefix * 10 ** (3 - decimals) <= limit


CONFIRM_MIN_SECONDS = 4 * 60


def accumulate_consumption(previous, source, stamp, reading, decimals, max_flow_lph, integer_digits=5,
                           allow_lower=False, require_consistent=False, confirmed=False):
    """Return a proposed new counter state. Consumption is booked only for confirmed readings.

    A new reading first becomes *pending*. It is booked once a later reading, taken at
    least CONFIRM_MIN_SECONDS afterwards, agrees with it (not lower, not faster than the
    maximum flow). A pending value that a later reading contradicts was a misread and is
    discarded without booking anything, so a too-high misread never blocks later
    bookings. The first reading of a source is a pending start value in the same way.

    allow_lower accepts a reading below a confirmed anchor after track_lower_series
    proved the anchor wrong. Nothing booked is taken back; if nothing was booked since
    the start value, the anchor simply moves to the corrected reading.

    require_consistent raises instead of discarding when the pending value is
    contradicted (used to cross-check two images of one check).

    confirmed marks a reading that an independent reference already confirmed (e.g. an
    agreeing SLFork value or a user-entered start value); it is booked immediately.
    """
    prefix = meter_prefix(reading, decimals, integer_digits)
    if prefix is None:
        raise ValueError("Ungültiger Zählerstand")
    step = 10 ** (3 - decimals)
    current = prefix * step
    total = previous.get("total_litres", 0)
    if previous.get("source") != source:
        if confirmed:
            return {
                "source": source, "timestamp": stamp, "reading_litres": current, "step_litres": step,
                "total_litres": total, "start_total": total,
                "anchor_litres": current, "anchor_time": stamp, "anchor_step": step, "floor_litres": current,
                "pending_litres": None, "pending_time": None, "pending_step": None,
            }
        return {
            "source": source, "timestamp": stamp, "reading_litres": current, "step_litres": step,
            "total_litres": total, "start_total": total,
            "anchor_litres": None, "anchor_time": None, "anchor_step": None, "floor_litres": None,
            "pending_litres": current, "pending_time": stamp, "pending_step": step,
        }
    if stamp - previous["timestamp"] <= 0:
        raise ImplausibleReading(INVALID_TIME)
    legacy = "pending_litres" not in previous
    anchor = previous.get("anchor_litres", previous["reading_litres"]) if legacy else previous.get("anchor_litres")
    anchor_time = previous["timestamp"] if legacy else previous.get("anchor_time")
    anchor_step = previous["step_litres"] if legacy else previous.get("anchor_step")
    floor = previous.get("floor_litres", anchor)
    if floor is None:
        floor = anchor
    start_total = previous.get("start_total")
    if legacy and total == 0:
        start_total = 0
    if (anchor is not None and floor is not None and floor < anchor
            and start_total is not None and total == start_total):
        # A corrected misread on which nothing was booked: no reason to wait for it.
        anchor, anchor_time = floor, previous["timestamp"]
    pending = None if legacy else previous.get("pending_litres")
    pending_time = None if legacy else previous.get("pending_time")
    pending_step = None if legacy else previous.get("pending_step")

    def flow_ok(base, base_time, base_step):
        return current - base - base_step <= max_flow_lph * (stamp - base_time) / 3600

    if anchor is not None:
        if current + step <= floor and not allow_lower:
            raise ImplausibleReading(LOWER_READING)
        if not flow_ok(anchor, anchor_time, anchor_step):
            raise ImplausibleReading(EXCESSIVE_INCREASE)
        if allow_lower and current < anchor:
            if start_total is not None and total == start_total:
                anchor, anchor_time, anchor_step = current, stamp, step
            floor = current
    new_pending, new_pending_time, new_pending_step = current, stamp, step
    if confirmed:
        if anchor is None:
            anchor, anchor_time, anchor_step = current, stamp, step
        else:
            total += max(0, current - anchor)
            if current > anchor:
                anchor, anchor_time, anchor_step = current, stamp, step
        floor = max(floor, current) if floor is not None and not allow_lower else current
        new_pending = new_pending_time = new_pending_step = None
    elif pending is not None:
        consistent = current + step > pending and flow_ok(pending, pending_time, pending_step)
        if not consistent and require_consistent:
            raise ImplausibleReading(LOWER_READING if current + step <= pending else EXCESSIVE_INCREASE)
        if consistent and stamp - pending_time < CONFIRM_MIN_SECONDS:
            # Too soon to prove anything: keep the older pending value for the next check.
            new_pending, new_pending_time, new_pending_step = pending, pending_time, pending_step
        elif consistent and pending >= (floor if floor is not None else pending):
            if anchor is None:
                anchor, anchor_time, anchor_step = pending, pending_time, pending_step
            else:
                total += max(0, pending - anchor)
                if pending > anchor:
                    anchor, anchor_time, anchor_step = pending, pending_time, pending_step
            floor = max(floor, pending) if floor is not None else pending
    return {
        "source": source,
        "timestamp": stamp,
        "reading_litres": current,
        "step_litres": step,
        "total_litres": total,
        "start_total": start_total,
        "anchor_litres": anchor,
        "anchor_time": anchor_time,
        "anchor_step": anchor_step,
        "floor_litres": floor,
        "pending_litres": new_pending,
        "pending_time": new_pending_time,
        "pending_step": new_pending_step,
    }


def fallback_detail(sample, image_time, ocr, readings, previous, source, max_flow_lph, integer_digits=5):
    """Assess repeatable OCR against dated readings, without accepting consumption."""
    for decimals in (3, 2, 1, 0):
        prefix = meter_prefix(ocr, decimals, integer_digits)
        if prefix is not None and sum(meter_prefix(value, decimals, integer_digits) == prefix
                                      for value in readings) * 2 > len(readings):
            break
    else:
        return f"{FALLBACK_NOTICE} {FALLBACK_UNCLEAR_OCR}"

    baselines = []
    if previous.get("source") == source and previous["timestamp"] < image_time:
        baselines.append(previous)
    reference, reference_time = sample["reference"], sample["reference_time"]
    if reference_time is not None:
        for reference_decimals in (3, 2, 1, 0):
            if meter_prefix(reference, reference_decimals) is not None:
                baselines.append(accumulate_consumption(
                    {}, source, reference_time, reference, reference_decimals, max_flow_lph,
                    integer_digits, confirmed=True,
                ))
                break
    if not baselines:
        return f"{FALLBACK_NOTICE} {FALLBACK_UNKNOWN_TIME}"

    try:
        for baseline in baselines:
            accumulate_consumption(baseline, source, image_time, ocr, decimals, max_flow_lph,
                                   integer_digits)
    except ImplausibleReading as error:
        return f"{FALLBACK_NOTICE} OCR: {error}"
    return f"{FALLBACK_NOTICE} {FALLBACK_PLAUSIBLE}"


STATISTICS_DAYS = 7
STATISTICS_HOURS = 24
MAX_STATISTICS_GAP = 2 * 3600


def record_consumption_sample(series, source, counter, *, preserve_on_source_change=False):
    """Keep dated snapshots, optionally bridging an explicit reset across image-source changes.

    accumulate_consumption keeps the cumulative total when a source changes and
    starts a new reading baseline. The first point here therefore adds no
    artificial consumption; the historical samples remain available.
    """
    stamp, total, step = (counter[key] for key in ("timestamp", "total_litres", "step_litres"))
    samples = series.get("samples", []) if (series.get("source") == source or preserve_on_source_change) else []
    if samples and stamp <= samples[-1][0]:
        return series
    cutoff = stamp - (STATISTICS_DAYS + 1) * 86400
    first = max(0, bisect_left(samples, cutoff, key=lambda sample: sample[0]) - 1)
    return {"source": source, "samples": [*samples[first:], [stamp, total, step]]}


def consumption_statistics(series, source, now, zone):
    """Calculate local hourly and daily consumption from confirmed intervals."""
    samples = series.get("samples", []) if series.get("source") == source else []
    samples = samples[:bisect_right(samples, now, key=lambda sample: sample[0])]
    local = datetime.fromtimestamp(now, zone)
    hour = local.replace(minute=0, second=0, microsecond=0).timestamp()
    hour_starts = [hour - offset * 3600 for offset in range(STATISTICS_HOURS)]
    day_starts = [datetime.combine(local.date() - timedelta(days=offset), time.min, zone).timestamp()
                  for offset in range(STATISTICS_DAYS)]
    hour_labels = [datetime.fromtimestamp(stamp, zone).strftime("%d.%m. %H:%M") for stamp in hour_starts]

    def summarize(start, end, label):
        litres = covered = 0
        estimated = False
        begin = max(0, bisect_right(samples, start, key=lambda sample: sample[0]) - 1)
        stop = bisect_left(samples, end, key=lambda sample: sample[0])
        for left, right in zip(samples[begin:stop], samples[begin + 1:stop + 1]):
            first, previous, step = left
            last, current, next_step = right
            overlap = min(end, last) - max(start, first)
            mixed = step != next_step
            # A changed reading precision (say whole cubic metres, then two decimals) does not
            # make a counted volume wrong, only coarser: count it and mark it as estimated.
            # Without a counted volume the interval stays unknown, not "measured zero".
            if overlap <= 0 or current < previous or (mixed and current == previous):
                continue
            duration = last - first
            if overlap < duration and duration > MAX_STATISTICS_GAP:
                continue
            covered += overlap
            litres += (current - previous) * overlap / duration
            estimated |= mixed or (overlap < duration and current > previous)
        return {"label": label, "litres": round(litres) if covered else None,
                "partial": 0 < covered < end - start - .001, "estimated": estimated}

    hours = []
    for index, (stamp, label) in enumerate(zip(hour_starts, hour_labels)):
        if hour_labels.count(label) > 1:
            label += datetime.fromtimestamp(stamp, zone).strftime(" (%z)")
        hours.append(summarize(stamp, hour_starts[index - 1] if index else now, label))
    days = [summarize(stamp, day_starts[index - 1] if index else now,
                      datetime.fromtimestamp(stamp, zone).strftime("%d.%m.%Y"))
            for index, stamp in enumerate(day_starts)]
    # The coarsest reading step of the shown day: with whole cubic metres an hourly bar can
    # only be 0 or 1 m³, which the page says instead of showing a meaningless chart.
    recent = [sample[2] for sample in samples if sample[0] >= hour_starts[-1]]
    return {"hours": hours, "days": days, "resolution_litres": max(recent) if recent else None}


# 0.5.46: consumption of the current day, month and year (and its costs) directly from the app,
# so it also works without utility meter helpers in Home Assistant.
PERIODS = ("day", "month", "year")
WORK_PRICE_RANGE = (0.0, 100.0)     # ct/kWh
BASE_PRICE_RANGE = (0.0, 2000.0)    # €/year
WATER_PRICE_RANGE = (0.0, 100.0)    # €/m³ (0.7.19: fresh water and waste water)
WATER_PRICE_KEYS = ("water_fresh_price", "water_waste_price", "water_fresh_base", "water_waste_base")


def parse_price(text, limits):
    """Optional price from the settings form (ct/kWh or €/year); empty means "not set"."""
    text = str(text or "").strip().replace(",", ".")
    if not text:
        return None
    if not re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,4})?", text):
        raise ValueError("Ungültiger Preis")
    value = round(float(text), 4)
    if not limits[0] <= value <= limits[1]:
        raise ValueError("Preis außerhalb des üblichen Bereichs")
    return value


def valid_price(value, limits):
    return (round(float(value), 4) if type(value) in (int, float) and limits[0] <= value <= limits[1]
            else None)


def period_start(local, period):
    """Local midnight at the start of the day, month or year containing ``local``."""
    day = local.date()
    if period == "month":
        day = day.replace(day=1)
    elif period == "year":
        day = day.replace(month=1, day=1)
    return datetime.combine(day, time.min, local.tzinfo)


def period_key(local, period):
    return local.strftime({"day": "%Y-%m-%d", "month": "%Y-%m", "year": "%Y"}[period])


def total_at(samples, stamp):
    """Booked total at ``stamp`` from dated samples: the last sample at or before it."""
    index = bisect_right(samples, stamp, key=lambda sample: sample[0])
    return samples[index - 1][1] if index else None


def update_periods(state, total_litres, now, zone, samples=()):
    """Track the booked total at the start of the current day, month and year.

    ``state`` is the saved bookkeeping (or None), ``total_litres`` the restart-safe
    cumulative total. A new period starts with the last total seen before the change, so
    consumption booked after midnight counts for the new day, like a utility meter.
    Without saved bookkeeping the start comes from the dated samples (about a week);
    an older start is unknown and the period is marked as counted since the first sample.
    Returns the new state and whether it changed (and must be saved).
    """
    if type(total_litres) is not int:
        return state, False
    local = datetime.fromtimestamp(now, zone)
    old = state if isinstance(state, dict) else {}
    last_total = old.get("last_total") if type(old.get("last_total")) is int else None
    samples = [sample for sample in (samples or []) if isinstance(sample, list) and len(sample) >= 2]
    new = {"last_total": total_litres}
    for period in PERIODS:
        key = period_key(local, period)
        saved = old.get(period)
        if (isinstance(saved, dict) and saved.get("key") == key and type(saved.get("start")) is int
                and saved["start"] <= total_litres):
            new[period] = saved
            continue
        begin = period_start(local, period).timestamp()
        since = None
        if isinstance(saved, dict) and saved.get("key") != key and last_total is not None:
            start = last_total          # the period changed while the app was running or stopped
        else:
            start = total_at(samples, begin)
            if start is None:
                start = samples[0][1] if samples else total_litres
                since = samples[0][0] if samples else now
        start = min(start, total_litres)
        new[period] = {"key": key, "start": start, "begin": begin, "since": since}
    changed = {key: value for key, value in new.items() if key != "last_total"} != {
        key: value for key, value in old.items() if key != "last_total"} or old.get("last_total") != total_litres
    return new, changed


def water_prices(rules):
    """Price per cubic metre and yearly fees of a water meter: ``(per_m3, yearly)`` or ``(None, None)``.

    Fresh water and waste water are billed by the same meter, so their prices add up. Without a
    price per cubic metre there are no costs (the fees alone are not a consumption cost).
    """
    rules = rules if isinstance(rules, dict) else {}
    fresh, waste = (valid_price(rules.get(key), WATER_PRICE_RANGE) for key in WATER_PRICE_KEYS[:2])
    if fresh is None and waste is None:
        return None, None
    yearly = sum(valid_price(rules.get(key), BASE_PRICE_RANGE) or 0 for key in WATER_PRICE_KEYS[2:])
    return round((fresh or 0) + (waste or 0), 4), round(yearly, 4)


def period_values(state, total_litres, now, zone, kwh_per_m3=None, work_price=None, base_price=None,
                  volume_price=None):
    """Consumption (litres, kWh) and costs (EUR) of the current day, month and year.

    Costs follow the usual bill: kWh × working price (ct/kWh) plus the yearly base price
    spread over the days of the period so far (today included). With ``volume_price`` (€/m³,
    water) the cubic metres are billed instead of the kWh.
    """
    if not isinstance(state, dict) or type(total_litres) is not int:
        return {}
    local = datetime.fromtimestamp(now, zone)
    days_in_year = 366 if (local.year % 4 == 0 and local.year % 100 != 0) or local.year % 400 == 0 else 365
    elapsed_days = {"day": 1, "month": local.day, "year": local.timetuple().tm_yday}
    values = {}
    for period in PERIODS:
        entry = state.get(period)
        if not isinstance(entry, dict) or type(entry.get("start")) is not int:
            continue
        litres = max(0, total_litres - entry["start"])
        kwh = round(litres / 1000 * kwh_per_m3, 2) if kwh_per_m3 is not None else None
        cost = None
        if volume_price is not None:
            base = (base_price or 0) / days_in_year * elapsed_days[period]
            cost = round(litres / 1000 * volume_price + base, 2)
        elif kwh is not None and work_price is not None:
            base = (base_price or 0) / days_in_year * elapsed_days[period]
            cost = round(kwh * work_price / 100 + base, 2)
        values[period] = {"litres": litres, "kwh": kwh, "cost": cost,
                          "begin": entry.get("begin"), "since": entry.get("since")}
    return values
