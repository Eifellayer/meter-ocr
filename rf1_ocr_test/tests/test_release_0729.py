"""0.7.29: the coarsest pointer dial follows from the stored total, an unreadable last roller from the pointers.

The case of 15.12.: the water meter stood at 503.9126 m³. A shower took the reading to about
503.985; there the last roller stood between 3 and 4 for hours and every check ended unclear
("0050?"), so the pointers were not looked at. The one check that did read the rollers found
three of four pointers (the coarsest lies in the shadow) and left the decimals out. The reading
stayed at 503.9126 until the evening and then jumped by 86 litres.
"""

import io
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pointer_dials  # noqa: E402
import run  # noqa: E402

WATER = {"meter_kind": "water", "fraction_digits": 0, "max_flow_lph": 1500, "rotation": 65}
STAMP = 1_797_340_000.0
CENTRES = [[100, 100], [160, 110], [220, 130], [280, 160]]


def picture():
    with io.BytesIO() as buffer:
        Image.new("RGB", (64, 48), "white").save(buffer, "JPEG")
        return buffer.getvalue()


def seen(digits, centres):
    """What ``read_pointers`` returns for the dials at ``centres``."""
    values = [digit + .4 for digit in digits]
    return {"digits": list(digits), "fraction": sum(d / 10 ** (i + 1) for i, d in enumerate(digits)),
            "mismatch": .5, "values": values, "centres": [tuple(c) for c in centres], "clockwise": True,
            "layout": {"reversed": False, "turn": "clockwise"}}


def history(total=503.9126, **more):
    return {"pointer_reading": {"total": total, "at": STAMP - 800, "accepted_time": STAMP - 800, "dials": 4,
                                "centres": CENTRES, "search": run.POINTER_SEARCH,
                                "layout_votes": {"0:clockwise": 5}, **more}}


class Coarsest(TestCase):
    def test_case_of_15_december(self):
        result = pointer_dials.with_coarsest(seen([8, 4, 8], CENTRES[1:]), 503.9126)
        self.assertEqual(result["digits"], [9, 8, 4, 8])
        self.assertEqual(result["fraction"], .9848)
        self.assertFalse(result["crossed"])
        self.assertEqual(result["seen"]["digits"], [8, 4, 8])

    def test_a_trace_lower_keeps_the_number(self):
        result = pointer_dials.with_coarsest(seen([1, 2, 3], CENTRES[1:]), 503.9126)
        self.assertEqual((result["fraction"], result["crossed"]), (.9123, False))

    def test_next_number_is_marked(self):
        result = pointer_dials.with_coarsest(seen([0, 2, 7], CENTRES[1:]), 503.0986)
        self.assertEqual((result["digits"][0], result["fraction"], result["crossed"]), (1, .1027, True))

    def test_past_the_full_cubic_metre(self):
        result = pointer_dials.with_coarsest(seen([0, 0, 9], CENTRES[1:]), 503.9986)
        self.assertEqual((result["digits"][0], result["fraction"], result["crossed"]), (0, .0009, True))

    def test_never_ahead(self):
        # Much more than a tenth may have run unseen: the smallest fitting reading is taken.
        for previous, digits in ((503.2, [5, 0, 0]), (503.9126, [9, 9, 9]), (0.0, [0, 0, 1])):
            result = pointer_dials.with_coarsest(seen(digits, CENTRES[1:]), previous)
            total = int(previous) + result["fraction"] + (1 if result["fraction"] < previous % 1 - .5 else 0)
            self.assertLess(total - previous, .1 + 1e-9)
            self.assertGreaterEqual(total - previous, -pointer_dials.COARSEST_TOLERANCE - 1e-9)

    def test_nothing_without_a_stored_total(self):
        self.assertIsNone(pointer_dials.with_coarsest(seen([1, 2, 3], CENTRES[1:]), None))
        self.assertIsNone(pointer_dials.with_coarsest(None, 503.9))

    def test_which_dials_were_found(self):
        self.assertTrue(pointer_dials.trailing_dials(CENTRES[1:], CENTRES))
        self.assertFalse(pointer_dials.trailing_dials(CENTRES[:3], CENTRES))
        self.assertFalse(pointer_dials.trailing_dials([CENTRES[0], CENTRES[1], CENTRES[3]], CENTRES))
        self.assertFalse(pointer_dials.trailing_dials(CENTRES[2:], CENTRES))
        self.assertFalse(pointer_dials.trailing_dials(CENTRES[1:], None))

    def test_waiting_reading_is_confirmed_by_the_next(self):
        known = {"total": 503.0986, "at": STAMP}
        accepted, known = pointer_dials.settle(503.1027, known, STAMP + 800, step=0.0)
        self.assertFalse(accepted)
        accepted, known = pointer_dials.settle(503.1026, known, STAMP + 1600, step=0.0, back=.0005)
        self.assertTrue(accepted)
        self.assertEqual(known["total"], 503.1027)


