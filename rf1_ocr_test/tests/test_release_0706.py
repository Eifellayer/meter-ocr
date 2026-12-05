"""0.7.6: large camera pictures - search on the working size, digits from the full picture."""

import io
from pathlib import Path
import sys
from unittest import TestCase

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import known_window
import run


def camera_jpeg(size, mark=None):
    image = Image.new("RGB", size, (90, 90, 90))
    if mark is not None:
        ImageDraw.Draw(image).rectangle(mark, fill=(250, 250, 250))
    with io.BytesIO() as buffer:
        image.save(buffer, "JPEG", quality=95)
        return buffer.getvalue()


class WorkingPicture(TestCase):
    def test_small_pictures_stay_as_they_are(self):
        content = camera_jpeg((800, 600))
        self.assertIs(run.working_picture(content), content)
        self.assertEqual(run.working_picture(b"kein Bild"), b"kein Bild")

    def test_large_picture_is_reduced_and_its_full_picture_remembered(self):
        reduced = run.working_picture(camera_jpeg((1600, 1200)))
        with Image.open(io.BytesIO(reduced)) as frame:
            frame.load()
        self.assertEqual(frame.size, (800, 600))
        self.assertEqual(run.detail_picture(frame).size, (1600, 1200))
        self.assertEqual(run.detail_picture(frame.convert("RGB")).size, (1600, 1200),
                         "a converted copy is still the same picture")
        self.assertIsNone(run.detail_picture(frame.crop((0, 0, 100, 100))), "a cut-out is another picture")
        self.assertIsNone(run.detail_picture(Image.new("RGB", (800, 600))))

    def test_upright_pictures_keep_their_shape(self):
        with Image.open(io.BytesIO(run.working_picture(camera_jpeg((1200, 1600))))) as frame:
            self.assertEqual(frame.size, (600, 800))

    def test_register_is_cut_from_the_full_picture(self):
        # A white field at 400..800 x 300..500 of the full picture = 200..400 x 150..250 of the work size.
        reduced = run.working_picture(camera_jpeg((1600, 1200), mark=(400, 300, 799, 499)))
        with Image.open(io.BytesIO(reduced)) as frame:
            frame.load()
        boxes = known_window.uniform_boxes((0, 0, 1000, 1000), 5)
        register, width, whole, fraction, kind = run.select_register(
            frame, None, (200, 150, 400, 250), 200, 0, 5, 0, digit_boxes=boxes)
        self.assertEqual(register.size, (400, 200), "twice the working size: cut from the full picture")
        self.assertEqual((width, len(whole), len(fraction), kind), (400, 5, 0, "manual"))
        self.assertGreater(min(register.convert("L").resize((1, 1)).getpixel((0, 0)), 255), 235)
        plain = Image.new("RGB", (800, 600))
        self.assertEqual(run.select_register(plain, None, (200, 150, 400, 250), 200, 0, 5, 0,
                                             digit_boxes=boxes)[0].size, (200, 100))

    def test_only_a_few_full_pictures_are_kept(self):
        for shade in range(run.DETAIL_KEEP + 3):
            run.working_picture(camera_jpeg((1000 + shade * 8, 750)))
        self.assertLessEqual(len(run._detail_pictures), run.DETAIL_KEEP)

    def test_capture_passes_through_the_working_size(self):
        picture, drawn, sample = run.mirror_capture((camera_jpeg((1600, 1200)), None, {"x": 1}), {})
        with Image.open(io.BytesIO(picture)) as frame:
            self.assertEqual(frame.size, (800, 600))
        self.assertEqual((drawn, sample), (None, {"x": 1}))
        turned, _, _ = run.mirror_capture((camera_jpeg((1600, 1200)), None, {}), {"image_rotation": 90})
        with Image.open(io.BytesIO(turned)) as frame:
            self.assertEqual(frame.size, (600, 800))
        overlay = camera_jpeg((1600, 1200))
        kept, drawn, _ = run.mirror_capture((camera_jpeg((1600, 1200)), overlay, {}), {})
        with Image.open(io.BytesIO(kept)) as frame:
            self.assertEqual(frame.size, (1600, 1200), "a picture with a drawn overlay keeps its size")
        self.assertIsNone(run.mirror_capture(None, {}))


class SetupRules(TestCase):
    def test_picture_is_only_turned_while_no_counter_is_found(self):
        source = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")
        self.assertIn("and not attempt.shortlist", source)

    def test_two_matching_digits_start_the_close_search(self):
        calls = []

        def read(rect, turn=0):
            calls.append((rect, turn))
            return "?0501" if rect[3] - rect[1] <= 240 else "??50?"

        rect, turn, text, _ = known_window.search((100, 330, 900, 620), ("00501", "00502"), read,
                                                  deadline=1, clock=lambda: 0)
        self.assertEqual(text, "?0501")
        self.assertLessEqual(len(calls), 3)
