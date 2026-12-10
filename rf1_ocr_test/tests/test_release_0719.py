"""0.7.19: water meters with pointer dials count reading and consumption to the litre."""

from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import consumption  # noqa: E402
import run  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def counter(total, anchor):
    return {"total_litres": total, "anchor_litres": anchor, "source": ["camera.x"]}


class ConsumptionToTheLitre(TestCase):
    def test_starts_at_the_roller_total_and_then_counts_litres(self):
        total, state = consumption.precise_total(counter(3000, 501000), 501558, None)
        self.assertEqual((total, state["base"]), (3000, 558))
        total, state = consumption.precise_total(counter(3000, 501000), 501570, state)
        self.assertEqual(total, 3012)

    def test_roller_step_does_not_jump(self):
        _total, state = consumption.precise_total(counter(0, 501000), 501558, None)
        total, state = consumption.precise_total(counter(0, 501000), 501990, state)
        self.assertEqual(total, 432)
        total, state = consumption.precise_total(counter(1000, 502000), 502004, state)
        self.assertEqual(total, 446)

    def test_roller_read_early_waits_for_the_pointers(self):
        _total, state = consumption.precise_total(counter(0, 501000), 501900, None)
        total, state = consumption.precise_total(counter(0, 501000), 501950, state)
        self.assertEqual(total, 50)
        # The roller already shows 502, the pointers still stand at ,96.
        total, state = consumption.precise_total(counter(1000, 502000), 501960, state)
        self.assertEqual(total, 60)

    def test_never_falls_and_keeps_the_value_without_pointers(self):
        _total, state = consumption.precise_total(counter(0, 501000), 501100, None)
        total, state = consumption.precise_total(counter(0, 501000), 501300, state)
        self.assertEqual(total, 200)
        total, state = consumption.precise_total(counter(0, 501000), 501250, state)
        self.assertEqual(total, 200)
        total, state = consumption.precise_total(counter(0, 501000), None, state)
        self.assertEqual(total, 200)

    def test_old_pointer_reading_after_a_roller_step_follows_the_rollers(self):
        _total, state = consumption.precise_total(counter(0, 501000), 501100, None)
        total, state = consumption.precise_total(counter(0, 501000), 501400, state)
        self.assertEqual(total, 300)
        # Rollers at 502, the pointers were last read at 501,4: that reading no longer belongs.
        total, state = consumption.precise_total(counter(1000, 502000), 501400, state)
        self.assertEqual(total, 900)
        total, state = consumption.precise_total(counter(1000, 502000), 502020, state)
        self.assertEqual(total, 920)

    def test_without_pointers_the_rollers_count(self):
        self.assertEqual(consumption.precise_total(counter(5000, 501000), None, None), (None, None))
        self.assertEqual(consumption.precise_total(counter(5000, 501000), 777123, None), (None, None))
        self.assertEqual(consumption.precise_total({"total_litres": 1}, 501100, None), (None, None))
        self.assertEqual(consumption.counted_litres({"consumption": counter(5000, 501000)}), 5000)

    def test_new_roller_total_starts_again(self):
        _total, state = consumption.precise_total(counter(40000, 501000), 501100, None)
        total, state = consumption.precise_total(counter(0, 501000), 501200, state)
        self.assertEqual(total, 0)


