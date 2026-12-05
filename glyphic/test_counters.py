"""Verify counter tension in the two distributed variable fonts."""
import unittest
from pathlib import Path

from fontTools.ttLib import TTFont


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
                    low, high = [font.getGlyphSet(location={**location, "CNTR": value})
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
                                    self.assertEqual(before, after)
                                start = end + 1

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
                    low, high = [font.getGlyphSet(location={**loc, "CNTR": t}) for t in (0, 100)]
                    for name, spans in handles.items():
                        with self.subTest(font=filename, location=loc, glyph=name):
                            g = low[name]._getGlyphInstance()
                            adjusted = high[name]._getGlyphInstance().coordinates
                            # six and nine also vary inside their separate enclosed counters.
                            changed = {i for i in range(g.endPtsOfContours[0] + 1)
                                       if g.coordinates[i] != adjusted[i]}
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
                axis = font["fvar"].axes[-1]
                self.assertEqual((axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue),
                                 ("CBAL", 0, 0, 100))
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
                            for i, (p, q, a, m, b) in enumerate(zip(base, quiet, inner, middle, outer)):
                                for axis in (0, 1):
                                    self.assertAlmostEqual(q[axis], p[axis])
                                    self.assertAlmostEqual(m[axis], (a[axis] + b[axis]) / 2)
                                    if abs(a[axis] - p[axis]) > .01:
                                        inner_points.add(i)
                                    if abs(b[axis] - p[axis]) > .01:
                                        outer_points.add(i)
                            self.assertTrue(inner_points and outer_points)
                            self.assertTrue(inner_points.isdisjoint(outer_points))

    def test_accent_and_structural_shapes(self):
        for filename in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            with TTFont(Path(__file__).with_name(filename)) as font:
                loc = dict(wght=580, opsz=14, ROND=50, FLAR=80, TRAP=75)
                before = font.getGlyphSet(location={**loc, "CNTR": 0})
                for balance in (0, 100):
                    after = font.getGlyphSet(location={**loc, "CNTR": 100, "CBAL": balance})
                    for name in ("A", "H", "V", "one", "four", "seven", "asciitilde", "afii57636",
                                 "breveacutecomb.cn", "Aogonek"):
                        with self.subTest(font=filename, balance=balance, glyph=name):
                            self.assertEqual(before[name]._getGlyphInstance().coordinates,
                                             after[name]._getGlyphInstance().coordinates)
                    for name, first_protected in (("question.ss05", 1), ("uni060B.ss05", 2)):
                        g = before[name]._getGlyphInstance()
                        end = g.endPtsOfContours[first_protected - 1] + 1
                        self.assertEqual(g.coordinates[end:], after[name]._getGlyphInstance().coordinates[end:])
                hook = before['jdotless']._getGlyphInstance().coordinates
                self.assertNotEqual(hook, after['jdotless']._getGlyphInstance().coordinates)
