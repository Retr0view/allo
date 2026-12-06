"""Verify counter tension in the two distributed variable fonts."""
import unittest
from ctypes import string_at
from pathlib import Path

import freetype
import numpy as np

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

from scan_counter_visibility import difference, render


class QuadraticPen(BasePen):
    """Record the drawn path, including implied TrueType points and closing segments."""

    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.segments = []

    def _moveTo(self, point):
        self.start = self.last = np.array(point)

    def _lineTo(self, end):
        self._qCurveToOne((self.last + end) / 2, end)

    def _qCurveToOne(self, control, end):
        self.segments.append([self.last, control, end])
        self.last = np.array(end)

    def _closePath(self):
        self._lineTo(self.start)


def path_segments(glyphs, name):
    pen = QuadraticPen(glyphs)
    glyphs[name].draw(pen)
    return np.array(pen.segments)


def normal_displacement(before, after):
    # Four-point Gauss quadrature measures the drawn edge, independently of
    # the generator. Tangential motion along an unchanged stroke has zero cost.
    nodes, weights = np.polynomial.legendre.leggauss(4)
    t = (nodes + 1) / 2
    position = np.array([(1 - t)**2, 2 * t * (1 - t), t**2]).T
    derivative = np.array([-2 * (1 - t), 2 - 4 * t, 2 * t]).T
    tangent = np.einsum("ki,nic->nkc", derivative, (before + after) / 2)
    motion = np.einsum("ki,nic->nkc", position, after - before)
    cross = tangent[..., 0] * motion[..., 1] - tangent[..., 1] * motion[..., 0]
    speed = np.maximum(np.linalg.norm(tangent, axis=-1), 1e-10)
    return np.sqrt(np.sum((cross**2 / speed) * weights))


