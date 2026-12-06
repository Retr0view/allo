"""Check the two native axes in the distributed fonts."""
from pathlib import Path
import unittest

import freetype
import numpy as np
from fontTools.ttLib import TTFont

from scan_counter_visibility import render


class ProfileAxisTest(unittest.TestCase):
    def test_length_interpolates_between_distinct_outlines(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                location = dict(FLAR=100, CHSL=100, ROND=33, wght=640)
                samples = [font.getGlyphSet(location={**location, "FLEN": value})["E"]
                           for value in (0, 50, 100)]
                short, middle, long = [np.asarray(g._getGlyphInstance().coordinates) for g in samples]
                self.assertGreater(np.abs(long - short).max(), 50)
                np.testing.assert_allclose(middle, (short + long) / 2, atol=1)
                self.assertEqual(len({g.width for g in samples}), 1)

    def test_exposure_changes_ink_at_fixed_advances(self):
        names = ("CarvedStudy.ttf", "CarvedStudyShort.ttf")
        for filename in names:
            face = freetype.Face(str(Path(__file__).with_name(filename)))
            face.set_pixel_sizes(0, 104)
            axes = face.get_variation_info().axes
            exposure = next(a for a in axes if a.tag == "EXPO")
            self.assertEqual((exposure.minimum, exposure.default, exposure.maximum), (-100, 0, 100))
            for weight in (100, 400, 900):
                ink, advances = [], []
                for value in (-100, -50, 0, 50, 100):
                    location = dict(wght=weight, FLAR=100, CHSL=100, EXPO=value)
                    face.set_var_design_coords(tuple(location.get(a.tag, a.default) for a in axes))
                    area = 0
                    widths = []
                    for char in "Ensór@8.%":
                        _, _, mask = render(face, face.get_char_index(ord(char)))
                        area += int(mask.sum())
                        widths.append(face.glyph.linearHoriAdvance)
                    ink.append(area)
                    advances.append(widths)
                with self.subTest(font=filename, weight=weight):
                    self.assertTrue(all(a > b for a, b in zip(ink, ink[1:])))
                    self.assertLess(ink[-1], ink[2] * .12)
                    self.assertTrue(all(widths == advances[0] for widths in advances))
