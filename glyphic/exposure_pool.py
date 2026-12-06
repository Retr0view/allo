"""Pool ink in concave open junctions of the darkest compatible outline."""
import numpy as np

from exposure_geometry import CurveProbe
from exposure_shoulders import SHOULDERS, fit_dark_shoulder


# Dark interpolation leaves little room at crossed strokes and acute forks.
# These limits include the clearance shared with accents, bars and ligatures.
POOL_LIMIT = {
    "dollar": 0, "theta": 0, "yen": 0, "logicalnot": .05, "hryvnia": .10,
    "asciicircum": .25, "commaaccent": .35, "asterisk": .45,
    "multiply": .45, "coloncurrency": .45, "K": .5, "k": .5, "w": .5,
    "iicyrillic": .5, "ereversedcyrillic": .5,
    "D": .45, "Ohorn": .25, "tildecomb": .25, "T": .25, "t": .25,
}


def pool_strength(name, weight):
    # The thin œ overlaps its two bases. Leave just this weight master alone.
    if weight == -1 and name in ("o", "e"):
        return 0
    # At Black the inner bowl of Đ and Ð already meets the overlay bar.
    if weight == 1 and name in ("D", "crossbar_short.uc"):
        return 0
    return POOL_LIMIT.get(name.split(".")[0], 1)


def _open_pool(contour, radius):
    edges = np.roll(contour, -1, axis=0) - contour
    distance = np.r_[0, np.cumsum(np.linalg.norm(edges, axis=1))]
    total = distance[-1]
    sigma = min(radius, .07 * total)
    if sigma < 1:
        return np.zeros_like(contour)

    def at(positions):
        return np.stack([np.interp(positions % total, distance, np.r_[c, c[0]])
                         for c in contour.T], axis=-1)

    arc = distance[:-1]
    offsets = np.linspace(-2.8, 2.8, 25)
    samples = at(arc[:, None] + sigma * offsets)
    weights = np.exp(-.5 * offsets**2)
    move = np.average(samples, axis=1, weights=weights) - contour
    tangent = at(arc + .38 * sigma) - at(arc - .38 * sigma)
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    normal /= np.maximum(1, np.linalg.norm(normal, axis=1))[:, None]
    # At a concave turn the local arc average enters the white space.
    # A shallow upward bias leaves more ink on top of a bar than below it.
    inward_turn = np.sum(normal * move, axis=1) > 0
    move *= inward_turn[:, None] * (1 + .16 * normal[:, 1, None])
    # Preserve the registration of the outside strokes and terminals.
    low, high = contour.min(axis=0), contour.max(axis=0)
    return np.where((contour == low) | (contour == high), 0, move)


def viscous_open_delta(glyph, neutral, dark, probe):
    """Return additional native deltas at full Viscosity and dark Exposure."""
    neutral = np.asarray(neutral, dtype=float)
    dark = np.asarray(dark, dtype=float)
    areas = probe.areas(dark)
    move = np.zeros_like(dark)
    first = 0
    for end, area in zip(glyph.endPtsOfContours, areas):
        section = slice(first, end + 1)
        if area < -1:
            # Thin strokes have less spread and pool over a shorter arc.
            spread = np.linalg.norm(dark[section] - neutral[section], axis=1)
            radius = np.percentile(spread, 85)
            move[section] = _open_pool(dark[section], radius)
        first = end + 1
    if np.max(abs(move)) < 1:
        return np.zeros_like(dark)
    crossings = probe.crossings(dark)
    next_index = np.arange(1, len(dark) + 1)
    ends = np.array(glyph.endPtsOfContours)
    next_index[ends] = np.r_[0, ends[:-1] + 1]
    edges = dark[next_index] - dark
    significant = np.linalg.norm(edges, axis=1) > 4
    for strength in (.84, .56, .28):
        delta = np.rint(strength * move)
        fitted = dark + delta
        direction = np.sum((fitted[next_index] - fitted) * edges, axis=1)
        if np.any(direction[significant] < 0):
            continue
        if all(probe.crossings(dark + offset) <= crossings
               for step in (.25, .5, .75, 1)
               for offset in (step * delta, np.rint(step * delta))):
            return delta
    return np.zeros_like(dark)


