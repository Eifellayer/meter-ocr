"""0.7.3: a remembered frame belongs to the picture as it was turned when it was found."""

from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import setup_store


RULES = {"integer_digits": 5, "fraction_digits": 0, "decimals": 0, "polarity": "auto", "meter_display": "rollers"}
SOURCE = {"mode": "camera", "camera": "camera.test"}


class TurnedPicture(TestCase):
    def store(self):
        return setup_store.SetupStore.__new__(setup_store.SetupStore)

    def test_orientation_is_empty_for_an_unturned_picture(self):
        self.assertEqual(setup_store.picture_orientation(RULES), [])
        self.assertEqual(setup_store.picture_orientation({**RULES, "image_rotation": 0, "image_mirrored": False}), [])
        self.assertEqual(setup_store.picture_orientation({**RULES, "image_rotation": 90}), [90, False])
        self.assertEqual(setup_store.picture_orientation({**RULES, "image_mirrored": True}), [0, True])

    def test_known_good_frame_is_not_reused_after_a_turn(self):
        store = self.store()
        plain = store.known_good_scope(RULES, SOURCE)
        self.assertEqual(plain, store.known_good_scope({**RULES, "image_rotation": 0}, SOURCE),
                         "frames remembered before this version stay valid")
        turned = store.known_good_scope({**RULES, "image_rotation": 90}, SOURCE)
        self.assertNotEqual(plain, turned)
        self.assertNotEqual(turned, store.known_good_scope({**RULES, "image_rotation": 270}, SOURCE))
        self.assertNotEqual(plain, store.known_good_scope({**RULES, "image_mirrored": True}, SOURCE))
        self.assertNotEqual(store.legacy_known_good_scope(RULES, SOURCE),
                            store.legacy_known_good_scope({**RULES, "image_rotation": 90}, SOURCE))

    def test_candidates_are_not_reused_after_a_turn(self):
        store = self.store()
        plain = store.candidate_scope((RULES, SOURCE), None, False, False)
        self.assertEqual(plain, store.candidate_scope(({**RULES, "image_rotation": 0}, SOURCE), None, False, False))
        self.assertNotEqual(plain, store.candidate_scope(({**RULES, "image_rotation": 90}, SOURCE), None, False, False))
