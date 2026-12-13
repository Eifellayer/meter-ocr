"""0.7.25: Leckwarnung für Wasserzähler (Dauerverbrauch und hoher Dauerdurchfluss)."""

from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import leak_watch  # noqa: E402
import run  # noqa: E402

START = 1_797_000_000.0
HOUR = 3600


def feed(points, state=None):
    """``points`` als (Sekunden ab START, Liter); gibt den letzten Zustand und alle Ereignisse zurück."""
    events = []
    for offset, litres in points:
        state, event = leak_watch.update(state, litres, START + offset)
        if event:
            events.append((offset, event))
    return state, events


def every(minutes, hours, litres_per_step, start=0, litres=0):
    step = minutes * 60
    return [(start + i * step, litres + i * litres_per_step) for i in range(int(hours * 3600 / step) + 1)]


class Drip(TestCase):
    def test_one_litre_every_ten_minutes_for_a_day_warns(self):
        state, events = feed(every(10, 25, 1))
        self.assertEqual(state["alert"], leak_watch.DRIP)
        self.assertEqual(events, [(24 * HOUR, ("start", leak_watch.DRIP))])
        self.assertIn("144 Liter", leak_watch.message(state))

    def test_household_with_quiet_nights_never_warns(self):
        points, litres = [], 0
        for day in range(3):
            for minute in range(0, 24 * 60, 10):
                hour = minute // 60
                if 7 <= hour < 23 and minute % 60 < 30:
                    litres += 5
                points.append((day * 24 * HOUR + minute * 60, litres))
        state, events = feed(points)
        self.assertIsNone(state["alert"])
        self.assertEqual(events, [])

    def test_warning_ends_after_one_quiet_hour(self):
        state, _ = feed(every(10, 25, 1))
        last = 25 * HOUR
        state, events = feed([(last + 600, 151), (last + 1800, 151), (last + 4200, 151)], state)
        self.assertIsNone(state["alert"])
        self.assertEqual(events[-1][1], ("end", leak_watch.DRIP))

    def test_first_day_never_warns(self):
        state, events = feed(every(10, 23, 1))
        self.assertIsNone(state["alert"])

    def test_quiet_across_missing_readings_counts(self):
        # Vor und nach einer Lücke von zwei Stunden derselbe Liter: kein Wasser gelaufen.
        points = every(10, 12, 1) + [(14 * HOUR, 72)] + every(10, 13, 1, 14 * HOUR + 600, 73)
        state, _ = feed(points)
        self.assertIsNone(state["alert"])


class Flow(TestCase):
    def test_two_hours_of_hose_warns(self):
        state, events = feed([(0, 0)] + every(10, 2.5, 100, 600, 0))
        self.assertEqual(state["alert"], leak_watch.FLOW)
        self.assertGreaterEqual(state["flow_lph"], 550)
        self.assertIn("Garten", leak_watch.message(state))

    def test_shower_and_dishwasher_do_not_warn(self):
        points = every(10, 0.5, 60) + every(10, 1, 0, 1800 + 600, 180) + every(10, 0.5, 30, 5400, 180)
        state, events = feed(points)
        self.assertIsNone(state["alert"])

    def test_low_steady_flow_is_no_burst(self):
        state, _ = feed(every(10, 3, 20))       # 120 l/h
        self.assertIsNone(state["alert"])

    def test_gap_in_the_readings_prevents_the_warning(self):
        points = every(10, 1, 100) + every(10, 1.5, 100, 2 * HOUR, 1200)
        state, _ = feed(points)
        self.assertIsNone(state["alert"])

    def test_flow_warning_ends_after_a_pause(self):
        state, _ = feed(every(10, 2.5, 100))
        self.assertEqual(state["alert"], leak_watch.FLOW)
        end = 2.5 * HOUR
        state, events = feed([(end + 600, 1500), (end + 1800, 1500), (end + 2400, 1500)], state)
        self.assertIsNone(state["alert"])
        self.assertEqual(events[-1][1], ("end", leak_watch.FLOW))