def bubble_delta(points, flags, ends, areas):
    """Fit enclosed counters toward an ellipse with the same area and center."""
    delta = np.zeros_like(points)
    first = 0
    for end, hole_area in zip(ends, areas):
        section = slice(first, end + 1)
        first = end + 1
        p = points[section]
        tags = np.asarray(flags[section])
        # Straight polygon counters need extra points to turn continuously.
        if hole_area < 180 or len(p) < 6 or np.count_nonzero((tags & 1) == 0) < 3:
            continue
        probe = CurveProbe(tags, [len(p) - 1])
        m = np.zeros((len(probe.indices), len(p)))
        np.add.at(m, (np.arange(len(m))[:, None], probe.indices), probe.weights[..., 0])
        xy = np.einsum("ij,jk->ik", m, p)
        b = np.roll(xy, -1, axis=0)
        cross = xy[:, 0] * b[:, 1] - b[:, 0] * xy[:, 1]
        area = cross.sum() / 2
        if np.ptp(xy, axis=0).min() < 12:
            continue
        center = ((xy + b) * cross[:, None]).sum(axis=0) / (6 * area)
        x, y = (xy - center).T
        nx, ny = (b - center).T
        # Area moments of the filled counter, independent of node density.
        cross = x * ny - nx * y
        xx = np.sum((x * x + x * nx + nx * nx) * cross) / (12 * area)
        yy = np.sum((y * y + y * ny + ny * ny) * cross) / (12 * area)
        xy_m = np.sum((2 * x * y + x * ny + nx * y + 2 * nx * ny) * cross) / (24 * area)
        eig, axes = np.linalg.eigh([[xx, xy_m], [xy_m, yy]])
        axes[:, 0] *= np.linalg.det(axes)
        if eig[0] <= 0:
            continue
        # Cap a large change in aspect for a very thin triangular counter.
        aspect = (eig[1] / eig[0])**.5
        target_aspect = max(aspect**.46, aspect * .58)
        radius = np.sqrt(area / np.pi)
        original = np.sqrt(eig)
        local = np.einsum("ij,jk->ik", xy - center, axes) / original
        radial = np.maximum(1e-6, np.linalg.norm(local, axis=1))
        turn = local[:, 0] * np.roll(local[:, 1], -1) - local[:, 1] * np.roll(local[:, 0], -1)
        if radial.min() < .18 or np.any(turn < -.01):
            continue
        oval = local / radial[:, None] * (radius * np.array([target_aspect**-.5, target_aspect**.5]))
        desired = np.einsum("ij,kj->ik", oval, axes) + center
        shift = np.linalg.lstsq(m, desired - xy, rcond=1e-7)[0]
        target = p + shift
        # The compatible quadratic can only approximate an ellipse. Restore
        # the sampled area exactly after its controls have been fitted.
        trial_area = probe.areas(target)[0]
        if trial_area <= 0:
            continue
        target = center + (target - center) * np.sqrt(area / trial_area)
        # Each hole keeps its ink-free area at the full-strength target.
        delta[section] = target - p
    return delta


def viscosity_delta(name, glyph, neutral, dark_offset, probe):
    # Both treatments act on the already exposed drawing. Keep its silhouette
    # and advances, including the last closed eye in the e family.
    dark = neutral + np.floor(dark_offset + .5)
    pool = viscous_open_delta(glyph, neutral, dark, probe)
    if name in SHOULDERS and pool.any():
        pool = (fit_dark_shoulder(name, neutral, dark - neutral + pool, glyph.flags)
                - fit_dark_shoulder(name, neutral, dark - neutral, glyph.flags))
    areas = probe.areas(dark)
    bubbles = bubble_delta(dark, glyph.flags, glyph.endPtsOfContours, areas)
    if not bubbles.any() and (name not in SHOULDERS or not pool.any()):
        return np.rint(pool)
    trial = pool + .75 * bubbles
    baseline = probe.crossings(dark)
    for strength in (1, .6, .3):
        delta = np.rint(strength * trial)
        if all(probe.crossings(dark + np.rint(t * delta)) <= baseline
               for t in (.25, .5, .75, 1)):
            return delta
    return np.zeros_like(pool)