class ReadDials(TestCase):
    def read(self, found, known):
        with patch.object(pointer_dials, "find_pointers", return_value=[]), \
                patch.object(pointer_dials, "read_pointers", return_value=found):
            run._dial_readings.clear()
            return run.read_dials(known, picture(), WATER)["result"]

    def test_coarsest_dial_is_worked_out(self):
        result = self.read(seen([8, 4, 8], CENTRES[1:]), history())
        self.assertEqual(result["fraction"], .9848)
        self.assertTrue(result["completed"])

    def test_a_dial_missing_in_between_is_not_guessed(self):
        result = self.read(seen([9, 8, 8], [CENTRES[0], CENTRES[1], CENTRES[3]]), history())
        self.assertEqual(result["digits"], [9, 8, 8])
        self.assertNotIn("completed", result)

    def test_all_dials_found_stay_as_read(self):
        result = self.read(seen([9, 8, 4, 8], CENTRES), history())
        self.assertNotIn("completed", result)

    def test_readings_of_an_earlier_search_are_not_used(self):
        known = history()
        known["pointer_reading"]["search"] = run.POINTER_SEARCH - 1
        self.assertNotIn("completed", self.read(seen([8, 4, 8], CENTRES[1:]), known))


class UnreadableRoller(TestCase):
    def check(self, reading, result, known=None, captured=STAMP):
        with patch.object(run, "read_dials", return_value={"result": result}), \
                patch.object(run.debug_log, "record") as record:
            answer = run.rollers_by_pointers(known or history(), b"picture", WATER, reading, captured)
        return answer, [call.kwargs.get("how") for call in record.call_args_list]

    def completed(self, digits, previous=503.9126):
        return pointer_dials.with_coarsest(seen(digits, CENTRES[1:]), previous)

    def test_case_of_15_december(self):
        (reading, note), how = self.check("0050?", self.completed([8, 4, 8]))
        self.assertEqual(reading, "00503")
        self.assertIn("0050? -> 00503", note)
        self.assertEqual(how, ["filled"])

    def test_first_and_last_roller_unreadable(self):
        self.assertEqual(self.check("?050?", self.completed([8, 4, 8]))[0][0], "00503")

    def test_all_four_dials_past_the_full_cubic_metre(self):
        (reading, _), _ = self.check("0050?", seen([0, 0, 0, 9], CENTRES), history(503.9986))
        self.assertEqual(reading, "00504")

    def test_rollers_that_were_read_must_agree(self):
        (reading, note), how = self.check("0051?", self.completed([8, 4, 8]))
        self.assertEqual((reading, note), ("0051?", None))
        self.assertEqual(how, ["unreadable_rollers_differ"])

    def test_large_step_is_not_filled(self):
        (reading, _), how = self.check("0050?", seen([2, 0, 0, 0], CENTRES), history(503.05))
        self.assertEqual(reading, "0050?")
        self.assertEqual(how, ["unreadable_large_step"])

    def test_unconfirmed_next_number_is_not_used(self):
        (reading, _), how = self.check("0050?", self.completed([0, 2, 7], 503.0986), history(503.0986))
        self.assertEqual(reading, "0050?")
        self.assertEqual(how, ["unreadable_no_pointers"])

    def test_without_pointers_it_stays_unreadable(self):
        self.assertEqual(self.check("0050?", None)[0], ("0050?", None))
        self.assertEqual(self.check("0050?", seen([8, 4, 8], CENTRES[1:]))[0], ("0050?", None))

    def test_other_unreadable_readings_are_left_alone(self):
        for reading in ("005?3", "0????", "?????", "0050?.1", "???5?"):
            with patch.object(run, "read_dials") as read:
                self.assertEqual(run.rollers_by_pointers(history(), b"p", WATER, reading, STAMP), (reading, None))
            read.assert_not_called()

    def test_gas_meter_is_left_alone(self):
        rules = {**WATER, "meter_kind": "gas"}
        self.assertEqual(run.rollers_by_pointers(history(), b"p", rules, "0050?", STAMP), ("0050?", None))


