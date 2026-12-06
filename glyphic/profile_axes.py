"""Interpolate terminal reach and draw exposure masters on compatible Allo contours."""
from collections import defaultdict
from itertools import product

import numpy as np
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.builder import buildDeltaSetIndexMap
from fontTools.varLib.iup import iup_delta
from fontTools.varLib.varStore import OnlineVarStoreBuilder
from fontTools.varLib.models import VariationModel

POSITIVE = (0, 1, 1)
NEGATIVE = (-1, -1, 0)
# Normalized coordinate for +99 after the Exposure segment map.
BURN_OUT = (.987, 1, 1)
DETAIL_AXES = {"CNTR", "CBAL", "SHLD", "TRAP"}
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
    spans = np.zeros(len(points))
    start = 0
    for end in ends:
        contour = points[start:end + 1]
        edges = np.roll(contour, -1, axis=0) - contour
        lengths = np.linalg.norm(edges, axis=1)
        spans[start:end + 1] = (lengths + np.roll(lengths, 1)) / 2
        # One-unit edges are rounding noise in collapsed sharp corners.
        active = np.flatnonzero(lengths > 2)
        if len(active) > 1:
            tangents = edges[active] / lengths[active, None]
            normals = np.column_stack((-tangents[:, 1], tangents[:, 0]))
            index = np.searchsorted(active, np.arange(len(contour)))
            a, b = normals[index - 1], normals[index % len(active)]
            shifts[start:end + 1] = radius * (a + b) / np.maximum(.8, 1 + (a * b).sum(axis=1))[:, None]
        start = end + 1
    if radius <= 0:
        return shifts

    # A corner and its Bézier handles must spread together. Normalize the
    # displacement field in design space, weighting by the represented edge
    # length so duplicated points at sharp corners cannot dominate the turn.
    sigma = 1.4 * radius
    distances = ((points[:, None] - points) ** 2).sum(axis=2)
    weights = np.exp(-distances / (2 * sigma ** 2)) * np.minimum(spans, sigma)
    total = weights.sum(axis=1, keepdims=True)
    return np.einsum("ij,jk->ik", weights, shifts) / np.maximum(total, 1e-10)


def dark_offset(glyph, weight):
    # Four small outward steps keep the field local as counters close. A
    # single offset of this size would overshoot a tight shoulder or serif.
    points = np.asarray(glyph.coordinates, dtype=float)
    start = points.copy()
    radius = {-1: 52, 0: 210, 1: 245}[weight]
    for _ in range(4):
        points += normal_offset(points, glyph.endPtsOfContours, radius / 4)
    return points - start


def finish_exposure_mapping(font):
    """Let outline-only refinements reach their defaults as the last ink goes."""
    axes = [a.axisTag for a in font["fvar"].axes]
    store = OnlineVarStoreBuilder(axes)
    indices = []
    for tag in axes:
        if tag in DETAIL_AXES:
            supports = [{tag: side, "EXPO": BURN_OUT} for side in (NEGATIVE, POSITIVE)]
            deltas = [16384, -16384]
            if tag == "TRAP":
                # Strong negative exposure fills the tight joins. Close the
                # well with the spreading strokes before its lips overlap.
                supports.append({tag: POSITIVE, "EXPO": (-1, -1, -.35)})
                deltas.append(-16384)
            store.setSupports(supports)
            indices.append(store.storeDeltas(deltas))
        else:
            indices.append(0xFFFFFFFF)
    avar = font["avar"]
    avar.majorVersion = 2
    avar.table.VarIdxMap = buildDeltaSetIndexMap(indices)
    avar.table.VarStore = store.finish()
    avar.segments["EXPO"].update({-.75: -.753, -.5: -.508, -.25: -.258, .4: .19, .8: .74, .99: BURN_OUT[0]})


def keep_in_base(region, delta):
    """Keep higher-order counter and trap refinements in the base design.

    Adding their full cross product with both new axes exceeds the 16-bit
    gvar header offset on dense glyphs. Include direct treatments and the
    two-axis adjustments that move a point by at least seven font units.
    """
    secondary = any(tag in DETAIL_AXES for tag, _ in region)
    return secondary and (len(region) > 2 or (len(region) == 2 and np.abs(delta).max() < 7))


def add_profile_outlines(font, other, default_length):
    length = NEGATIVE if default_length == 100 else POSITIVE
    # The hand-drawn Thin master retains counters and joins at the light end.
    thin = font.getGlyphSet(location={"wght": 100, "ROND": 0})
    # Spread the actual Light/Regular/Black and sharp/rounded drawings so
    # short round caps and acute joins have the correct tangents at each end.
    locations = [dict(wght=w, ROND=r, opsz=o)
                 for w, r, o in product((-1, 0, 1), repeat=3)]
    dark_sets = [font.getGlyphSet(location=loc, normalized=True) for loc in locations]
    model = VariationModel(locations)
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
        dark = [dark_offset(gs[name]._getGlyphInstance(), loc["wght"])
                for loc, gs in zip(locations, dark_sets)]
        original = outline_regions(font, name)
        opposite = outline_regions(other, name)
        tuples = font["gvar"].variations[name]
        # Center the hairline in its advance without moving the phantom points.
        # Mirror sparse source tuples using their original IUP masks. Rounding
        # inferred deltas would leave fractional loops in the blank drawing.
        sparse = defaultdict(list)
        for variation in tuples:
            if None in variation.coordinates:
                sparse[tuple(sorted(variation.axes.items()))].append(variation)
        for region, deltas in original.items():
            if keep_in_base(region, deltas):
                continue
            translation = (deltas[-4, 0] + deltas[-3, 0]) / 2
            inverse = [translation, 0] - deltas[:-4]
            support = {**dict(region), "EXPO": POSITIVE}
            for variation in sparse[region]:
                coords, controls = font["glyf"]._getCoordinatesAndControls(name, font["hmtx"].metrics)
                inverse += iup_delta(variation.coordinates, coords, controls.endPts)[:-4]
                flipped = [None if pair is None else (-pair[0], -pair[1])
                           for pair in variation.coordinates[:-4]]
                tuples.append(TupleVariation(support, flipped + PHANTOMS))
            append_outline(tuples, support, inverse)
        append_outline(tuples, {"EXPO": POSITIVE}, light)
        # Pull the final hairline into one point. Use the already rounded
        # endpoint so all contours (including counters) arrive together.
        hairline = base + np.floor(light + .5)
        anchor = np.floor((hairline.min(axis=0) + hairline.max(axis=0)) / 2 + .5)
        append_outline(tuples, {"EXPO": BURN_OUT}, anchor - hairline)
        # Quantize each complete master before differencing: rounding each
        # interaction separately can separate coincident cap points again.
        dark_masters = [np.floor(offset + .5) for offset in dark]
        for region, delta in zip(model.supports, model.getDeltas(dark_masters)):
            append_outline(tuples, {**region, "EXPO": NEGATIVE}, delta)
        # Reach changes both inserted shoulder points and how the existing
        # variation masters bend them. Keep the two endpoint drawings aligned.
        reach = {(): np.asarray(alternate.coordinates) - base}
        for region in sorted(original.keys() | opposite.keys()):
            reach[region] = opposite[region][:-4] - original[region][:-4]
        for region, delta in reach.items():
            if keep_in_base(region, delta):
                continue
            delta = np.floor(delta + .5)
            axes = {**dict(region), "FLEN": length}
            append_outline(tuples, axes, delta)
            append_outline(tuples, {**axes, "EXPO": POSITIVE}, -delta)
