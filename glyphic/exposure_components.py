"""Preserve separation between components as native Exposure spreads their ink."""
from functools import lru_cache
from itertools import product

import numpy as np
from fontTools.varLib.models import VariationModel

from profile_axes import NEGATIVE, append_outline

# Include diagonals to distinguish a fraction slash from the figures beside it.
ANGLES = np.arange(32) * np.pi / 16
DIRECTIONS = np.column_stack((np.cos(ANGLES), np.sin(ANGLES)))


def side_gap(left, right):
    low = max(left[:, 1].min(), right[:, 1].min())
    high = min(left[:, 1].max(), right[:, 1].max())
    if high <= low:
        return None
    ys = np.linspace(low, high, 34)[1:-1]
    edges = []
    for index, shape in enumerate((left, right)):
        a, b = shape, np.roll(shape, -1, axis=0)
        active = a[:, 1] != b[:, 1]
        a, b = a[active], b[active]
        ts = (ys[:, None] - a[:, 1]) / (b[:, 1] - a[:, 1])
        hits = a[:, 0] + ts * (b[:, 0] - a[:, 0])
        mask = (0 <= ts) & (ts < 1)
        if not mask.any(axis=1).all():
            return None
        if index == 0:
            edges.append(np.where(mask, hits, -np.inf).max(axis=1))
        else:
            edges.append(np.where(mask, hits, np.inf).min(axis=1))
    return (edges[1] - edges[0]).min()


def component_shifts(neutral, dark, single_contours):
    shifts = np.zeros((len(neutral), 2))
    bounds = [np.einsum("ni,di->nd", part, DIRECTIONS) for part in neutral]
    spread = [np.einsum("ni,di->nd", part, DIRECTIONS) for part in dark]
    for j in range(1, len(neutral)):
        for i in range(j):
            gap = bounds[j].min(axis=0) - bounds[i].max(axis=0)
            axis = int(np.argmax(gap))
            if gap[axis] <= 0:
                # Interlocking chevrons and a mark in the elbow of L can
                # have disjoint strokes inside overlapping bounding hulls.
                if single_contours[i] and single_contours[j]:
                    before = side_gap(neutral[i], neutral[j])
                    if before is not None and before > 0:
                        after = side_gap(dark[i] + shifts[i], dark[j] + shifts[j])
                        if after is not None:
                            shifts[j, 0] += max(0, min(40, .65 * before) - after)
                continue
            # Keep accents vertically registered and side-by-side marks on
            # their baseline whenever that direction already separates them.
            cardinals = [0, 8, 16, 24]
            cardinal = max(cardinals, key=gap.__getitem__)
            if gap[cardinal] >= gap[axis] * .7:
                axis = cardinal
            direction = DIRECTIONS[axis]
            current = (spread[j][:, axis].min() - spread[i][:, axis].max()
                       + (shifts[j] - shifts[i]) @ direction)
            clearance = min(40, .65 * gap[axis])
            shifts[j] += max(0, clearance - current) * direction
    return shifts


def add_component_clearance(font):
    glyf = font["glyf"]
    composites = [n for n in font.getGlyphOrder()
                  if glyf[n].isComposite() and len(glyf[n].components) > 1]
    locations = [dict(wght=w, opsz=o, ROND=r) for w, o, r in product((-1, 0, 1), repeat=3)]
    masters = {name: [] for name in composites}
    for location in locations:
        neutral = font.getGlyphSet(location=location, normalized=True)
        dark = font.getGlyphSet(location={**location, "EXPO": -1}, normalized=True)
        offsets = {}

        @lru_cache(None)
        def drawings(name):
            a, b = [gs[name]._getGlyphInstance() for gs in (neutral, dark)]
            if not a.isComposite():
                return np.asarray(a.coordinates), np.asarray(b.coordinates)
            before, after = [], []
            for ca, cb in zip(a.components, b.components):
                for comp, points, group in zip((ca, cb), drawings(ca.glyphName), (before, after)):
                    _, (xx, xy, yx, yy, dx, dy) = comp.getComponentInfo()
                    group.append(points @ np.array([[xx, xy], [yx, yy]]) + [dx, dy])
            if len(before) > 1:
                single = [glyf[c.glyphName].numberOfContours == 1 for c in a.components]
                shift = component_shifts(before, after, single)
                # Center repeated marks and built-up fractions in their cell.
                # A base letter remains the anchor for its attached marks.
                parts = [c.glyphName for c in a.components]
                if len(set(parts)) == 1 or "fraction" in parts:
                    shift -= (shift.min(axis=0) + shift.max(axis=0)) / 2
                shift = np.floor(shift + .5)
                offsets[name] = shift
                after = [part + delta for part, delta in zip(after, shift)]
            return np.vstack(before), np.vstack(after)

        for name in composites:
            drawings(name)
            masters[name].append(offsets[name])
        drawings.cache_clear()
    model = VariationModel(locations)
    for name in composites:
        tuples = font["gvar"].variations[name]
        for region, delta in zip(model.supports, model.getDeltas(masters[name])):
            append_outline(tuples, {**region, "EXPO": NEGATIVE}, delta)