class PointerReading(TestCase):
    def read(self, known, found, reading="00503"):
        published, records = {}, []
        with patch.object(pointer_dials, "find_pointers", return_value=[]), \
                patch.object(pointer_dials, "read_pointers", return_value=found), \
                patch.object(pointer_dials, "picture", return_value=None), \
                patch.object(run.debug_log, "record", side_effect=lambda **kw: records.append(kw)):
            run._dial_readings.clear()
            note = run.pointer_reading(known, picture(), WATER, reading, "token", "2026-12-15T18:02:22+01:00",
                                       publish=lambda url, body, token: published.update(
                                           {url.rsplit("/", 1)[-1]: body}))
        return note, published, records

    def test_case_of_15_december(self):
        known = history()
        note, published, records = self.read(known, seen([8, 4, 8], CENTRES[1:]))
        self.assertEqual(note, "Mit Zeigern: 503.9848 m³.")
        self.assertEqual(published[run.PRECISE_ENTITY]["state"], "503.9848")
        self.assertTrue(published[run.PRECISE_ENTITY]["attributes"]["coarsest_from_stored"])
        self.assertEqual(known["pointer_reading"]["total"], 503.9848)
        self.assertEqual(records[0]["state"], "gröbster Zeiger ergänzt")
        # The places of the four dials stay as they were found.
        self.assertEqual(known["pointer_reading"]["centres"], CENTRES)
        self.assertEqual(known["pointer_reading"]["dials"], 4)

    def test_next_number_waits_for_the_next_reading(self):
        known = history(503.0986)
        note, published, _ = self.read(known, seen([0, 2, 7], CENTRES[1:]))
        self.assertIn("wartet auf die Bestätigung", note)
        self.assertNotIn(run.PRECISE_ENTITY, published)
        self.assertEqual(known["pointer_reading"]["total"], 503.0986)
        note, published, _ = self.read(known, seen([0, 2, 8], CENTRES[1:]))
        self.assertEqual(published[run.PRECISE_ENTITY]["state"], "503.1028")

    def test_one_misread_finer_pointer_does_not_run_ahead(self):
        known = history(503.9330)
        self.read(known, seen([1, 3, 0], CENTRES[1:]))          # the 0.01 dial read 1 instead of 3
        self.assertEqual(known["pointer_reading"]["total"], 503.9330)
        note, published, _ = self.read(known, seen([3, 4, 0], CENTRES[1:]))
        self.assertEqual(published[run.PRECISE_ENTITY]["state"], "503.9340")

    def test_standing_water_does_not_creep_or_fall(self):
        known = history(503.9126, published=503.9126)
        for digits in ([1, 2, 5], [1, 2, 7], [1, 2, 6]):
            _, published, _ = self.read(known, seen(digits, CENTRES[1:]))
            self.assertEqual(published[run.PRECISE_ENTITY]["state"], "503.9126")

    def test_missing_dial_in_between_is_logged_as_incomplete(self):
        known = history()
        note, published, records = self.read(known, seen([9, 8, 8], [CENTRES[0], CENTRES[1], CENTRES[3]]))
        self.assertIn("nicht alle Zeiger erkannt", note)
        self.assertEqual(records[0]["state"], "Zeiger unvollständig")
        self.assertNotIn(run.PRECISE_ENTITY, published)

    def test_all_dials_are_logged_as_complete(self):
        _, published, records = self.read(history(), seen([9, 1, 2, 7], CENTRES))
        self.assertEqual(records[0]["state"], "vollständig")
        self.assertFalse(published[run.PRECISE_ENTITY]["attributes"]["coarsest_from_stored"])
