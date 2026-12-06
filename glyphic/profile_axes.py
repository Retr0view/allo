"""Interpolate terminal reach and draw exposure masters on compatible Allo contours."""
from collections import defaultdict
from itertools import product
from unicodedata import category

import numpy as np

from exposure_geometry import CurveProbe, compatible_spread
from exposure_joins import curved_contours, exposed_joins
from exposure_pool import pool_strength, viscosity_delta
from exposure_shoulders import fit_dark_shoulder
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.builder import buildDeltaSetIndexMap
from fontTools.varLib.iup import iup_delta
from fontTools.varLib.varStore import OnlineVarStoreBuilder
from fontTools.varLib.models import VariationModel

POSITIVE = (0, 1, 1)
NEGATIVE = (-1, -1, 0)
# Only the terminal F2DOT14 coordinate clears the remaining ink.
BURN_OUT = (1 - 1 / 16384, 1, 1)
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


def normal_offset(points, ends, radius, bandwidth=1.4):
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

    # A corner and its Bézier handles must spread together. Normalize the
    # displacement field in design space, weighting by the represented edge
    # length so duplicated points at sharp corners cannot dominate the turn.
    sigma = bandwidth * abs(radius)
    distances = ((points[:, None] - points) ** 2).sum(axis=2)
    weights = np.exp(-distances / (2 * sigma ** 2)) * np.minimum(spans, sigma)
    total = weights.sum(axis=1, keepdims=True)
    return np.einsum("ij,jk->ik", weights, shifts) / np.maximum(total, 1e-10)


# Counter order follows the compatible source drawings, including rotated e.
E_EYES = {"e": 1, "eogonek": 1, "eturn": 1, "ae": 2, "e.sups": 1}
FIGURE_COUNTERS = {
    "eight": {1: (.466, .480), 2: (.380, .433)},
    "eight.sups": {1: (.466, .480), 2: (.380, .433)},
    "zero": {1: (.478, .770)}, "zero.sups": {1: (.478, .770)},
}


def dark_offset(name, glyph_set, weight, probe, curved):
    glyph = glyph_set[name]._getGlyphInstance()
    start = np.asarray(glyph.coordinates, dtype=float)
    # Raised figures, combining marks and small punctuation should spread in
    # proportion to their drawing. Keep the full range on full-size letters.
    extent = np.ptp(start, axis=0).max()
    radius = {-1: 52, 0: 210, 1: 245}[weight] * min(1, extent / 1100)
    delta = fitted_offset(start, glyph, probe, radius, ((4, 1.4), (4, 2.4)))
    delta = exposed_joins(start, glyph, delta, radius, probe, curved)
    delta = fit_dark_shoulder(name, start, delta, glyph.flags)
    if weight == -1:
        return delta
    scales = {E_EYES[name]: (0, 0)} if name in E_EYES else FIGURE_COUNTERS.get(name, {})
    ends = glyph.endPtsOfContours
    for index, scale in scales.items():
        section = slice(ends[index - 1] + 1, ends[index] + 1)
        neutral = start[section]
        dark = neutral + delta[section]
        center = (neutral.min(axis=0) + neutral.max(axis=0)) / 2
        anchor = (dark.min(axis=0) + dark.max(axis=0)) / 2
        delta[section] = anchor + (neutral - center) * scale - neutral
    if name in ("_part.zerodot", "_part.zerodot.ss05"):
        # Keep a corridor on each side of the dot inside the closing zero.
        zero = glyph_set["zero"]._getGlyphInstance()
        hole = np.asarray(zero.coordinates)[zero.endPtsOfContours[0] + 1:]
        width = .66 * FIGURE_COUNTERS["zero"][1][0] * np.ptp(hole[:, 0])
        dark = start + delta
        center = (dark.min(axis=0) + dark.max(axis=0)) / 2
        delta = center + (dark - center) * min(1, width / np.ptp(dark[:, 0])) - start
    return delta


