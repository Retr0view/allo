"""Calibrate Counter balance against movement of the drawn outline."""
from functools import lru_cache
from itertools import product
from math import cos, pi, sin

import numpy as np
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel, supportScalar


def outline_samples(glyph):
    """Quadratic positions and tangents, including TrueType's implied on-curves."""
    indices, positions, tangents = [], [], []
    first = 0
    for last in glyph.endPtsOfContours:
        ring = list(range(first, last + 1))
        first = last + 1
        nodes = []
        for i, j in zip(ring, ring[1:] + ring[:1]):
            on = bool(glyph.flags[i] & 1)
            nodes.append((on, (i, i)))
            if not on and not glyph.flags[j] & 1:
                nodes.append((True, (i, j)))
        for k, (on, a) in enumerate(nodes):
            if not on:
                continue
            line, b = nodes[(k + 1) % len(nodes)]
            c = b if line else nodes[(k + 2) % len(nodes)][1]
            for t in (.2113248654, .7886751346):
                s = 1 - t
                pos = (s, t, 0) if line else (s*s, 2*s*t, t*t)
                tan = (-1, 1, 0) if line else (-2*s, 2*(s-t), 2*t)
                indices.append(a + b + c)
                positions.append(np.repeat(pos, 2) / 2)
                tangents.append(np.repeat(tan, 2) / 2)
    return np.array(indices), np.array(positions), np.array(tangents)


def calibrated_edges(base, inner, outer, samples, outer_limit, closed_traps):
    indices, position, tangent = samples
    # Vectorization runs over physical masters, then curve samples. A normal
    # measures motion across the edge; sliding a handle along a bar barely counts.
    # Measure tangents halfway into each cut so facets born at a sharp corner count.
    base_tangent = np.einsum('msic,si->msc', base[:, indices], tangent)

    def strength(edge):
        corners = edge[:, indices]
        movement = np.einsum('msic,si->msc', corners, position)
        direction = base_tangent + .5 * np.einsum('msic,si->msc', corners, tangent)
        length = np.hypot(direction[..., 0], direction[..., 1])
        cross = movement[..., 0]*direction[..., 1] - movement[..., 1]*direction[..., 0]
        return np.sqrt(np.sum(cross**2 / np.maximum(length, 1.e-12), axis=1))

    norms = [strength(inner), strength(outer)]
    for i, norm in enumerate(norms):
        solo = norm < 1.e-7
        (inner, outer)[i][solo] = (outer, inner)[i][solo]
        norm[solo] = norms[1-i][solo]
    target = np.minimum(norms[0], norms[1] * outer_limit)
    if closed_traps is not None:
        target = np.minimum(target, target[closed_traps])
    for edge, norm in zip((inner, outer), norms):
        gain = np.divide(target, norm, out=np.ones_like(norm), where=norm > 0)
        edge *= gain[:, None, None]

    result = []
    unrepresentable = np.zeros(len(target), dtype=bool)
    for balance in (0, .25, .5, .75, 1):
        field = cos(balance*pi/2)*inner + sin(balance*pi/2)*outer
        actual = strength(field)
        gain = np.divide(target, actual, out=np.ones_like(target), where=actual > 0)
        best = np.floor(field * gain[:, None, None] + .5)
        actual = strength(best)
        best_error = np.abs(actual - target)
        # One font unit can noticeably change a tiny eye. Match the strength
        # of the rounded drawing which will actually be stored in the TTF.
        for _ in range(2):
            gain *= np.divide(target, actual, out=np.ones_like(target), where=actual > 0)
            candidate = np.floor(field * gain[:, None, None] + .5)
            actual = strength(candidate)
            err = np.abs(actual - target)
            better = err < best_error
            best[better], best_error[better] = candidate[better], err[better]
        # Small symbols sometimes straddle a rounding threshold on every
        # handle at once. Try both adjacent symmetric roundings at those masters.
        if np.any(best_error > .035 * target):
            scaled = field * gain[:, None, None]
            for threshold in (.3, .7):
                candidate = np.sign(scaled) * np.floor(np.abs(scaled) + threshold)
                err = np.abs(strength(candidate) - target)
                better = err < best_error
                best[better], best_error[better] = candidate[better], err[better]
        if balance in (0, 1):
            unrepresentable |= (target > 0) & (best_error > .35 * target)
        result.append(best)
    return np.stack(result), unrepresentable


@lru_cache(maxsize=256)
def master_grid(axes):
    locations = [dict(zip((tag for tag, _ in axes), values))
                 for values in product(*(values for _, values in axes))]
    model = VariationModel(locations, axisOrder=[tag for tag, _ in axes])
    # Apply the same interpolation decomposition to all outline coordinates.
    inverse = np.array(model.getDeltas(list(np.eye(len(locations)))))
    return locations, model.supports, inverse


