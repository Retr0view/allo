"""Shape actual runs to check spacing, contextual contacts and figure alignment."""
from pathlib import Path
import unittest

import freetype
import numpy as np
import uharfbuzz as hb

from liquid_joins import edges
from scan_counter_visibility import render


def shape(font, text, exposure, viscosity, features=None, **location):
    font.set_variations(dict(wght=400, opsz=14, EXPO=exposure, VISC=viscosity, FLAR=100, CHSL=100) | location)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features or {})
    return [(g.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


class LiquidContactTest(unittest.TestCase):
    def test_native_pair_pressure_and_tabular_cells(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            font = hb.Font(hb.Face(Path(__file__).with_name(name).read_bytes()))
            for text in ("oo", "::", "88", "o o"):
                def change(exposure, value, features=None):
                    a, b = [shape(font, text, exposure, v, features) for v in (0, value)]
                    return sum(g[1] for g in b) - sum(g[1] for g in a)
                with self.subTest(font=name, text=text):
                    self.assertEqual(change(0, 100), 0)
                    self.assertEqual(change(-100, 100, {"kern": False}), 0)
                    full, half = [change(-100, v) for v in (100, 50)]
                    self.assertAlmostEqual(half, full / 2, delta=1)
                    if text == "oo":
                        self.assertGreater(full, 0)
                    elif text == "::":
                        self.assertLess(full, 0)
                    elif text == "88":
                        self.assertGreater(full, 0)
                        self.assertEqual(change(-100, 100, {"tnum": True}), 0)
                    else:
                        self.assertEqual(full, 0)

    def test_viscosity_keeps_en_in_contact(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            font = hb.Font(hb.Face(Path(__file__).with_name(name).read_bytes()))
            for text in ("Ensor", "en", "Éñ", "éń"):
                for exposure in (-40, -53, -65, -100, 0):
                    positions = []
                    for viscosity in (0, 25, 50, 75, 100):
                        run = shape(font, text, exposure, viscosity, wght=640, opsz=32, ROND=33)
                        first, second = [glyph for glyph in run if glyph[1]][:2]
                        positions.append(first[1] + second[2] - first[2])
                    with self.subTest(font=name, text=text, exposure=exposure):
                        self.assertLessEqual(max(positions), positions[0])
                        if exposure == 0:
                            self.assertEqual(len(set(positions)), 1)

            # At this weight the E's middle arm just touches the n at −53.
            # Sample that arm alone: the bottom arm can still overlap even
            # when a slit has opened halfway up the pair.
            rows = np.arange(572, 860, 4)
            for viscosity in (0, 25, 50, 75, 100):
                run = shape(font, "En", -53, viscosity, wght=510, opsz=32, ROND=33)
                first, second = [glyph for glyph in run if glyph[1]]
                arm = edges(font, first[0], rows)[1] + first[2]
                stem = edges(font, second[0], rows)[0] + first[1] + second[2]
                with self.subTest(font=name, viscosity=viscosity):
                    self.assertLessEqual((stem - arm).min(), 0)

    def test_fillet_is_contextual_and_preserves_original_positions(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            font = hb.Font(hb.Face(Path(__file__).with_name(name).read_bytes()))
            for text in ("Ensor", "en", "ooo", "oOo", "OO", "...", "::", "••", "··", "●●●", "●•●", "·•·", ")("):
                with self.subTest(font=name, text=text):
                    plain = shape(font, text, -100, 100, {"rclt": False})
                    joined = shape(font, text, -100, 100)
                    self.assertEqual(joined[::2], plain)
                    self.assertEqual(len(joined), 2 * len(plain) - 1)
                    self.assertTrue(all(g[1:] == (0, 0, 0) for g in joined[1::2]))
                    for e, v in ((0, 100), (-100, 0), (100, 100)):
                        self.assertEqual(shape(font, text, e, v), shape(font, text, e, v, {"rclt": False}))
            for text in ("o o", "o:o", "@8", ".\u0301."):
                self.assertEqual(shape(font, text, -100, 100), shape(font, text, -100, 100, {"rclt": False}))

    def test_round_contact_adds_ink_to_the_printed_cusps(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            path = Path(__file__).with_name(name)
            face = freetype.Face(str(path))
            face.set_pixel_sizes(0, 192)
            settings = dict(wght=400, opsz=14, EXPO=-100, VISC=100, FLAR=100, CHSL=100)
            face.set_var_design_coords(tuple(settings.get(a.tag, a.default)
                                             for a in face.get_variation_info().axes))
            run = shape(hb.Font(hb.Face(path.read_bytes())), "●●", -100, 100)
            # Register the two bodies and the zero-advance join on the same baseline.
            layers = []
            pos = 0
            for gid, advance, dx, dy in run:
                x, y, mask = render(face, gid)
                x += 96 + round((pos + dx) * 192 / face.units_per_EM)
                y += 240 - round(dy * 192 / face.units_per_EM)
                layer = np.zeros((360, 720), dtype=np.uint8)
                layer[y:y+mask.shape[0], x:x+mask.shape[1]] = mask
                layers.append(layer)
                pos += advance
            bodies = np.maximum(layers[0], layers[2])
            added = (layers[1] > 127) & (bodies < 128)
            rows = np.flatnonzero(added.any(axis=1))
            self.assertGreater(len(rows), 4)
            self.assertGreater(np.diff(rows).max(), 5, "expected separate upper and lower fillets")

    def test_ink_spans_an_open_gap_before_drops_overlap(self):
        for name in ("CarvedStudy.ttf", "CarvedStudyShort.ttf"):
            path = Path(__file__).with_name(name)
            font = hb.Font(hb.Face(path.read_bytes()))
            face = freetype.Face(str(path))
            face.set_pixel_sizes(0, 192)
            settings = dict(wght=100, opsz=32, ROND=33, FLAR=100, CHSL=100, EXPO=-100)
            rows = np.arange(-500, 2200, 4)
            widths = []
            for viscosity in (0, 50, 75, 100):
                run = shape(font, "●●", -100, viscosity, wght=100, opsz=32, ROND=33)
                left = edges(font, run[0][0], rows)[1].max()
                right = run[0][1] + edges(font, run[-1][0], rows)[0].min()
                with self.subTest(font=name, viscosity=viscosity):
                    self.assertGreater(right - left, 20)
                if len(run) == 2:
                    widths.append(0)
                    continue
                face.set_var_design_coords(tuple(viscosity if a.tag == "VISC" else settings.get(a.tag, a.default)
                                                 for a in face.get_variation_info().axes))
                # Measure the narrowest column of ink through the white gap.
                x, _, ink = render(face, run[1][0])
                scale = 192 / face.units_per_EM
                lo = int(np.ceil((left - run[0][1]) * scale)) - x
                hi = int(np.floor((right - run[0][1]) * scale)) - x
                widths.append(int((ink[:, lo:hi] > 127).sum(axis=0).min())
                              if 0 <= lo < hi <= ink.shape[1] else 0)
            self.assertEqual(widths[0], 0)
            self.assertEqual(widths, sorted(widths))
            self.assertGreater(widths[-2], 0)
            self.assertGreater(widths[-1], widths[-2])
            self.assertGreater(widths[-1], 10)