def fitted_offset(start, glyph, probe, radius, candidates):
    # Try a more local field first. If a tight return folds, a wider field
    # can keep the neighboring points together and preserve more stroke.
    best = np.zeros_like(start)
    best_size = 0
    for steps, bandwidth in candidates:
        points = start.astype(float)
        for _ in range(steps):
            points += normal_offset(points, glyph.endPtsOfContours, radius / steps, bandwidth)
        offset = points - start
        accepted = compatible_spread(start, offset, probe, inward=radius < 0)
        size = np.linalg.norm(accepted)
        if size > best_size:
            best, best_size = accepted, size
        if np.array_equal(accepted, np.floor(offset + .5)):
            break
    return best


def eye_intermediate(glyph, name, weight):
    # The reference eye is still about 41% wide and 27% tall at -75.
    # A straight line to the closed endpoint would leave 25% on both axes.
    points = np.asarray(glyph.coordinates)
    adjustment = np.zeros_like(points, dtype=float)
    if weight != -1:
        index = E_EYES[name]
        ends = glyph.endPtsOfContours
        section = slice(ends[index - 1] + 1, ends[index] + 1)
        eye = points[section]
        center = (eye.min(axis=0) + eye.max(axis=0)) / 2
        adjustment[section] = (eye - center) * (.163, .023)
    return adjustment


def finish_exposure_mapping(font):
    """Taper small details as the spread fills a join or the stroke vanishes."""
    axes = [a.axisTag for a in font["fvar"].axes]
    store = OnlineVarStoreBuilder(axes)
    indices = []
    for tag in axes:
        if tag in DETAIL_AXES or tag == "CTST":
            # By the hairline, independent cuts can be wider than the stroke.
            # At the dark end the spread fills their relief. Both treatments
            # taper in outline space while the source metrics stay in effect.
            supports, deltas = [], []
            for side, amount in ((NEGATIVE, 16384), (POSITIVE, -16384)):
                for exposure in ((0, .74, 1), (.74, 1, 1), NEGATIVE):
                    supports.append({tag: side, "EXPO": exposure})
                    deltas.append(amount)
            store.setSupports(supports)
            indices.append(store.storeDeltas(deltas))
        elif tag == "VISC":
            # Make the material response native for every client. It starts
            # below dark Exposure and reaches the dial value at full spread.
            store.setSupports([{"VISC": POSITIVE},
                               {"VISC": POSITIVE, "EXPO": (-1, -1, -.35)}])
            indices.append(store.storeDeltas([-16384, 16384]))
        elif tag == "FLEN":
            # Every reach tuple is linear in FLEN. Taper that coordinate
            # once, instead of storing its positive Exposure inverse on every
            # glyph. This also keeps dense gvar headers within 16 bits.
            store.setSupports([{"FLEN": side, "EXPO": POSITIVE} for side in (NEGATIVE, POSITIVE)])
            indices.append(store.storeDeltas([16384, -16384]))
        else:
            indices.append(0xFFFFFFFF)
    avar = font["avar"]
    avar.majorVersion = 2
    avar.table.VarIdxMap = buildDeltaSetIndexMap(indices)
    avar.table.VarStore = store.finish()
    avar.segments["EXPO"].update({-.75: -.753, -.5: -.508, -.25: -.258, .4: .19, .8: .74, .99: .987})


def keep_in_base(region, delta):
    """Keep higher-order counter and trap refinements in the base design.

    Adding their full cross product with both new axes exceeds the 16-bit
    gvar header offset on dense glyphs. Include direct treatments and the
    two-axis adjustments that move a point by at least seven font units.
    """
    secondary = any(tag in DETAIL_AXES for tag, _ in region)
    return secondary and (len(region) > 2 or (len(region) == 2 and np.abs(delta).max() < 7))


