"""Write a per-glyph Exposure audit for one or more distributed fonts."""
import argparse
import csv
from pathlib import Path
import sys

import freetype
import numpy as np
from fontTools.ttLib import TTFont

from exposure_geometry import CurveProbe
from scan_counter_visibility import render


PRESETS = {
    "regular": {},
    "tester": dict(wght=640, opsz=32, ROND=33, FLAR=100, CHSL=100),
    "black": dict(wght=900, opsz=32, ROND=100, FLAR=100, CHSL=100,
                  CNTR=100, CBAL=0, TRAP=100, SHLD=100, FLEN=0),
    "thin": dict(wght=100, opsz=9, ROND=0, FLAR=100, CHSL=100,
                 TRAP=100, CNTR=100, CBAL=100),
}
STOPS = (-100, -85, -75, -65, -50, -25, 0, 25, 50, 75, 90, 95, 99, 99.5, 99.9, 100)


def scan(path, writer):
    raster = freetype.Face(str(path))
    outline = freetype.Face(str(path))
    raster.set_pixel_sizes(0, 104)
    outline.set_pixel_sizes(0, outline.units_per_EM)
    axes = raster.get_variation_info().axes
    with TTFont(path) as font:
        names = font.getGlyphOrder()
        codes = {}
        for cp, name in font.getBestCmap().items():
            codes.setdefault(name, []).append(f"U+{cp:04X}")

    for preset, location in PRESETS.items():
        probes = {}
        totals = {name: [] for name in names}
        # FreeType resolves nested components. Superscripts, alternate forms,
        # marks and non-Unicode glyphs go through the same checks as letters.
        for value in STOPS:
            coords = tuple(value if a.tag == "EXPO" else location.get(a.tag, a.default) for a in axes)
            outline.set_var_design_coords(coords)
            raster.set_var_design_coords(coords)
            for gid, name in enumerate(names):
                ink = float(render(raster, gid)[2].sum()) / 255
                advance = raster.glyph.linearHoriAdvance
                outline.load_glyph(gid, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP)
                shape = outline.glyph.outline
                count = 0
                if shape.n_points and value != 100:
                    if gid not in probes:
                        probes[gid] = CurveProbe(shape.tags, shape.contours)
                    count = probes[gid].crossings(np.asarray(shape.points) / 64)
                totals[name].append((ink, advance, count))
        for name, row in totals.items():
            ink, advance, crossings = map(np.array, zip(*row))
            neutral = STOPS.index(0)
            gain = np.diff(ink)
            writer.writerow([path.stem, preset, name, " ".join(codes.get(name, [])),
                             round(ink[neutral], 2), round(ink[-1], 2),
                             round(max(0, gain.max()), 2), int(np.ptp(advance)),
                             *list(crossings - crossings[neutral])[:-1]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path, nargs="+")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["font", "preset", "glyph", "unicode", "neutral_ink_px", "final_ink_px",
                     "largest_ink_gain_px", "advance_range_16_16",
                     *(f"extra_crossings_{v}" for v in STOPS[:-1])])
    for filename in args.font:
        scan(filename, writer)
