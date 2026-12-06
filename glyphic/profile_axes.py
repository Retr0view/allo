"""Interpolate terminal reach and draw exposure masters on compatible Allo contours."""
from collections import defaultdict

import numpy as np
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.iup import iup_delta
from fontTools.varLib.models import VariationModel

POSITIVE = (0, 1, 1)
NEGATIVE = (-1, -1, 0)
PHANTOMS = [(0, 0)] * 4


def outline_regions(font, name):
    """Combine tuples with identical support, resolving IUP against their own master."""
    points, controls = font["glyf"]._getCoordinatesAndControls(name, font["hmtx"].metrics)
    regions = defaultdict(lambda: np.zeros((len(points), 2)))
    for variation in font["gvar"].variations[name]:
        coords = variation.coordinates
        if None in coords:
            coords = iup_delta(coords, points, controls.endPts)
        regions[tuple(sorted(variation.axes.items()))] += coords
    return regions


def append_outline(tuples, axes, delta):
    delta = np.floor(delta + .5).astype(int)
    if delta.any():
        tuples.append(TupleVariation(axes, list(map(tuple, delta.tolist())) + PHANTOMS))


def normal_offset(points, ends, radius):
    """Offset each outgoing tangent and intersect with the incoming tangent.

    Coincident corner copies share a direction. The miter limit keeps narrow
    crotches from developing spikes as the dark master spreads into them.
    """
    points = np.asarray(points, dtype=float)
    shifts = np.zeros_like(points)
    start = 0
    for end in ends:
        contour = points[start:end + 1]
        edges = np.roll(contour, -1, axis=0) - contour
        lengths = np.linalg.norm(edges, axis=1)
        # One-unit edges are rounding noise in collapsed sharp corners.
        active = np.flatnonzero(lengths > 2)
        if len(active) > 1:
            tangents = edges[active] / lengths[active, None]
            normals = np.column_stack((-tangents[:, 1], tangents[:, 0]))
            index = np.searchsorted(active, np.arange(len(contour)))
            a, b = normals[index - 1], normals[index % len(active)]
            shifts[start:end + 1] = radius * (a + b) / np.maximum(.8, 1 + (a * b).sum(axis=1))[:, None]
        start = end + 1
    return shifts


def keep_in_base(region, delta):
    """Keep higher-order counter and trap refinements in the base design.

    Adding their full cross product with both new axes exceeds the 16-bit
    gvar header offset on dense glyphs. Include direct treatments and the
    two-axis adjustments that move a point by at least seven font units.
    """
    secondary = any(tag in {"CNTR", "CBAL", "SHLD", "TRAP"} for tag, _ in region)
    return secondary and (len(region) > 2 or (len(region) == 2 and np.abs(delta).max() < 7))


def add_profile_outlines(font, other, default_length):
    length = NEGATIVE if default_length == 100 else POSITIVE
    # The hand-drawn Thin master retains counters and joins at the light end.
    thin = font.getGlyphSet(location={"wght": 100, "ROND": 0})
    # Spread the actual Light/Regular/Black and sharp/rounded drawings so
    # short round caps and acute joins have the correct tangents at each end.
    locations = [(w, r) for w in (-1, 0, 1) for r in (-1, 0, 1)]
    dark_sets = [font.getGlyphSet(location={"wght": w, "ROND": r}, normalized=True)
                 for w, r in locations]
    model = VariationModel([{"wght": w, "ROND": r} for w, r in locations])
    for name in font.getGlyphOrder():
        glyph = font["glyf"][name]
        if glyph.numberOfContours <= 0:
            continue  # Components inherit the exposed contours of their bases.
        alternate = other["glyf"][name]
        if glyph.endPtsOfContours != alternate.endPtsOfContours or glyph.flags != alternate.flags:
            raise ValueError(f"Incompatible flare length masters for {name}")
        base = np.asarray(glyph.coordinates)
        target = np.asarray(thin[name]._getGlyphInstance().coordinates)
        # Keep the light outline centered in the original advance cell.
        center = (font["hmtx"][name][0] - thin[name].width) / 2
        light = target + normal_offset(target, glyph.endPtsOfContours, -22) + [center, 0] - base
        dark = [normal_offset(gs[name]._getGlyphInstance().coordinates, glyph.endPtsOfContours,
                              68 + 12 * w) for (w, _), gs in zip(locations, dark_sets)]
        original = outline_regions(font, name)
        opposite = outline_regions(other, name)
        tuples = font["gvar"].variations[name]
        # At full light each design converges on a hairline. Keep phantom
        # points independent and follow half the source advance change, so
        # optical size and weight still determine where that hairline sits.
        for region, deltas in original.items():
            if keep_in_base(region, deltas):
                continue
            translation = (deltas[-4, 0] + deltas[-3, 0]) / 2
            append_outline(tuples, {**dict(region), "EXPO": POSITIVE},
                           [translation, 0] - deltas[:-4])
        append_outline(tuples, {"EXPO": POSITIVE}, light)
        for region, delta in zip(model.supports, model.getDeltas(dark)):
            append_outline(tuples, {**region, "EXPO": NEGATIVE}, delta)
        # Reach changes both inserted shoulder points and how the existing
        # variation masters bend them. Keep the two endpoint drawings aligned.
        reach = {(): np.asarray(alternate.coordinates) - base}
        for region in sorted(original.keys() | opposite.keys()):
            reach[region] = opposite[region][:-4] - original[region][:-4]
        for region, delta in reach.items():
            if keep_in_base(region, delta):
                continue
            axes = {**dict(region), "FLEN": length}
            append_outline(tuples, axes, delta)
            append_outline(tuples, {**axes, "EXPO": POSITIVE}, -delta)
