"""Flats at diagonal joins and numeral shelves, in the sharp source's point order."""
from math import hypot


# Inner wedges and the exterior vertices on the opposite side of the stroke.
# Exterior moves are fractions of the local stem weight. A flat top or foot
# widens at both ends while its cap or baseline height stays fixed.
CAPS = {
    'A': ((62,), ((5, -.14, 0), (15, .14, 0))),
    'Aogonek': ((60,), ((5, -.14, 0), (9, .14, 0))),
    'M': ((25, 72, 99), ((16, .15, 0), (35, -.15, 0), (82, .15, 0), (90, -.15, 0))),
    'N': ((23, 68), ((15, .18, 0), (59, -.18, 0))),
    'V': ((22,), ((45, .16, 0), (55, -.16, 0))),
    'W': ((22, 47, 87), ((31, -.14, 0), (39, .14, 0), (70, .14, 0),
                           (79, -.14, 0), (96, .14, 0), (104, -.14, 0))),
    'Y': ((24,), ((6, 0, -.22), (47, 0, -.22))),
}


def diagonal_joins(name, coords, sides, corners, ledges, layout, wall):
    base = name.split('.')[0]
    if name not in CAPS and base not in ('one', 'four', 'seven'):
        return
    mapping, indices, _, ends = layout
    corners_by_start = {row[0][0]: row for row in corners}
    extent = min(wall, .13 * (max(y for _, y in coords) - min(y for _, y in coords)))

    stops = [*indices[1:], len(mapping)]

    def nodes(group):
        return [point for k in group for point in range(indices[k], stops[k])]

    # Every acute turn or shelf initially pins the two adjacent strokes.
    # A moved vertex transfers gradually along each connecting limb, which
    # keeps the side of a diagonal eye straight across intermediate handles.
    pins = {}
    for group, *_ in corners:
        pins.update(dict.fromkeys(nodes(group), (0., 0.)))
    for a, b, middle, *_ in ledges:
        pins.update(dict.fromkeys(nodes([a, *middle, b]), (0., 0.)))
    inner, outer = pins.copy(), pins.copy()

    def move_outline(start, dx, dy):
        group = corners_by_start[start][0] if start in corners_by_start else [start]
        outer.update(dict.fromkeys(nodes(group), (dx * extent, dy * extent)))

    def cut_flat(group, before, after):
        # The lips separate across the two strokes. The slight depth follows
        # their bisector, so the floor tilts with the shoulder of an N or 1.
        points = nodes(group)
        a, b = coords[points[0]], coords[points[-1]]
        p, q = coords[indices[before]], coords[indices[after]]
        ax, ay, bx, by = p[0] - a[0], p[1] - a[1], q[0] - b[0], q[1] - b[1]
        al, bl = hypot(ax, ay), hypot(bx, by)
        if min(al, bl) < 1:
            return
        ax, ay, bx, by = ax / al, ay / al, bx / bl, by / bl
        sx, sy = ax + bx, ay + by
        length = hypot(sx, sy)
        if length < .1:
            return
        sx, sy = sx / length, sy / length
        nx, ny = sy, -sx
        if (ax - bx) * nx + (ay - by) * ny < 0:
            nx, ny = -nx, -ny
        half = min(.11 * extent, .22 * min(al, bl))
        depth = .32 * half
        for offset, i in enumerate(points):
            transverse = half * (1 - 2 * offset / max(1, len(points) - 1))
            inner[i] = transverse * nx - depth * sx, transverse * ny - depth * sy

    if name in CAPS:
        tips, exterior = CAPS[name]
        for first in tips:
            group, _, _, before, after, _ = corners_by_start[first]
            cut_flat(group, before, after)
        for start, dx, dy in exterior:
            move_outline(start, dx, dy)
        if name in ('A', 'Aogonek'):
            for group, *_ in corners:
                if ends[0] < indices[group[0]] and group[0] not in tips:
                    side = -1 if coords[indices[group[0]]][0] < coords[indices[tips[0]]][0] else 1
                    inner.update(dict.fromkeys(nodes(group), (.07 * extent * side, 0.)))
    else:
        for a, b, middle, before, after in ledges:
            cut_flat([a, *middle, b], before, after)
        if base == 'four':
            # Spread every vertex of the closed figure's eye; at the open
            # alternate the shelf alone defines the negative space.
            if len(ends) == 2:
                start = ends[0] + 1
                xmin, xmax = min(x for x, _ in coords[start:]), max(x for x, _ in coords[start:])
                for i in range(start, len(coords)):
                    inner[i] = (.085 * extent * (2 * coords[i][0] - xmin - xmax) / max(1, xmax - xmin), 0.)
            exterior = (16, 35, 43) if len(ends) == 2 else (16, 56, 64)
            if name.endswith('.sups'):
                exterior = (14, 32, 39)
            for first, side in zip(exterior, (-1, 1, 1)):
                move_outline(first, .14 * side, 0)
        elif base == 'seven':
            group = (24, 30) if name.endswith('.sups') else (26, 33)
            outer.update(dict.fromkeys(nodes(range(group[0], group[1] + 4)), (.14 * extent, 0.)))
        else:
            tips = (20, 28) if '.foot' in name else (27, 34) if name.endswith('.sups') else (28, 36)
            for first in tips:
                move_outline(first, -.14, -.07)

    for target, fixed in ((sides[1], inner), (sides[0], outer)):
        first = 0
        for last in ends:
            anchors = sorted(i for i in fixed if first <= i <= last)
            for a, b in zip(anchors, anchors[1:] + anchors[:1]):
                span = list(range(a, b + 1)) if a < b else [*range(a, last + 1), *range(first, b + 1)]
                if len(span) < 2:
                    continue
                traveled = [0.]
                for j, k in zip(span, span[1:]):
                    traveled.append(traveled[-1] + hypot(coords[k][0] - coords[j][0], coords[k][1] - coords[j][1]))
                for i, distance in zip(span[:-1], traveled):
                    t = distance / traveled[-1] if traveled[-1] else 0
                    target[i] = tuple(round((1 - t) * u + t * v) for u, v in zip(fixed[a], fixed[b]))
            first = last + 1
