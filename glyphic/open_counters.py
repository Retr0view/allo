"""Interior curve spans in the carved outlines, after terminal and trap insertion."""
from math import hypot

from fontTools.misc.fixedTools import otRound
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates


# Inner vertical tangent, inner apex, outer apex. The first n/h quarter wraps.
ARCHES = {
    "n": ((67, 0, 45), (4, 0, 45)),
    "eng": ((57, 61, 24), (65, 61, 24)),
    "h": ((64, 0, 42), (4, 0, 42)),
    "m": ((62, 65, 40), (69, 65, 40), (87, 90, 29), (94, 90, 29)),
    "r": ((52, 48, 28),),
    "u": ((23, 27, 3), (31, 27, 3)),
    "uogonek": ((23, 27, 3), (31, 27, 3)),
    "uhorn": ((23, 27, 3), (31, 27, 3)),
}

# Inner and outer extrema followed by the main and terminal-side handles.
APERTURES = {
    "c": ((40, 36, 9, 14, (37, 38, 39), (34, 35)),
          (40, 44, 9, 4, (41, 42, 43), (45, 46))),
    "e": ((22, 26, 8, 4, (23, 24, 25), (27, 28)),),
    "eogonek": ((21, 25, 7, 3, (22, 23, 24), (26, 27)),),
    "eturn": ((22, 26, 8, 4, (23, 24, 25), (27, 28)),),
    "ae": ((56, 60, 85, 81, (57, 58, 59), (61, 62)),),
}


def arch_shifts(name, coords, flags):
    shifts = GlyphCoordinates.zeros(len(coords))
    for stem, apex, outside in ARCHES[name]:
        x_stem, y_stem = coords[stem]
        x_apex, y_apex = coords[apex]
        wall = abs(coords[outside][1] - y_apex)
        span = min(abs(x_apex - x_stem), abs(y_apex - y_stem))
        gain = .17 * min(1, wall / max(1, .47 * span))
        length = len(coords)
        step = 1 if (apex - stem) % length < (stem - apex) % length else -1
        for offset in range(1, ((apex - stem) * step) % length):
            i = (stem + step * offset) % length
            assert not flags[i] & 1, (name, i)
            x, y = coords[i]
            shifts[i] = otRound(gain * (x_stem - x)), otRound(gain * (y_apex - y))
    return shifts


def aperture_shifts(name, coords, flags):
    shifts = GlyphCoordinates.zeros(len(coords))
    strength = .25 if name == "c" else .19
    for side, pole, outer_side, outer_pole, main, returning in APERTURES[name]:
        center = coords[pole][0], coords[side][1]
        radii = abs(coords[side][0] - center[0]), abs(coords[pole][1] - center[1])
        wall = abs(coords[side][0] - coords[outer_side][0]), abs(coords[pole][1] - coords[outer_pole][1])
        for handles, gain in ((main, strength), (returning, strength / 2)):
            for i in handles:
                assert not flags[i] & 1, (name, i)
                delta = []
                for value, origin, radius, ink in zip(coords[i], center, radii, wall):
                    u = max(-1, min(1, (value - origin) / max(1, radius)))
                    delta.append(otRound(gain * min(radius, 2 * ink) * u * (1 - abs(u))))
                shifts[i] = delta
    return shifts


def tighten_arc(shifts, coords, flags, first, last, gain, limit, handles=None, preserve_extrema=False, central_fallback=False):
    """Tighten one span with the two anchors and their tangent directions fixed."""
    if handles is None:
        handles = range(first + 1, last)
    assert handles and flags[first] & flags[last] & 1 and not any(flags[i] & 1 for i in handles)
    ax, ay = coords[first]
    bx, by = coords[last]
    ux, uy = coords[handles[0]][0] - ax, coords[handles[0]][1] - ay
    vx, vy = coords[handles[-1]][0] - bx, coords[handles[-1]][1] - by
    determinant = ux * vy - uy * vx
    if abs(determinant) < .00001:
        return
    u = ((bx - ax) * vy - (by - ay) * vx) / determinant
    v = ((bx - ax) * uy - (by - ay) * ux) / determinant
    if min(u, v) < 1:
        return
    cx, cy = ax + u * ux, ay + u * uy
    move = [True, True]
    if preserve_extrema:
        # Some superior figures overshoot their nominal extrema. Keep the
        # overshooting dimension fixed while shaping the other dimension.
        for axis, corner in enumerate((cx, cy)):
            low, high = sorted((coords[first][axis], coords[last][axis]))
            move[axis] = (low - 1e-6 <= corner <= high + 1e-6 and
                          all(low <= coords[i][axis] <= high for i in handles))
    offsets = [(cx - coords[i][0] if move[0] else 0, cy - coords[i][1] if move[1] else 0)
               for i in handles]
    if central_fallback and not any(move) and len(handles) >= 3:
        # Keep the overshooting end handles of hooks like j intact. A middle
        # handle can still tighten the turn within its existing coordinate box.
        corner = [min(max(v, min(coords[first][k], coords[last][k])),
                      max(coords[first][k], coords[last][k])) for k, v in enumerate((cx, cy))]
        for j in range(1, len(handles) - 1):
            x, y = coords[handles[j]]
            offsets[j] = corner[0] - x, corner[1] - y
    gain = min(gain, max(0, limit) / max(1, max(hypot(x, y) for x, y in offsets)))
    for i, (dx, dy) in zip(handles, offsets):
        shifts[i] = otRound(dx * gain), otRound(dy * gain)


def s_shifts(name, coords, flags):
    shifts = GlyphCoordinates.zeros(len(coords))
    lower = min(coords[22][1] - coords[4][1], coords[0][0] - coords[26][0])
    upper = min(coords[37][1] - coords[58][1], coords[61][0] - coords[33][0])
    for anchors, wall in (((19, 22, 26, 29), lower), ((54, 58, 61, 64), upper)):
        for start, end, gain in zip(anchors, anchors[1:], (.0715, .13, .0715)):
            tighten_arc(shifts, coords, flags, start, end, gain, .115 * wall)
    return shifts


# Each open figure bowl lists its on-curve anchors, the inner vertical extremum
# and which side of the bowl carries the stroke. Superiors have their own masters.
FIGURES = {
    "two": (((16, 20, 24, 28), 24, 1),),
    "three": (((22, 26, 30, 34), 26, -1), ((52, 56, 60, 64), 60, 1)),
    "five": (((23, 27, 31, 35, 39), 27, -1),),
    "six": (((32, 36, 41), 36, 1),),
    "nine": (((23, 27, 32), 27, -1),),
    "two.sups": (((14, 17, 20, 23), 20, 1),),
    "three.sups": (((19, 22, 25, 28), 22, -1), ((45, 48, 51, 54), 51, 1)),
    "five.sups": (((18, 21, 25, 28, 31), 21, -1),),
    "six.sups": (((27, 30, 34), 30, 1),),
    "nine.sups": (((18, 21, 25), 21, -1),),
}


def figure_shifts(name, coords, flags):
    shifts = GlyphCoordinates.zeros(len(coords))
    for anchors, apex, side in FIGURES[name]:
        wall = max(y * side for x, y in coords) - side * coords[apex][1]
        for j, (first, last) in enumerate(zip(anchors, anchors[1:])):
            taper = .65 if len(anchors) > 3 and j in (0, len(anchors) - 2) else 1
            gain = (.19 * .85 if name.endswith(".sups") else .19) * taper
            tighten_arc(shifts, coords, flags, first, last, gain, gain * .75 * wall)
    return shifts
