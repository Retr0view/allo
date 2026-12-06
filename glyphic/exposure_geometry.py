"""Measure contour crossings while fitting compatible native exposure masters."""
import numpy as np


class CurveProbe:
    """Sample the same quadratic segments in each compatible drawing."""

    def __init__(self, flags, ends):
        indices, weights, next_point = [], [], []
        starts = []
        first = 0
        for end in ends:
            contour = list(range(first, end + 1))
            start = len(indices)
            starts.append(start)
            for i, index in enumerate(contour):
                prev = contour[i - 1]
                following = contour[(i + 1) % len(contour)]
                if flags[index] & 1:
                    indices.append((index, index, index))
                    weights.append((0, 1, 0))
                else:
                    # An adjacent off-curve point puts the endpoint halfway
                    # between the two controls. The on-curve endpoint, when
                    # explicit, already has its own sample.
                    left = 1 if flags[prev] & 1 else .5
                    right = 1 if flags[following] & 1 else .5
                    for t in ((.25, .5, .75) if left == 1 else (0, .25, .5, .75)):
                        a, b = left * (1 - t)**2, right * t**2
                        indices.append((prev, index, following))
                        weights.append((a, 1 - a - b, b))
            next_point.extend([*range(start + 1, len(indices)), start])
            first = end + 1
        self.indices = np.asarray(indices)
        self.weights = np.asarray(weights)[:, :, None]
        self.next_point = np.asarray(next_point)
        self.starts = starts

    def areas(self, points):
        a = (points[self.indices] * self.weights).sum(axis=1)
        b = a[self.next_point]
        return np.add.reduceat(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], self.starts) / 2

    def crossings(self, points):
        a = (points[self.indices] * self.weights).sum(axis=1)
        b = a[self.next_point]
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        overlaps = ((lo[:, 0, None] <= hi[:, 0]) & (lo[:, 1, None] <= hi[:, 1]))
        i, j = np.nonzero(np.triu(overlaps & overlaps.T, 1))
        v = b - a
        delta = a[j] - a[i]

        def cross(x, y):
            return x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]

        det = cross(v[i], v[j])
        t, u = cross(delta, v[j]), cross(delta, v[i])
        # Strict interior intersections exclude adjacent and coincident ends.
        margin = abs(det) * 1e-6
        low, high = np.minimum(det, 0) + margin, np.maximum(det, 0) - margin
        return np.count_nonzero((low < t) & (t < high) & (low < u) & (u < high))


def compatible_spread(points, delta, probe, inward=False):
    """Keep the largest tested spread whose path adds no sampled crossing."""
    baseline = probe.crossings(points)
    initial = probe.areas(points) if inward else None
    for fraction in (1, .84, .68, .52, .36, .20):
        candidate = np.floor(delta * fraction + .5)
        if inward:
            end = probe.areas(points + candidate)
            mid = probe.areas(points + candidate * .5)
            # Signed area is quadratic along a linear point interpolation.
            # Check its endpoint derivative and winding: opposite sides of a
            # narrow ring can trade places without any crossing at the tip.
            slope = (3 * end - 4 * mid + initial).sum()
            if np.any(end * initial < 0) or end.sum() >= 0 or slope < 0:
                continue
        if all(probe.crossings(points + candidate * step) <= baseline for step in (1, .5)):
            return candidate
    return np.zeros_like(delta)