def calibrate_glyph(font, name, glyph, variations, angular=False):
    if not any('CBAL' in v.axes for v in variations):
        return
    levels = {}
    for v in variations:
        if 'CNTR' in v.axes or 'CBAL' in v.axes:
            for tag, (_, peak, _) in v.axes.items():
                if tag not in ('CNTR', 'CBAL'):
                    levels.setdefault(tag, {0.}).add(peak)
    # A deep ink trap changes the angle and length of the edge at a join.
    # Measure that edge again with the well open before routing tension.
    if angular and any('TRAP' in v.axes for v in variations):
        levels['TRAP'] = {0., .5, 1.}
    grid = tuple((tag, tuple(sorted(values))) for tag, values in sorted(levels.items()))
    locations, supports, inverse = master_grid(grid)
    static = np.array(glyph.coordinates, dtype=float)
    shape = np.broadcast_to(static, (len(locations), *static.shape)).copy()
    inner_mid, inner_high, outer_mid, outer_high = (np.zeros_like(shape) for _ in range(4))
    original, _ = font['glyf']._getCoordinatesAndControls(name, font['hmtx'].metrics)
    for v in variations:
        physical = {k: reg for k, reg in v.axes.items() if k not in ('CNTR', 'CBAL')}
        weight = np.array([supportScalar(loc, physical) for loc in locations])
        if not weight.any():
            continue
        if None in v.coordinates:
            v.calcInferredDeltas(original, glyph.endPtsOfContours)
            v.roundDeltas()
        delta = weight[:, None, None] * np.asarray(v.coordinates[:-4])
        t = v.axes.get('CNTR', (0, 0, 0))[1]
        if 'CBAL' in v.axes:
            if t == 0:
                outer_mid += delta
            if t >= 0:
                outer_high += delta
        elif t < 0:
            inner_mid -= delta
        elif t > 0:
            inner_high += delta
        else:
            shape += delta
    inner_high += inner_mid
    outer_mid += inner_mid
    outer_high += inner_high
    neutral = shape - inner_mid
    samples = outline_samples(glyph)
    outer_limit = 1.25 if name in {"at", "copyright", "registered"} else 1.60
    if angular:
        # Keep a facet within the reach of its original straight limbs.
        outer_limit = 1.
    closed_traps = None
    if 'TRAP' in levels:
        closed_traps = [locations.index({**loc, 'TRAP': 0.}) for loc in locations]
    mid, small_mid = calibrated_edges(neutral, inner_mid.copy(), outer_mid, samples, outer_limit, closed_traps)
    high, small_high = calibrated_edges(neutral, inner_high.copy(), outer_high, samples, outer_limit, closed_traps)
    if angular:
        # A long terminal can move only in whole font units. At the hairline
        # its first step can outweigh an entire notch. Keep the viable drawing
        # steady at such a master, throughout both halves of the tension dial.
        single = small_mid | small_high
        for fields, original_inner in ((mid, inner_mid), (high, inner_high)):
            fields[:, single] = np.floor(original_inner[single] + .5)
    variations[:] = [v for v in variations if 'CBAL' not in v.axes]

    def append(region, values):
        coords = GlyphCoordinates(values.tolist())
        if region:
            variations.append(TupleVariation(region, list(coords) + [(0, 0)] * 4))
        else:
            glyph.coordinates += coords

    # Store balance 50 in the default outline. Other knots encode their
    # difference from that midpoint on the two halves of the normalized axis.
    # All corrections cancel exactly at zero tension, even between physical masters.
    knots = ((-1, -1, -.5), (-1, -.5, 0), None, (0, .5, 1), (.5, 1, 1))
    for index, support in enumerate(knots):
        region = {'CBAL': support} if support else {}
        m = mid[index] - (mid[2] if support else inner_mid)
        h = high[index] - (high[2] if support else inner_high)
        for field, t in ((m, 0), (h-m, 1)):
            deltas = np.floor(np.einsum('ij,jkc->ikc', inverse, field) + .5).astype(int)
            for s, d in zip(supports, deltas):
                if not d.any():
                    continue
                axes = {**s, **region}
                if t:
                    append({**axes, 'CNTR': (0, 1, 1)}, d)
                else:
                    append(axes, d)
                    append({**axes, 'CNTR': (-1, -1, 0)}, -d)


def calibrate_balance(font, angular_names):
    for name in font.getGlyphOrder():
        glyph = font['glyf'][name]
        if glyph.numberOfContours > 0:
            calibrate_glyph(font, name, glyph, font['gvar'].variations[name], name in angular_names)
