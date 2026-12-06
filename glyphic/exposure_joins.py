"""Fit the open joins of an exposed drawing on its original quadratic points."""
import numpy as np


def curved_contours(sharp, glyph):
    """Distinguish drawn curves from the collapsed controls of a sharp corner."""
    result = []
    first = 0
    for end in glyph.endPtsOfContours:
        points = sharp[first:end + 1]
        on = np.asarray(glyph.flags[first:end + 1]) & 1
        first = end + 1
        a, b = np.roll(points, 1, axis=0), np.roll(points, -1, axis=0)
        a = np.where(np.roll(on, 1)[:, None], a, (a + points) / 2)
        b = np.where(np.roll(on, -1)[:, None], b, (b + points) / 2)
        chord, control = b - a, points - a
        area = abs(chord[:, 0] * control[:, 1] - chord[:, 1] * control[:, 0])
        bow = area / (2 * np.maximum(1, np.linalg.norm(chord, axis=1)))
        result.append(bool(np.any((on == 0) & (bow > 4))))
    return result


def straight_length(edges, aligned, spans, index, step, tangent):
    length = spans[index]
    for distance in range(1, len(edges)):
        j = (index + step * distance) % len(edges)
        along = edges[j] @ tangent
        if spans[j] > 1 and (not aligned[j] or along <= 0):
            break
        length += max(0, along)
    return length


def round_inside_joins(neutral, dark, flags, spread):
    edges = np.roll(neutral, -1, axis=0) - neutral
    spans = np.max(np.abs(edges), axis=1)
    axes = np.argmax(abs(edges), axis=1)
    aligned = np.min(abs(edges), axis=1) <= .012 * spans
    runs = np.flatnonzero(aligned & (spans > 80))
    corrected = False
    for incoming, outgoing in zip(runs, np.roll(runs, -1)):
        if axes[incoming] == axes[outgoing]:
            continue
        along = np.eye(2)[axes[incoming]] * np.sign(edges[incoming, axes[incoming]])
        across = np.eye(2)[axes[outgoing]] * np.sign(edges[outgoing, axes[outgoing]])
        if along[0] * across[1] - along[1] * across[0] <= 0:
            continue
        end = outgoing if outgoing > incoming else outgoing + len(edges)
        join = np.arange(incoming + 1, end + 1) % len(edges)
        if (len(join) < 3 or not (flags[join[0]] & flags[join[-1]] & 1)
                or np.any(flags[join[1:-1]] & 1) or np.ptp(neutral[join], axis=0).max() > 100):
            continue

        before = straight_length(edges, aligned, spans, incoming, -1, along)
        after = straight_length(edges, aligned, spans, outgoing, 1, across)
        n1, n2 = np.array([-along[1], along[0]]), np.array([-across[1], across[0]])
        corner = neutral[join[0]] * abs(n1) + neutral[join[-1]] * abs(n2)
        d1, d2 = min(spread, after * .45), min(spread, before * .45)
        corner += d1 * n1 + d2 * n2
        # Reserve space for the other end of a shared bar. Each control is
        # the intersection of two tangents to the quarter-circle.
        entry = (corner - dark[incoming]) @ along
        exit_length = (dark[(outgoing + 1) % len(edges)] - corner) @ across
        radius = max(0, min(spread * .72, before * .49 - d2, after * .49 - d1,
                            entry - 2, exit_length - 2))
        dark[join[0]], dark[join[-1]] = corner - radius * along, corner + radius * across
        count = len(join) - 2
        angles = ((np.arange(count) + .5) * np.pi / (2 * count))[:, None]
        controls = (np.sin(angles) * along - np.cos(angles) * across) / np.cos(np.pi / (4 * count))
        dark[join[1:-1]] = corner + radius * (across - along + controls)
        corrected = True
    return corrected


def soften_returns(points, radius):
    # Average along this contour only. Sampling by arc length prevents a
    # cluster of coincident controls at a shoulder from pinning its tip.
    edges = np.roll(points, -1, axis=0) - points
    distance = np.r_[0, np.cumsum(np.linalg.norm(edges, axis=1))]
    total = distance[-1]
    if total < 1:
        return points
    sigma = min(radius, total * .045)
    samples = np.linspace(-2.8, 2.8, 25)
    weights = np.exp(-samples**2 / 2)
    positions = (distance[:-1, None] + samples * sigma) % total
    means = [np.average(np.interp(positions, distance, np.r_[col, col[0]]),
                        axis=1, weights=weights) for col in points.T]
    return np.column_stack(means)


def exposed_joins(start, glyph, delta, radius, probe, curved):
    original = start + delta
    fitted = original.copy()
    first = 0
    for end, has_curve in zip(glyph.endPtsOfContours, curved):
        section = slice(first, end + 1)
        contour = fitted[section]
        spread = min(radius, np.percentile(np.linalg.norm(delta[section], axis=1), 93))
        flags = np.asarray(glyph.flags[section])
        has_fillet = round_inside_joins(start[section], contour, flags, spread)
        if has_curve and not has_fillet:
            contour += .65 * (soften_returns(contour, spread * .65) - contour)
        first = end + 1

    if np.array_equal(fitted, original):
        return delta

    # Short returns may already be near contact. Back off the adjustment if
    # it introduces a fold at a master or halfway through the interpolation.
    next_point = np.arange(1, len(start) + 1)
    ends = np.array(glyph.endPtsOfContours)
    next_point[ends] = np.r_[0, ends[:-1] + 1]
    edges = start[next_point] - start

    def directions(points):
        return np.sum(edges * (points[next_point] - points), axis=1)

    safe = (np.linalg.norm(edges, axis=1) > 2) & (directions(original) >= 0)
    limits = [probe.crossings(start + s * delta) for s in (.5, 1)]
    for amount in (1, .6, .3):
        candidate = np.floor(original + amount * (fitted - original) - start + .5)
        if (np.all(directions(start + candidate)[safe] >= 0)
                and all(probe.crossings(start + s * candidate) <= limit
                        for s, limit in zip((.5, 1), limits))):
            return candidate
    return delta
