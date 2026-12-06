"""Check the two native axes in the distributed fonts."""
from pathlib import Path
import unittest

import freetype
import numpy as np
from fontTools.ttLib import TTFont

from exposure_geometry import CurveProbe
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
                for value in (-100, -50, 0, 50, 99, 100):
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
                    self.assertEqual(ink[-1], 0)
                    self.assertTrue(all(widths == advances[0] for widths in advances))

    def test_dark_regular_stem_reaches_reference_range(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            face = freetype.Face(str(Path(__file__).with_name(filename)))
            face.set_pixel_sizes(0, 240)
            axes = face.get_variation_info().axes
            widths = []
            for exposure in (0, -50, -100):
                location = dict(wght=400, opsz=14, ROND=50, EXPO=exposure)
                face.set_var_design_coords(tuple(location.get(a.tag, a.default) for a in axes))
                _, _, ink = render(face, face.get_char_index(ord("H")))
                row = ink[len(ink) // 4] > 127
                edges = np.flatnonzero(np.diff(np.r_[False, row, False]))
                widths.append(edges[1] - edges[0])
            self.assertTrue(1.9 < widths[1] / widths[0] < 2.3)
            self.assertTrue(2.9 < widths[2] / widths[0] < 3.4)

    def test_dark_display_master_preserves_stroke_direction(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                loc = dict(wght=900, ROND=100, opsz=32)
                base = font.getGlyphSet(location=loc)
                dark = font.getGlyphSet(location={**loc, "EXPO": -100})
                for name in ("E", "H", "at", "s", "euro"):
                    g = base[name]._getGlyphInstance()
                    before = np.asarray(g.coordinates)
                    after = np.asarray(dark[name]._getGlyphInstance().coordinates)
                    for contour in np.split(np.arange(len(before)), np.asarray(g.endPtsOfContours[:-1], int) + 1):
                        a = np.roll(before[contour], 1, axis=0) - before[contour]
                        b = np.roll(after[contour], 1, axis=0) - after[contour]
                        edges = np.linalg.norm(a, axis=1) > 2
                        with self.subTest(font=filename, glyph=name):
                            self.assertTrue(((a[edges] * b[edges]).sum(axis=1) >= 0).all())

    def test_reference_counter_trajectory(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                for name, targets in (("e", ((.31,), (.11,), (0,))),
                                      ("eight", ((.53, .48), (.35, .29), (.223, .164)))):
                    glyph = font["glyf"][name]
                    probe = CurveProbe(glyph.flags, glyph.endPtsOfContours)
                    neutral = probe.areas(np.asarray(glyph.coordinates))[1:]
                    for exposure, target in zip((-50, -75, -100), targets):
                        g = font.getGlyphSet(location={"EXPO": exposure})[name]._getGlyphInstance()
                        ratio = probe.areas(np.asarray(g.coordinates))[1:] / neutral
                        with self.subTest(font=filename, glyph=name, exposure=exposure):
                            np.testing.assert_allclose(ratio, target, atol=.023)

    def test_separated_accents_and_fraction_parts(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            face = freetype.Face(str(Path(__file__).with_name(filename)))
            face.set_pixel_sizes(0, face.units_per_EM)
            axes = face.get_variation_info().axes
            for name in ("eacute", "Aring", "udieresis", "threeeighths", "percent",
                         "guillemetleft", "zero.dot", "zero.tf.dot.ss05"):
                counts = []
                for value in (0, -50, -100):
                    face.set_var_design_coords(tuple(value if a.tag == "EXPO" else a.default for a in axes))
                    gid = face.get_name_index(name.encode("ascii"))
                    self.assertGreater(gid, 0)
                    face.load_glyph(gid, freetype.FT_LOAD_NO_HINTING)
                    shape = face.glyph.outline
                    probe = CurveProbe(shape.tags, shape.contours)
                    counts.append(probe.crossings(np.asarray(shape.points) / 64))
                with self.subTest(font=filename, glyph=name):
                    self.assertLessEqual(max(counts), counts[0])

    def test_thin_glyphs_lose_ink_through_the_last_stops(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            face = freetype.Face(str(Path(__file__).with_name(filename)))
            face.set_pixel_sizes(0, 104)
            axes = face.get_variation_info().axes
            previous = None
            for value in (75, 90, 95, 99, 100):
                location = dict(wght=100, opsz=9, ROND=0, FLAR=100, CHSL=100,
                                TRAP=100, CNTR=100, CBAL=100, EXPO=value)
                face.set_var_design_coords(tuple(location.get(a.tag, a.default) for a in axes))
                ink = np.array([int(render(face, gid)[2].sum()) for gid in range(face.num_glyphs)])
                if previous is not None:
                    # At 104 pixels per em allow one pixel of coverage rounding.
                    self.assertLessEqual(int((ink - previous).max()), 255)
                previous = ink

    def test_blank_endpoint_includes_marks_and_composites(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            face = freetype.Face(str(Path(__file__).with_name(filename)))
            face.set_pixel_sizes(0, 240)
            axes = face.get_variation_info().axes
            for weight, optical in ((171, 10), (900, 32)):
                location = dict(wght=weight, opsz=optical, ROND=33, FLAR=100, CHSL=100,
                                TRAP=75, SHLD=85, CNTR=90, CBAL=17, FLEN=35, EXPO=100)
                face.set_var_design_coords(tuple(location.get(a.tag, a.default) for a in axes))
                for gid in range(face.num_glyphs):
                    with self.subTest(font=filename, weight=weight, glyph=gid):
                        self.assertFalse(render(face, gid)[2].any())
