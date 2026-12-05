"""0.7.9: the meter is described with three questions, large buttons and the camera picture."""

from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import i18n

ROOT = Path(__file__).resolve().parents[1]
PANEL = (ROOT / "panel.py").read_text(encoding="utf-8")
RUN = (ROOT / "run.py").read_text(encoding="utf-8")


class Questions(TestCase):
    def test_three_questions_with_buttons(self):
        for text in ("1. Was für ein Zähler ist es?", "2. Wie zeigt er den Stand an?", "3. Wie viele Ziffern zeigt er?"):
            self.assertEqual(PANEL.count(text), 1, text)
            self.assertIn(text, i18n.EN_UI)
        for field, values in (("meter_kind", ("gas", "water", "electricity")),
                              ("meter_display", ("rollers", "mixed", "digital"))):
            start = PANEL.index(f'<div class="choice-row" data-choice="{field}">')
            row = PANEL[start:PANEL.index("</div>", start)]
            for value in values:
                self.assertIn(f'class="choice" data-value="{value}"', row)
            self.assertIn(f'<select name="{field}" hidden>', PANEL, "the form still sends the choice")

    def test_camera_picture_is_shown_beside_the_digit_count(self):
        self.assertIn('<img id="wizard-count-image"', PANEL)
        self.assertIn('<button type="button" id="wizard-count-load">Kamerabild laden</button>', PANEL)
        self.assertIn("if (event.target.closest('.setup-next, .setup-back')) setTimeout(opened, 150);", PANEL,
                      "loaded by itself when the step opens")
        self.assertLess(PANEL.index('id="wizard-count-image"'), PANEL.index('<select name="integer_digits">'))

    def test_rollers_with_dials_are_preset_without_decimals(self):
        self.assertIn("(display.value === 'mixed' || kind.value === 'water') && display.value !== 'digital'", PANEL)

    def test_button_texts_are_translated_as_whole_buttons(self):
        for german in ("<strong>Wasser</strong>", "<strong>Strom</strong>", "<strong>Digitalanzeige</strong>",
                       "<strong>Rollen und kleine Zeiger</strong>", "<strong>Ziffernrollen</strong>"):
            self.assertIn(german, i18n.EN_UI)
            self.assertIn(german, PANEL)
        self.assertNotIn("Wasser", i18n.EN_UI, "a bare word would be replaced inside other words")

    def test_places_without_a_trace_are_dropped(self):
        self.assertIn("elif best < 2 and layout in attempt.window_scan:", RUN)