def add_light_contrast(tuples, base, ends, hairline, advance, sources, model):
    # At +80 the reference still carries its uprights after its crossbars
    # have gone fine. The last part of the range converges on a hairline.
    # Compact detached marks retain their own proportions during thinning.
    active = np.ones((len(base), 1))
    first = 0
    for end in ends:
        section = slice(first, end + 1)
        if np.ptp(base[section], axis=0).max() < 400:
            active[section] = 0
        first = end + 1
    masters = []
    for source in sources:
        drawing = np.asarray(source._getGlyphInstance().coordinates)
        centered = hairline + [(source.width - advance) / 2, 0]
        masters.append(np.floor((centered - drawing) * [-.28, .09] * active + .5))
    for region, delta in zip(model.supports, model.getDeltas(masters)):
        append_outline(tuples, {**region, "EXPO": (0, .74, 1)}, delta)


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
    # Geometric signs retain their balance between horizontal and vertical
    # strokes. Use the same treatment on case and stylistic alternates.
    signs = {n.split(".")[0] for cp, n in font.getBestCmap().items()
             if category(chr(cp))[0] in "PSM" and category(chr(cp)) != "Sc"}
    signs -= {"at", "ampersand"}
    signs.add("_zero_percent")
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
        probe = CurveProbe(glyph.flags, glyph.endPtsOfContours)
        erosion = fitted_offset(target, glyph, probe, -23, ((1, .05), (4, 1.4), (4, 2.4), (4, 4)))
        light = target + erosion + [center, 0] - base
        curved = curved_contours(target, glyph)
        dark = [dark_offset(name, gs, loc["wght"], probe, curved)
                for loc, gs in zip(locations, dark_sets)]
        viscous = []
        for gs, loc, offset in zip(dark_sets, locations, dark):
            source = gs[name]._getGlyphInstance()
            neutral = np.asarray(source.coordinates, dtype=float)
            strength = pool_strength(name, loc["wght"])
            pool = viscosity_delta(name, source, neutral, offset, probe) if strength else np.zeros_like(neutral)
            viscous.append(np.rint(strength * pool))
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
            if set(dict(region)).intersection(("FLAR", "CHSL")) and not DETAIL_AXES.intersection(dict(region)):
                append_outline(tuples, {**dict(region), "EXPO": NEGATIVE}, -deltas[:-4])
        append_outline(tuples, {"EXPO": POSITIVE}, light)
        # Pull the final hairline into one point. Use the already rounded
        # endpoint so all contours (including counters) arrive together.
        hairline = base + np.floor(light + .5)
        anchor = np.floor((hairline.min(axis=0) + hairline.max(axis=0)) / 2 + .5)
        append_outline(tuples, {"EXPO": BURN_OUT}, anchor - hairline)
        if name.split(".")[0] not in signs:
            add_light_contrast(tuples, base, glyph.endPtsOfContours, hairline,
                               font["hmtx"][name][0], (gs[name] for gs in dark_sets), model)
        # Quantize each complete master before differencing: rounding each
        # interaction separately can separate coincident cap points again.
        dark_masters = [np.floor(offset + .5) for offset in dark]
        for region, delta in zip(model.supports, model.getDeltas(dark_masters)):
            append_outline(tuples, {**region, "EXPO": NEGATIVE}, delta)
        # avar activates VISC only as Exposure approaches its dark endpoint.
        for region, delta in zip(model.supports, model.getDeltas(viscous)):
            append_outline(tuples, {**region, "VISC": POSITIVE}, delta)
        if name in E_EYES:
            mids = [eye_intermediate(gs[name]._getGlyphInstance(), name, loc["wght"])
                    for loc, gs in zip(locations, dark_sets)]
            for region, delta in zip(model.supports, model.getDeltas(mids)):
                append_outline(tuples, {**region, "EXPO": (-1, -.753, 0)}, delta)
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
            if not DETAIL_AXES.intersection(dict(region)):
                append_outline(tuples, {**axes, "EXPO": NEGATIVE}, -delta)


def compact_large_glyphs(font):
    # A gvar glyph has a 16-bit offset to its point data. In drawings close
    # to this limit, combine complete delta arrays with identical support.
    # Sparse arrays retain their own interpolation masks.
    tags = [a.axisTag for a in font["fvar"].axes]
    for tuples in font["gvar"].variations.values():
        if sum(4 + len(v.compileIntermediateCoord(tags) or b"") for v in tuples) < 64000:
            continue
        dense, compact = {}, []
        for v in tuples:
            region = tuple(sorted(v.axes.items()))
            if None in v.coordinates:
                compact.append(v)
            elif region in dense:
                dense[region] += v
            else:
                dense[region] = v
                compact.append(v)
        tuples[:] = compact
