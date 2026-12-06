"""Check the native profile axes in the distributed fonts."""
from pathlib import Path
import unittest

import freetype
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from exposure_geometry import CurveProbe
from scan_counter_visibility import render


class ProfileAxisTest(unittest.TestCase):
    def test_editorial_contrast_thins_crossbars_at_fixed_advances(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            face = freetype.Face(str(Path(__file__).with_name(name)))
            face.set_pixel_sizes(0, 200)
            axes = face.get_variation_info().axes
            for char in "Ho":
                gid = face.get_char_index(ord(char))
                bars, advances = [], []
                for value in (0, 50, 100):
                    loc = dict(wght=640, opsz=32, ROND=33, CTST=value, FLAR=100, CHSL=100)
                    face.set_var_design_coords(tuple(loc.get(a.tag, a.default) for a in axes))
                    mask = render(face, gid)[2] > 127
                    bars.append(mask[:, mask.shape[1] // 2].sum())
                    advances.append(face.glyph.linearHoriAdvance)
                self.assertGreater(bars[0], bars[1])
                self.assertGreater(bars[1], bars[2])
                self.assertLess(bars[2], bars[0] / 2)
                self.assertEqual(len(set(advances)), 1)
                loc["EXPO"] = 100
                face.set_var_design_coords(tuple(loc.get(a.tag, a.default) for a in axes))
                self.assertFalse(render(face, gid)[2].any())

    def test_editorial_terminals_blend_from_flare_without_stacking(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(name)) as font:
                for weight in (400, 640, 900):
                    location = dict(wght=weight, opsz=32, ROND=33)
                    for contrast in (0, 100):
                        plain, carved = (
                            font.getGlyphSet(location=dict(location, CTST=contrast, FLAR=flare, CHSL=flare))
                            for flare in (0, 100)
                        )
                        for glyph in "EnrH":
                            a = np.asarray(plain[glyph]._getGlyphInstance().coordinates)
                            b = np.asarray(carved[glyph]._getGlyphInstance().coordinates)
                            with self.subTest(font=name, weight=weight, contrast=contrast, glyph=glyph):
                                if contrast:
                                    np.testing.assert_allclose(a, b, atol=1)
                                else:
                                    self.assertGreater(np.abs(a - b).max(), 8)
                                self.assertEqual(plain[glyph].width, carved[glyph].width)

    def test_editorial_cuts_hold_between_source_masters(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(name)) as font:
                for weight, optical, roundness in ((400, 14, 100), (580, 20, 33), (640, 32, 33)):
                    axes = dict(wght=weight, opsz=optical, ROND=roundness, FLAR=100, CHSL=100)
                    glyphs = font.getGlyphSet(location=dict(axes, CTST=100))
                    faces = (("s", ((8, 19), (41, 54))), ("S", ((8, 20), (43, 57))))
                    for glyph, ranges in faces:
                        drawing = glyphs[glyph]._getGlyphInstance()
                        outline = np.asarray(drawing.coordinates)
                        probe = CurveProbe(drawing.flags, drawing.endPtsOfContours)
                        for start, end in ranges:
                            inside = ((probe.indices >= start) & (probe.indices <= end)).all(axis=1)
                            points = (outline[probe.indices[inside]] * probe.weights[inside]).sum(axis=1)
                            dx, dy = outline[end] - outline[start]
                            depth = np.abs((points - outline[start]) @ [-dy, dx]) / np.hypot(dx, dy)
                            with self.subTest(font=name, glyph=glyph, weight=weight, optical=optical):
                                self.assertLess(depth.max(), 3.5)


    def test_editorial_aperture_rounds_the_upper_g_terminal(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(name)) as font:
                location = dict(wght=640, opsz=32, ROND=33, FLAR=100, CHSL=100)
                plain, editorial = [
                    font.getGlyphSet(location=dict(location, CTST=value))["G"] for value in (0, 100)
                ]
                outline = np.asarray(editorial._getGlyphInstance().coordinates)
                self.assertGreater(min(outline[19, 1], outline[33, 1]) - outline[19:34, 1].min(), 40)
                self.assertGreater(outline[19:34, 1].min() - outline[50:63, 1].max(), 200)
                self.assertEqual(plain.width, editorial.width)

    def test_editorial_joins_keep_clearance_with_other_axes_active(self):
        cases = (
            (("five", "six", "nine"), dict(wght=640, opsz=32, ROND=33)),
            (("g",), dict(wght=900, opsz=32, ROND=100)),
            (
                ("afii10038", "Zhe-cy", "southEastArrow", "southWestArrow"),
                dict(wght=400, opsz=14, ROND=33),
            ),
            (
                ("bar", "brokenbar", "dagger", "daggerdbl"),
                dict(wght=640, opsz=32, ROND=33, EXPO=45),
            ),
        )
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(name)) as font:
                for glyph_names, axes in cases:
                    for contrast in (50, 75, 100):
                        face = font.getGlyphSet(location=dict(axes, FLAR=100, CHSL=100, CTST=contrast))
                        for glyph_name in glyph_names:
                            glyph = face[glyph_name]._getGlyphInstance()
                            probe = CurveProbe(glyph.flags, glyph.endPtsOfContours)
                            with self.subTest(font=name, glyph=glyph_name, contrast=contrast):
                                self.assertEqual(probe.crossings(np.round(glyph.coordinates, 5)), 0)

    def test_native_roman_endpoint_preserves_layout(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            path = Path(__file__).with_name(name)
            with TTFont(path) as tt:
                font = hb.Font(hb.Face(path.read_bytes()))

                def shape(text, contrast, features):
                    font.set_variations(dict(CTST=contrast, wght=400, opsz=32))
                    buffer = hb.Buffer()
                    buffer.add_str(text)
                    buffer.guess_segment_properties()
                    hb.shape(font, buffer, features)
                    names = [tt.getGlyphName(info.codepoint) for info in buffer.glyph_infos]
                    return names, [pos.x_advance for pos in buffer.glyph_positions]

                samples = (("Histogram Gg 58 QX", {}), ("AVATAR Vo To", {}),
                           ("office", {}), ("0058", {"tnum": True}))
                for text, features in samples:
                    carved, original = shape(text, 85, features)
                    roman, final = shape(text, 100, features)
                    self.assertEqual(original, final)
                    self.assertEqual([g.removesuffix(".roman") for g in roman], carved)
                    self.assertTrue(any(g.endswith(".roman") for g in roman))
                plain = tt.getGlyphSet(location=dict(CTST=100, wght=400, opsz=32))
                self.assertGreater(plain["g.roman"]._getGlyphInstance().numberOfContours,
                                   plain["g"]._getGlyphInstance().numberOfContours)
                entry = tt.getGlyphSet(location=dict(CTST=90, wght=400, opsz=32))
                self.assertNotEqual(entry["H.roman"]._getGlyphInstance().coordinates,
                                    plain["H.roman"]._getGlyphInstance().coordinates)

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

    def test_viscosity_pools_dark_joins_and_preserves_neutral(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            face = freetype.Face(str(Path(__file__).with_name(filename)))
            face.set_pixel_sizes(0, 192)
            axes = face.get_variation_info().axes
            viscosity = next(a for a in axes if a.tag == "VISC")
            self.assertEqual((viscosity.minimum, viscosity.default, viscosity.maximum), (0, 0, 100))
            for exposure in (-100, -25, 0, 100):
                drawings, advances = [], []
                for value in (0, 50, 100):
                    location = dict(EXPO=exposure, VISC=value)
                    face.set_var_design_coords(tuple(location.get(a.tag, a.default) for a in axes))
                    drawings.append(render(face, face.get_char_index(ord("H")))[2])
                    advances.append(face.glyph.linearHoriAdvance)
                with self.subTest(font=filename, exposure=exposure):
                    self.assertEqual(len(set(advances)), 1)
                    if exposure == -100:
                        ink = [int(mask.sum()) for mask in drawings]
                        self.assertLess(ink[0], ink[1])
                        self.assertLess(ink[1], ink[2])
                    else:
                        for sample in drawings[1:]:
                            np.testing.assert_array_equal(drawings[0], sample)

    def test_dark_shoulder_tangents_in_the_tester(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            face = freetype.Face(str(Path(__file__).with_name(filename)))
            face.set_pixel_sizes(0, face.units_per_EM)
            axes = face.get_variation_info().axes
            for value in (0, 50, 100):
                location = dict(wght=640, opsz=32, ROND=33, FLAR=100, CHSL=100, EXPO=-100, VISC=value)
                face.set_var_design_coords(tuple(location.get(a.tag, a.default) for a in axes))
                for char, knots in (("h", [47]), ("u", [8, 51, 52])):
                    face.load_char(char, freetype.FT_LOAD_NO_HINTING)
                    points = np.asarray(face.glyph.outline.points)
                    knots = np.asarray(knots)
                    a, b = points[knots] - points[knots - 1], points[knots + 1] - points[knots]
                    turn = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
                    angles = np.degrees(np.arctan2(np.abs(turn), (a * b).sum(axis=1)))
                    with self.subTest(font=filename, glyph=char, viscosity=value):
                        self.assertLess(angles.max(), 2)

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

    def test_exposure_keeps_the_stem_and_softens_the_crossbar_join(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            face = freetype.Face(str(Path(__file__).with_name(filename)))
            face.set_pixel_sizes(0, 256)
            axes = face.get_variation_info().axes
            widths = {}
            heights = {}
            for value in (-100, 0, 80, 99, 99.5, 99.9):
                face.set_var_design_coords(tuple(value if a.tag == "EXPO" else a.default for a in axes))
                _, _, ink = render(face, face.get_char_index(ord("H")))
                middle = ink.shape[1] // 2
                heights[value] = len(ink)
                widths[value] = np.array([ink[round(len(ink) * .28), :middle].sum(),
                                          ink[:, middle].sum()]) / 255
                if value == -100:
                    bar_top = np.flatnonzero(ink[:, middle] > 127)[0]
                    # The counter turns into the bar. Moving toward it should
                    # keep or gain ink at the inside edge of the left stem.
                    near, far = (np.flatnonzero(ink[bar_top - d, :middle] > 127)[-1]
                                 for d in (2, 15))
                    self.assertGreaterEqual(near + 1, far)
            upright, crossbar = widths[80] / widths[0]
            self.assertGreater(upright - crossbar, .24)
            for value in (99.5, 99.9):
                self.assertAlmostEqual(heights[value], heights[99], delta=2)

    def test_light_contrast_preserves_the_shape_of_geometric_signs(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                for name in ("period", "plus", "period.ss05"):
                    ratios = []
                    for value in (0, 80):
                        glyph = font.getGlyphSet(location={"EXPO": value})[name]._getGlyphInstance()
                        width, height = np.ptp(np.asarray(glyph.coordinates), axis=0)
                        ratios.append(width / height)
                    with self.subTest(font=filename, glyph=name):
                        self.assertAlmostEqual(*ratios, delta=.04)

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