class Bookkeeping(TestCase):
    def test_taken_back_reading_starts_over(self):
        state, _ = feed(every(10, 5, 1))
        state, event = leak_watch.update(state, 10, START + 5 * HOUR + 600)
        self.assertIsNone(event)
        self.assertEqual(state["samples"], [[START + 5 * HOUR + 600, 10]])

    def test_standstill_keeps_two_samples(self):
        state, _ = feed([(i * 600, 7) for i in range(100)])
        self.assertEqual(len(state["samples"]), 2)

    def test_samples_stay_small(self):
        state, _ = feed(every(1, 30, 1))
        self.assertLessEqual(len(state["samples"]), leak_watch.MAX_SAMPLES)

    def test_payload(self):
        state, _ = feed(every(10, 25, 1))
        payload = leak_watch.payload(state)
        self.assertEqual(payload["state"], "on")
        self.assertEqual(payload["attributes"]["device_class"], "moisture")
        self.assertEqual(leak_watch.payload(None)["state"], "off")


class FakeReminder:
    def __init__(self):
        self.enabled, self.push, self.target = True, "notify.mobile_app_test", ""
        self.calls = []

    def call_service(self, service, data):
        self.calls.append((service, data))


class Publish(TestCase):
    def history(self, stamp, litres):
        return {"consumption": {"timestamp": stamp, "total_litres": litres, "anchor_litres": litres}}

    def test_gas_meter_is_left_alone(self):
        history = self.history(START, 5)
        with patch.object(run, "publish_state") as publish:
            self.assertFalse(run.publish_leak(history, "t", "gas", FakeReminder()))
        publish.assert_not_called()
        self.assertNotIn("leak_watch", history)

    def test_only_new_readings_are_counted(self):
        history = self.history(START, 5)
        with patch.object(run, "publish_state"):
            self.assertTrue(run.publish_leak(history, "t", "water", None))
            self.assertFalse(run.publish_leak(history, "t", "water", None))
        self.assertEqual(len(history["leak_watch"]["samples"]), 1)

    def test_warning_is_sent_once_and_dismissed(self):
        history, reminder = None, FakeReminder()
        with patch.object(run, "publish_state"):
            for offset, litres in every(10, 25, 1):
                history = history or self.history(START, 0)
                history["consumption"].update(timestamp=START + offset, total_litres=litres)
                run.publish_leak(history, "t", "water", reminder)
            run.publish_leak(history, "t", "water", reminder)
            services = [service for service, _ in reminder.calls]
            self.assertEqual(services, ["persistent_notification.create", "notify.mobile_app_test"])
            for offset in (25 * HOUR + 600, 26 * HOUR + 1200):
                history["consumption"].update(timestamp=START + offset, total_litres=151)
                run.publish_leak(history, "t", "water", reminder)
        self.assertEqual(reminder.calls[-1][0], "persistent_notification.dismiss")
        self.assertIsNone(history["leak_watch"]["alert"])


class LitreSensor(TestCase):
    def test_water_total_is_published_in_litres(self):
        history = {"consumption": {"timestamp": START, "total_litres": 1343, "anchor_litres": 1343}}
        with patch.object(run, "publish_state") as publish, patch.object(run, "update_precise_consumption"):
            run.publish_consumption(history, "t", "water")
        bodies = {call.args[0].rsplit("/", 1)[-1]: call.args[1] for call in publish.call_args_list}
        litre = bodies[run.LITRE_ENTITY]
        self.assertEqual(litre["state"], "1343")
        self.assertEqual(litre["attributes"]["unit_of_measurement"], "L")
        self.assertEqual(litre["attributes"]["state_class"], "total_increasing")

    def test_gas_gets_no_litre_sensor(self):
        history = {"consumption": {"timestamp": START, "total_litres": 1343, "anchor_litres": 1343}}
        with patch.object(run, "publish_state") as publish, patch.object(run, "update_precise_consumption"):
            run.publish_consumption(history, "t", "gas")
        self.assertNotIn(run.LITRE_ENTITY, [call.args[0].rsplit("/", 1)[-1] for call in publish.call_args_list])
