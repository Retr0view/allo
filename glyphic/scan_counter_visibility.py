"""Write a CSV of rendered Counter tension changes at text and specimen sizes."""
import argparse
import csv
import sys
from ctypes import string_at
from pathlib import Path

import freetype
import numpy as np
from fontTools.ttLib import TTFont


def render(face, index):
    face.load_glyph(index, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
    slot = face.glyph
    bitmap = slot.bitmap
    data = string_at(bitmap._FT_Bitmap.buffer, bitmap.rows * bitmap.pitch)
    ink = np.frombuffer(data, np.uint8).reshape((bitmap.rows, bitmap.pitch))[:, :bitmap.width]
    return slot.bitmap_left, -slot.bitmap_top, ink


def difference(before, after):
    x, y, base = before
    u, v, tuned = after
    left, top = min(x, u), min(y, v)
    width = max(x + base.shape[1], u + tuned.shape[1]) - left
    height = max(y + base.shape[0], v + tuned.shape[0]) - top
    # Align to the baseline and pen origin, including changes in ink bounds.
    delta = np.zeros((height, width), dtype=np.int16)
    for dx, dy, mask, sign in ((x, y, base, 1), (u, v, tuned, -1)):
        col, row = dx - left, dy - top
        delta[row:row+mask.shape[0], col:col+mask.shape[1]] += sign * mask.astype(np.int16)
    return np.abs(delta).sum()


def scan(path, writer):
    face = freetype.Face(str(path))
    axes = face.get_variation_info().axes
    with TTFont(path) as font:
        names = [(i, n) for i, n in enumerate(font.getGlyphOrder())
                 if n != '.notdef' and font['glyf'][n].numberOfContours]
        codes = {}
        for cp, name in font.getBestCmap().items():
            codes.setdefault(name, []).append(f'U+{cp:04X}')

    for size, weight, optical, rnd, carving in ((24, 400, 24, 50, 0), (104, 640, 32, 33, 100)):
        face.set_pixel_sizes(0, size)
        base_loc = dict(wght=weight, opsz=optical, ROND=rnd, FLAR=carving, CHSL=carving, TRAP=0)
        diffs = {name: [] for _, name in names}
        for tension, balance in ((0, 0), (100, 0), (100, 50), (100, 100)):
            location = dict(base_loc, CNTR=tension, CBAL=balance)
            face.set_var_design_coords(tuple(location.get(a.tag, a.default) for a in axes))
            masks = {name: render(face, index) for index, name in names}
            if tension == 0:
                neutral = masks
            else:
                for name, mask in masks.items():
                    diffs[name].append(difference(neutral[name], mask))
        for _, name in names:
            ink = int(neutral[name][2].sum())
            percentages = [round(100 * change / ink, 3) if ink else '' for change in diffs[name]]
            writer.writerow([path.name, size, name, ' '.join(codes.get(name, ())), round(ink / 255, 2),
                             *percentages])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fonts', nargs='+', type=Path)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['font', 'pixels_per_em', 'glyph', 'codepoints', 'neutral_ink_px',
                     'inner_change_pct', 'balanced_change_pct', 'outer_change_pct'])
    for filename in args.fonts:
        scan(filename, writer)