class CounterTensionTest(unittest.TestCase):
    def test_outlines_and_metrics(self):
        # Include single and stacked bowls, flat-sided counters, fused marks,
        # and a glyph whose enclosing contour comes after a separate letter.
        holes = {
            "o": (1,), "b": (1,), "e": (1,), "P": (1,), "B": (1, 2),
            "ae": (1, 2), "ohorntilde": (1,), "dong": (1,), "numero": (2,),
            "six.ss01": (1,), "eight": (1, 2), "eight.sups": (1, 2), "ampersand": (1, 2),
            "uni20BD": (1,), "peso": (1,), "_zero_percent": (1,),
        }
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                for weight, optical, roundness in ((100, 9, 0), (580, 20, 33), (900, 32, 100)):
                    location = dict(wght=weight, opsz=optical, ROND=roundness, FLAR=100, CHSL=100)
                    low, high = [font.getGlyphSet(location={**location, "CNTR": value, "CBAL": 0})
                                 for value in (0, 100)]
                    for name, moving in holes.items():
                        with self.subTest(font=filename, location=location, glyph=name):
                            self.assertEqual(low[name].width, high[name].width)
                            base = low[name]._getGlyphInstance()
                            adjusted = high[name]._getGlyphInstance().coordinates
                            start = 0
                            for index, end in enumerate(base.endPtsOfContours):
                                before = base.coordinates[start:end + 1]
                                after = adjusted[start:end + 1]
                                if index in moving:
                                    self.assertNotEqual(before, after)
                                    for i in range(start, end + 1):
                                        j = i + 1 if i < end else start
                                        if base.flags[i] & base.flags[j] & 1:
                                            self.assertEqual(base.coordinates[i], adjusted[i])
                                            self.assertEqual(base.coordinates[j], adjusted[j])
                                elif index == 0 and name in ("e", "ae"):
                                    # The open lower bowl also responds on these letters.
                                    self.assertNotEqual(before, after)
                                else:
                                    np.testing.assert_allclose(before, after, rtol=0, atol=1e-8)
                                start = end + 1

    def test_at_wrap_and_bowl_have_visible_tension(self):
        # Runs of drawn Bézier segments in @, also used by its raised case form.
        regions = (("outer wrap", 3, 19, 100), ("outer bowl", 28, 34, 100),
                   ("inside wrap", 58, 70, 0), ("eye", 83, 95, 0))
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                scale = 104 / font["head"].unitsPerEm
                for name in ("at", "at.case"):
                    loc = dict(wght=400, opsz=14, ROND=50)
                    base = path_segments(font.getGlyphSet(location={**loc, "CNTR": 0}), name)
                    for balance in (0, 50, 100):
                        high = font.getGlyphSet(location={**loc, "CNTR": 100, "CBAL": balance})
                        tuned = path_segments(high, name)
                        for label, first, last, side in regions:
                            with self.subTest(font=filename, glyph=name, balance=balance, edge=label):
                                old, new = base[first:last], tuned[first:last]
                                if balance in (side, 50):
                                    # Length-normalized normal displacement of the drawn arc.
                                    # Each active edge must move at specimen scale.
                                    length = np.linalg.norm(old[:, 2] - old[:, 0], axis=1).sum()
                                    rms_px = scale * normal_displacement(old, new) / np.sqrt(2 * length)
                                    self.assertGreater(rms_px, .65)
                                else:
                                    np.testing.assert_allclose(old, new, atol=1e-6)

    def test_open_lobes_and_fixed_terminals(self):
        # Each span is one open scoop. In particular both lobes must move on s and 3.
        handles = {
            "r": ((49, 51),),
            "n": ((1, 3), (68, 70)),
            "s": ((20, 28), (55, 63)),
            "two": ((17, 27),),
            "three": ((23, 33), (53, 63)),
            "five": ((24, 38),),
            "six": ((33, 40),),
            "nine": ((24, 31),),
        }
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                for weight, optical, rnd in ((100, 9, 0), (500, 14, 33), (900, 32, 100)):
                    loc = dict(wght=weight, opsz=optical, ROND=rnd, FLAR=100, CHSL=100, TRAP=100)
                    low, high = [font.getGlyphSet(location={**loc, "CNTR": t, "CBAL": 0}) for t in (0, 100)]
                    for name, spans in handles.items():
                        with self.subTest(font=filename, location=loc, glyph=name):
                            g = low[name]._getGlyphInstance()
                            adjusted = high[name]._getGlyphInstance().coordinates
                            # six and nine also vary inside their separate enclosed counters.
                            changed = {i for i in range(g.endPtsOfContours[0] + 1)
                                       if max(abs(x - y) for x, y in zip(g.coordinates[i], adjusted[i])) > 1e-8}
                            allowed = set()
                            for start, end in spans:
                                scoop = {i for i in range(start, end + 1) if not g.flags[i] & 1}
                                self.assertTrue(changed & scoop)
                                allowed.update(scoop)
                            self.assertTrue(changed <= allowed)
                            self.assertEqual(low[name].width, high[name].width)

    def test_balance_transfers_tension(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                axis = next(axis for axis in font["fvar"].axes if axis.axisTag == "CBAL")
                self.assertEqual((axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue),
                                 ("CBAL", 0, 50, 100))
                for instance in font["fvar"].instances:
                    self.assertEqual(instance.coordinates["CBAL"], 50)
                for name in font.getGlyphOrder():
                    glyph = font["glyf"][name]
                    if glyph.numberOfContours:
                        self.assertEqual(font["hmtx"][name][1], glyph.xMin, name)
                for weight, optical, rnd in ((100, 9, 0), (600, 24, 33), (900, 32, 100)):
                    loc = dict(wght=weight, opsz=optical, ROND=rnd, FLAR=100, CHSL=100, TRAP=100)
                    sets = [font.getGlyphSet(location={**loc, "CNTR": t, "CBAL": b})
                            for t, b in ((0, 0), (0, 100), (100, 0), (100, 50), (100, 100))]
                    for name in ("O", "C", "G", "J", "Q", "S", "U", "r", "n", "s", "e", "eight", "two.sups",
                                 "ampersand", "at", "bitcoin", "euro", "registered", "zecyrillic"):
                        with self.subTest(font=filename, location=loc, glyph=name):
                            glyphs = [gs[name] for gs in sets]
                            self.assertEqual(len({g.width for g in glyphs}), 1)
                            base, quiet, inner, middle, outer = [g._getGlyphInstance().coordinates for g in glyphs]
                            inner_points, outer_points = set(), set()
                            for i, (p, q, a, b) in enumerate(zip(base, quiet, inner, outer)):
                                for axis in (0, 1):
                                    self.assertAlmostEqual(q[axis], p[axis])
                                    if abs(a[axis] - p[axis]) > .01:
                                        inner_points.add(i)
                                    if abs(b[axis] - p[axis]) > .01:
                                        outer_points.add(i)
                            self.assertTrue(inner_points and outer_points)
                            self.assertTrue(inner_points.isdisjoint(outer_points))
                            # Balance 50 must actually use both edges of the stroke.
                            for points in (inner_points, outer_points):
                                self.assertTrue(any(middle[i] != base[i] for i in points))

    def test_strength_throughout_balance_sweep(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                cases = (
                    (dict(wght=400, opsz=14, ROND=50), ("O", "eight", "at", "registered")),
                    (dict(wght=640, opsz=24, ROND=33, FLAR=100, CHSL=100, TRAP=100), ("M", "plus")),
                )
                for location, names in cases:
                    base = font.getGlyphSet(location={**location, "CNTR": 0})
                    for tension in (50, 100):
                        sweep = [font.getGlyphSet(location={**location, "CNTR": tension, "CBAL": b})
                                 for b in (0, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100)]
                        for name in names:
                            with self.subTest(font=filename, location=location, glyph=name, tension=tension):
                                before = path_segments(base, name)
                                strengths = [normal_displacement(before, path_segments(gs, name)) for gs in sweep]
                                self.assertGreater(max(strengths), 0)
                                self.assertGreater(min(strengths) / max(strengths), .85)

    def test_marks_and_angular_constructions(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                loc = dict(wght=580, opsz=14, ROND=50, FLAR=80, TRAP=75)
                before = font.getGlyphSet(location={**loc, "CNTR": 0})
                for balance in (0, 100):
                    after = font.getGlyphSet(location={**loc, "CNTR": 100, "CBAL": balance})
                    for name in ("A", "H", "V", "one", "four", "seven", "asciitilde", "afii57636",
                                 "breveacutecomb.cn", "Aogonek"):
                        with self.subTest(font=filename, balance=balance, glyph=name):
                            self.assertNotEqual(before[name]._getGlyphInstance().coordinates,
                                                after[name]._getGlyphInstance().coordinates)
                            self.assertEqual(before[name].width, after[name].width)
                    for name, first_protected in (("question.ss05", 1), ("uni060B.ss05", 2)):
                        g = before[name]._getGlyphInstance()
                        end = g.endPtsOfContours[first_protected - 1] + 1
                        self.assertEqual(g.coordinates[end:], after[name]._getGlyphInstance().coordinates[end:])
                hook = before['jdotless']._getGlyphInstance().coordinates
                self.assertNotEqual(hook, after['jdotless']._getGlyphInstance().coordinates)

    def test_single_sided_marks_keep_their_treatment(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                for weight, optical, rnd in ((100, 9, 0), (400, 14, 50), (900, 32, 100)):
                    loc = dict(wght=weight, opsz=optical, ROND=rnd)
                    base = font.getGlyphSet(location={**loc, "CNTR": 0})
                    for tension in (50, 100):
                        samples = [font.getGlyphSet(location={**loc, "CNTR": tension, "CBAL": b})
                                   for b in (0, 25, 50, 75, 100)]
                        for name in ("period", "bar", "hyphen"):
                            with self.subTest(font=filename, location=loc, glyph=name, tension=tension):
                                drawings = [g[name]._getGlyphInstance().coordinates for g in samples]
                                self.assertNotEqual(base[name]._getGlyphInstance().coordinates, drawings[0])
                                for drawing in drawings[1:]:
                                    self.assertEqual(drawings[0], drawing)

    def test_ink_traps_open_both_at_joins_and_reach_alternates(self):
        names = ("at", "at.case", "h", "dcaron", "eight", "eight.tf", "six.sups",
                 "ampersand", "registered", "section", "becyrillic", "three", "five", "seven",
                 "four.tf", "two.sups", "ae", "germandbls", "afii10049", "dollar", "euro",
                 "bitcoin", "uni20B9", "O", "copyright")
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            path = Path(__file__).with_name(filename)
            face = freetype.Face(str(path))
            face.set_pixel_sizes(0, 104)
            axes = face.get_variation_info().axes
            with TTFont(path) as font:
                ids = {n: font.getGlyphID(n) for n in names}
            masks = []
            for t in (0, 50, 100):
                loc = dict(wght=640, opsz=32, ROND=33, FLAR=100, CHSL=100, TRAP=t)
                face.set_var_design_coords(tuple(loc.get(axis.tag, axis.default) for axis in axes))
                masks.append({n: render(face, i) for n, i in ids.items()})
            for name in names:
                with self.subTest(font=filename, glyph=name):
                    change = difference(masks[0][name], masks[-1][name])
                    if name in ("O", "copyright"):
                        self.assertEqual(change, 0)
                    else:
                        self.assertGreater(change, 0)
            x, y, closed = masks[0]["at"]
            rows, cols = np.indices(closed.shape)
            # Window coordinates are in pixels relative to the 104 px pen origin.
            near_stem = (x + cols >= 57) & (x + cols <= 69)
            upper = near_stem & (y + rows >= -55) & (y + rows <= -42)
            lower = near_stem & (y + rows >= -16) & (y + rows <= -3)
            previous = [0, 0]
            for mask in masks[1:]:
                dx, dy, opened = mask["at"]
                self.assertEqual((dx, dy), (x, y))
                removed = closed.astype(np.int16) - opened
                self.assertFalse(removed[~(upper | lower)].any())
                current = [removed[part].sum() for part in (upper, lower)]
                self.assertGreater(current[1], current[0])
                for old, new in zip(previous, current):
                    self.assertGreater(new, old)
                previous = current

    def test_rounded_stem_returns_keep_the_lower_well_open(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                for chisel, roundness, upper_open in ((0, 100, True), (100, 0, True), (100, 75, False)):
                    loc = dict(wght=900, opsz=32, FLAR=100, CHSL=chisel, ROND=roundness)
                    closed = font.getGlyphSet(location=loc)
                    opened = font.getGlyphSet(location={**loc, "TRAP": 100})
                    for name in ("g", "q", "a.1"):
                        points = np.asarray(closed[name]._getGlyphInstance().coordinates)
                        motion = np.abs(np.asarray(opened[name]._getGlyphInstance().coordinates) - points)
                        with self.subTest(font=filename, glyph=name, chisel=chisel, roundness=roundness):
                            self.assertEqual(motion[points[:, 1] > 660].max() > 1, upper_open)
                            self.assertGreater(motion[points[:, 1] < 550].max(), 5)

    def test_prominent_shapes_survive_rasterization(self):
        # A few shifted handles on an inset letter can leave the whole frame
        # looking static. Exercise the drawn marks and actual substituted forms.
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            path = Path(__file__).with_name(filename)
            face = freetype.Face(str(path))
            axes = face.get_variation_info().axes
            with TTFont(path) as font:
                ids = {n: font.getGlyphID(n) for n in
                       ("at", "at.case", "copyright", "registered", "paragraph",
                        "rightDoubleArrow", "leftRightDoubleArrow", "a.sups", "e.sups")}
            face.set_pixel_sizes(0, 104)
            location = dict(wght=640, opsz=32, ROND=33, FLAR=100, CHSL=100, TRAP=0)
            for t, b in ((0, 0), (100, 0), (100, 50), (100, 100)):
                loc = dict(location, CNTR=t, CBAL=b)
                face.set_var_design_coords(tuple(loc.get(axis.tag, axis.default) for axis in axes))
                masks = {name: render(face, index) for name, index in ids.items()}
                if t == 0:
                    neutral = masks
                else:
                    for name, mask in masks.items():
                        with self.subTest(font=filename, glyph=name, balance=b):
                            self.assertGreater(difference(neutral[name], mask), .012 * neutral[name][2].sum())

    def test_visible_coverage(self):
        # Rendering also checks composite glyphs and catches point movements
        # along straight lines that would leave the printed shape identical.
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            path = Path(__file__).with_name(filename)
            face = freetype.Face(str(path))
            face.set_pixel_sizes(0, 128)
            axes = face.get_variation_info().axes
            with TTFont(path) as font:
                visible = [(i, name) for i, name in enumerate(font.getGlyphOrder())
                           if name != ".notdef" and not name.endswith(".roman")
                           and font["glyf"][name].numberOfContours]

            def bitmaps(tension, balance):
                location = {"wght": 400, "opsz": 14, "ROND": 50, "CNTR": tension, "CBAL": balance}
                face.set_var_design_coords(tuple(location.get(a.tag, a.default) for a in axes))
                result = {}
                for index, name in visible:
                    face.load_glyph(index, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
                    bitmap = face.glyph.bitmap
                    pixels = string_at(bitmap._FT_Bitmap.buffer, bitmap.rows * bitmap.pitch)
                    result[name] = (bitmap.width, bitmap.rows, pixels)
                return result

            base = bitmaps(0, 0)
            # The contextual join glyphs have zero area while Viscosity is dormant.
            dormant = {name for name in base if name.startswith("_join.")}
            self.assertTrue(all(not any(base[name][2]) for name in dormant))
            for balance in (0, 50, 100):
                with self.subTest(font=filename, balance=balance):
                    self.assertTrue(bitmaps(0, balance) == base, "balance changed a neutral raster")
                    shaped = bitmaps(100, balance)
                    self.assertEqual({name for name in base if base[name] == shaped[name]}, dormant)
