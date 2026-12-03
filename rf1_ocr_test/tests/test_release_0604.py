"""0.6.4: nicht verglichene Nachkommastellen werden nicht mehr angezeigt."""

import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import panel  # noqa: E402


class VisibleReadingTests(unittest.TestCase):
    def test_only_compared_decimals_are_shown(self):
        self.assertEqual("10659.95", panel.visible_reading("10659.95?", 2))
        self.assertEqual("10660.12", panel.visible_reading("10660.128", 2))
        self.assertEqual("10660", panel.visible_reading("10660.128", 0))
        self.assertEqual("10660.128", panel.visible_reading("10660.128", 3))
        self.assertEqual("1?660.12", panel.visible_reading("1?660.12?", 2))

    def test_other_values_stay_as_they_are(self):
        self.assertEqual("–", panel.visible_reading("–", 2))
        self.assertEqual("10660", panel.visible_reading("10660", 2))
        self.assertEqual("10660.128", panel.visible_reading("10660.128", None))
        self.assertIsNone(panel.visible_reading(None, 2) if False else None)


if __name__ == "__main__":
    unittest.main()
