"""0.6.8: Die zusätzlichen Leser (Rollen- und Zeilen-Leser) ergänzen unklare Ziffern für alle."""

import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import auto_rules  # noqa: E402
import experiments  # noqa: E402


class ExtraReadersTests(unittest.TestCase):
    def test_on_without_experimental_functions(self):
        self.assertTrue(experiments.extra_readers_active({"experiments_enabled": False}))
        self.assertTrue(experiments.extra_readers_active({}))
        self.assertFalse(experiments.extra_readers_active({"extra_readers_enabled": False}))
        self.assertFalse(experiments.extra_readers_active(None))

    def test_no_longer_an_experiment(self):
        self.assertNotIn("reader_fill", experiments.EXPERIMENTS)
        self.assertNotIn("reader_fill", auto_rules.valid_experiments({"reader_fill": True}))

    def test_fresh_and_old_installations_have_it_on(self):
        options = {"vergleich_nachkommastellen": 2, "ocr_versuche": 3, "ausschnitt": "0,0,1,1",
                   "vorkomma_breite": 0.6}
        self.assertIs(auto_rules.default_rules(options)["extra_readers_enabled"], True)
        source = (APP / "auto_rules.py").read_text(encoding="utf-8")
        self.assertIn('saved_rules.get("extra_readers_enabled") is not False', source)

    def test_the_check_uses_the_switch(self):
        source = (APP / "run.py").read_text(encoding="utf-8")
        self.assertIn("experiments.extra_readers_active(active_rules)", source)
        self.assertNotIn('shadow_active(active_rules, "reader_fill")', source)

    def test_settings_offer_the_switch_and_keep_it_when_missing(self):
        source = (APP / "panel.py").read_text(encoding="utf-8")
        self.assertIn('name="extra_readers_enabled"', source)
        self.assertIn('field("extra_readers_option_present") == "1"', source)


if __name__ == "__main__":
    unittest.main()
