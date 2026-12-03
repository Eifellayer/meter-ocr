"""0.5.61: the fields of the settings forms are rows of one grouped list."""

import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import panel  # noqa: E402

FORMS = ("#source-form", ".notification-form", "#fallback-form", "#auto-settings-grid")


class FormListTests(unittest.TestCase):
    def setUp(self):
        self.style = panel.PAGE.split("</style>")[1].split("0.5.61:", 1)[1]

    def test_every_settings_form_is_one_grouped_list(self):
        self.assertIn(",".join(FORMS) + ",#pulse-form,#gas-price-settings .energy-factors{{display:grid;grid-template-columns:minmax(0,1fr)", self.style)
        self.assertIn("border-radius:var(--radius);background:var(--surface-2);overflow:hidden", self.style)

    def test_rows_are_tall_and_divided(self):
        self.assertIn("min-height:3.75rem;margin:0;padding:.65rem .95rem;border:0;border-bottom:1px solid var(--edge)",
                      self.style)

    def test_hidden_rows_stay_hidden(self):
        # The rows get an explicit display, which would otherwise override the hidden attribute.
        self.assertIn("#source-form > [hidden],.notification-form > [hidden],#fallback-form > [hidden],"
                      "#auto-settings-grid > [hidden],#pulse-form > [hidden],#gas-price-settings .energy-factors > [hidden]{{display:none}}", self.style)

    def test_wide_panels_put_label_and_field_side_by_side(self):
        self.assertIn("#settings{{container-type:inline-size}}", self.style)
        self.assertIn("@container (min-width:36rem)", self.style)

    def test_the_forms_and_their_fields_are_unchanged(self):
        for marker in ('<form method="post" action="bildquelle" id="source-form">',
                       '<form class="notification-form" method="post" action="benachrichtigungen">',
                       '<form method="post" action="fallback" id="fallback-form">',
                       '<div class="settings-grid" id="auto-settings-grid">'):
            self.assertIn(marker, panel.PAGE)


if __name__ == "__main__":
    unittest.main()