class SensorsWithPointers(TestCase):
    def history(self, total=501.558, accepted=100.0):
        return {"consumption": counter(0, 501000),
                "pointer_reading": {"total": total, "search": run.POINTER_SEARCH, "dials": 4,
                                    "accepted_time": accepted},
                "standalone_reading": {"camera": "camera.x", "reading": "00501", "decimals": 0,
                                       "integer_digits": 5, "image_time": 100.0},
                "check_status": "ocr_only"}

    def published(self, history, kind="water"):
        sent = {}
        with patch.object(run, "publish_state", lambda url, payload, token: sent.update({url.rsplit("/", 1)[1]: payload})):
            run.publish_standalone(history, "camera.x", "T", kind)
            run.publish_consumption(history, "T", kind)
        return sent

    def test_consumption_and_reading_follow_the_pointers(self):
        history = self.history()
        sent = self.published(history)
        self.assertEqual(sent[run.CONSUMPTION_ENTITY]["state"], "0")
        self.assertEqual(sent[run.OCR_ENTITY]["state"], "501.5580")
        self.assertEqual(sent[run.OCR_ENTITY]["attributes"]["rollers"], "00501")
        history["pointer_reading"].update(total=501.5712, accepted_time=200.0)
        sent = self.published(history)
        self.assertEqual(sent[run.CONSUMPTION_ENTITY]["state"], "0.013")
        self.assertEqual(sent[run.OCR_ENTITY]["state"], "501.5712")

    def test_reading_does_not_step_back_when_the_pointers_are_missing(self):
        history = self.history()
        self.published(history)
        # A newer roller reading without pointers.
        history["standalone_reading"]["image_time"] = 500.0
        self.assertEqual(self.published(history)[run.OCR_ENTITY]["state"], "501.5580")
        history["standalone_reading"].update(reading="00502", image_time=900.0)
        history["consumption"].update(total_litres=1000, anchor_litres=502000)
        sent = self.published(history)
        self.assertEqual(sent[run.OCR_ENTITY]["state"], "502.0000")
        self.assertEqual(sent[run.CONSUMPTION_ENTITY]["state"], "0.442")

    def test_image_times_as_text_are_compared_too(self):
        history = self.history(accepted="2026-12-10T06:31:21+01:00")
        history["standalone_reading"]["image_time"] = "2026-12-10T06:30:00+01:00"
        self.assertEqual(self.published(history)[run.OCR_ENTITY]["state"], "501.5580")
        # The rollers were read again later and moved on; the older pointer reading does not hold them back.
        history["standalone_reading"].update(reading="00502", image_time="2026-12-10T09:00:00+01:00")
        self.assertEqual(self.published(history)[run.OCR_ENTITY]["state"], "502.0000")

    def test_gas_meter_is_untouched(self):
        history = self.history()
        sent = self.published(history, "gas")
        self.assertEqual(sent[run.OCR_ENTITY]["state"], "00501")
        self.assertNotIn("rollers", sent[run.OCR_ENTITY]["attributes"])
        self.assertNotIn("precise_consumption", history)

    def test_pointers_of_an_earlier_search_do_not_count(self):
        history = self.history()
        history["pointer_reading"]["search"] = run.POINTER_SEARCH - 1
        sent = self.published(history)
        self.assertEqual(sent[run.OCR_ENTITY]["state"], "00501")
        self.assertNotIn("precise_consumption", history)

    def test_periods_use_the_litres(self):
        history = self.history()
        zone = run.ZoneInfo("Europe/Berlin")
        now = 1796900000.0
        run.gas_period_values(history, {"meter_kind": "water"}, now, zone)
        history["pointer_reading"].update(total=501.5712)
        values, changed = run.gas_period_values(history, {"meter_kind": "water"}, now + 60, zone)
        self.assertTrue(changed)
        self.assertEqual(values["day"]["litres"], 13)

    def test_statistics_kept_after_reset_keep_the_litres(self):
        history = self.history()
        self.published(history)
        self.assertIn("precise_consumption", run.factory_reset_history(history, True))
        self.assertEqual(run.factory_reset_history(history), {})

    def test_water_costs(self):
        rules = {"meter_kind": "water", "water_fresh_price": 2.0, "water_waste_price": 3.0,
                 "water_fresh_base": 36.5, "water_waste_base": 36.5, "gas_work_price": 10.0}
        self.assertEqual(consumption.water_prices(rules), (5.0, 73.0))
        self.assertEqual(consumption.water_prices({"water_fresh_base": 50}), (None, None))
        zone = run.ZoneInfo("Europe/Berlin")
        now = 1796900000.0  # 2026-12-10, day 344 of a year with 365 days
        state, _changed = consumption.update_periods(None, 1000, now, zone)
        values = consumption.period_costs(state, 3500, now, zone, rules)
        self.assertEqual(values["day"]["litres"], 2500)
        self.assertEqual(values["day"]["cost"], round(2.5 * 5 + 73 / 365, 2))
        self.assertIsNone(values["day"]["kwh"])
        payloads = run.period_sensor_payloads(values, rules, zone)
        cost = payloads[f"sensor.{run.NAMESPACE}_wasserkosten_heute"]
        self.assertEqual(cost["attributes"]["abwasser_eur_m3"], 3.0)
        self.assertFalse(any("gaskosten" in entity or entity.endswith("_kwh") for entity in payloads))
        # Only the fees, no price per cubic metre: no costs.
        self.assertIsNone(consumption.period_costs(state, 3500, now, zone,
                                                   {"meter_kind": "water", "water_fresh_base": 50})["day"]["cost"])
        # A gas meter keeps its bill.
        gas = consumption.period_costs(state, 3500, now, zone, {"kwh_conversion_factor": 10.0, "gas_work_price": 10.0,
                                                               "water_fresh_price": 2.0})
        self.assertEqual(gas["day"]["cost"], 2.5)
        self.assertIn(f"sensor.{run.NAMESPACE}_gaskosten_heute", run.period_sensor_payloads(gas, {}, zone))

    def test_price_step_follows_the_kind_of_meter(self):
        import auto_rules
        import i18n
        import panel
        source = (ROOT / "panel.py").read_text(encoding="utf-8")
        for name in consumption.WATER_PRICE_KEYS:
            self.assertEqual(source.count(f'<input name="{name}"'), 2, name)
        self.assertIn('<div id="wizard-water-prices" {water_prices_hidden}>', source)
        self.assertIn("waterPrices.hidden = kind.value !== 'water';", source)
        old = {"water_fresh_price": 2.0, "water_waste_base": 90.0}
        kept = panel.wizard_energy_factors(lambda key, default=None: default, old)
        self.assertEqual((kept["water_fresh_price"], kept["water_waste_base"]), (2.0, 90.0))
        sent = panel.wizard_energy_factors(
            lambda key, default=None: {"water_fresh_price": "2,25", "water_waste_price": ""}.get(key, default), old)
        self.assertEqual((sent["water_fresh_price"], sent["water_waste_price"]), (2.25, None))
        with self.assertRaises(ValueError):
            panel.wizard_energy_factors(lambda key, default=None: {"water_waste_price": "abc"}.get(key, default), old)
        english = i18n.translate_page(source)
        for text in ("Frischwasser", "Abwasser", "Grundgebühr", "Gebührensatzung"):
            self.assertNotIn(text, english, text)
        self.assertIn("Fresh water (€/m³)", english)

    def test_texts(self):
        panel = (ROOT / "panel.py").read_text(encoding="utf-8")
        self.assertNotIn("Zeiger (Schattenmodus)", panel)
        self.assertIn("## 0.7.19", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
