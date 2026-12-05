"""Convex exterior arcs paired with the inner Counter tension treatments.

All point indices refer to the carved, trap-expanded outlines. Only off-curve
handles between the listed anchors move. Component glyphs inherit their bases.
"""
from math import hypot, sqrt

from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from open_counters import tighten_arc

# Anchors, x and y extrema, corresponding hole index, and strength.
BOWL_GROUPS = {
    'o O': (((0, 5, 10, 15, 0), 0, 5, 1, 0.46),),
    'ohorn ohorntilde Ohorn': (((0, 5, 10, 15), 0, 5, 1, 0.46),),
    'b': (((45, 0, 4), 0, 4, 1, 0.28),),
    'd': (((4, 8, 12), 8, 4, 1, 0.28),),
    'p': (((26, 30, 34), 30, 34, 1, 0.28),),
    'q': (((20, 24, 28), 24, 20, 1, 0.28),),
    'g': (((35, 39, 44), 39, 35, 1, 0.28),),
    'a.1 aogonek.1 dong': (((0, 4, 8), 4, 0, 1, 0.28),),
    'thorn': (((28, 32, 36), 32, 36, 1, 0.28),),
    'eth': (((7, 11, 15, 19), 15, 11, 1, 0.28),),
    'becyrillic': (((40, 0, 4, 8), 0, 4, 1, 0.26),),
    'becyrillic.SRB': (((78, 82, 86), 82, 86, 1, 0.26), ((0, 4), 4, 0, 1, 0.26)),
    'afii10048': (((11, 16, 21), 16, 21, 1, 0.26),),
    'iucyrillic': (((26, 31, 36), 31, 36, 1, 0.26),),
    'iucyrillic.BGR': (((28, 33, 38), 33, 38, 1, 0.26),),
    'o.sups ordmasculine': (((0, 4, 8, 12, 0), 0, 4, 1, 0.24),),
    'a aogonek': (((4, 8, 12), 8, 4, 1, 0.12),),
    'a.sups ordfeminine': (((3, 6, 10), 6, 3, 1, 0.23),),
    'e.sups': (((7, 11, 15), 7, 11, 1, 0.24),),
    'D': (((14, 0, 5), 0, 5, 1, 0.2),),
    'njecyrillic': (((39, 43, 47), 43, 39, 1, .80),),
    'ljecyrillic': (((24, 28, 32), 28, 24, 1, .80),),
    'P R': (((10, 14, 18), 14, 10, 1, 0.36),),
    'Thorn': (((14, 18, 22), 18, 22, 1, 0.36),),
    'OE': (((1, 6, 11), 6, 1, 1, 0.2),),
    'B': (((8, 12, 16), 12, 8, 2, 0.29), ((17, 21, 25), 21, 25, 1, 0.32)),
    'theta': (((0, 4, 8), 0, 4, 2, 0.16), ((9, 13, 17), 9, 13, 1, 0.18)),
}

CURRENCY_SECTORS = {
    'peso': (((37, 41, 45), 41, 37, 1, 0.2),),
    'uni20BD': (((37, 41, 45), 41, 37, 1, 0.2),),
    'baht': (((27, 31, 35), 31, 27, 2, 0.18), ((36, 40, 44), 40, 44, 1, 0.2)),
    'bitcoin': (((50, 54, 58), 54, 33, 2, 0.18), ((59, 63, 67), 63, 85, 1, 0.2)),
}

BOWLS = {n: v for group, v in BOWL_GROUPS.items() for n in group.split()}
BOWLS.update(CURRENCY_SECTORS)

# Exterior arch or lobe, the pair of anchors measuring its wall, and per-arc tapers.
LETTER_SECTORS = {
    'n': (((42, 45, 49), (45, 0), (0.72, 1)),),
    'h': (((39, 42, 46), (42, 0), (0.72, 1)),),
    'eng': (((21, 24, 28), (24, 61), (0.72, 1)),),
    'm': (((26, 29, 32), (29, 90), (0.72, 0.72)), ((37, 40, 44), (40, 65), (0.72, 1))),
    'r': (((24, 28), (28, 48), (1,)),),
    'u': (((0, 3, 7), (3, 27), (0.72, 1)),),
    'uogonek': (((0, 3, 7), (3, 27), (0.72, 1)),),
    'c': (((0, 4, 9), (4, 44), (0.6, 1)), ((9, 14, 18), (14, 36), (1, 0.6))),
    'e': (((0, 4, 8), (4, 26), (0.55, 1)), ((8, 12, 16), (12, 43), (1, 1))),
    'eturn': (((0, 4, 8), (4, 26), (0.55, 1)), ((8, 12, 16), (12, 43), (1, 1))),
    'eogonek': (((3, 7), (3, 25), (1,)), ((7, 11, 15), (11, 74), (1, 1))),
    'ae': (((85, 0, 4, 8), (0, 96), (0.55, 0.8, 0.55)), ((43, 47, 51), (47, 105), (0.7, 1)),
         ((77, 81, 85), (81, 60), (0.55, 0.7))),
    's': (((65, 0, 4, 8), (4, 22), (0.55, 1, 0.55)),
         ((30, 33, 37, 41), (37, 58), (0.55, 1, 0.55))),
}

LETTER_GAINS = {
    'n': 0.17,
    'h': 0.17,
    'eng': 0.17,
    'm': 0.17,
    'r': 0.175,
    'u': 0.17,
    'uogonek': 0.17,
    'c': 0.117,
    'e': 0.088,
    'eturn': 0.088,
    'eogonek': 0.088,
    'ae': 0.088,
    's': 0.08,
}

# X-height poles, regular and black ink ratios, minimum gain at black.
LETTER_INK = {
    'n': (45, 10, 0.14, 0.3, 0.32),
    'h': (42, 10, 0.14, 0.3, 0.32),
    'eng': (24, 0, 0.14, 0.3, 0.32),
    'm': (29, 0, 0.14, 0.29, 0.32),
    'r': (28, 0, 0.15, 0.29, 1.0),
    'u': (37, 3, 0.14, 0.3, 0.32),
    'uogonek': (37, 3, 0.14, 0.3, 0.32),
    'c': (14, 4, 0.14, 0.3, 0.23),
    'e': (12, 4, 0.14, 0.25, 0.23),
    'eturn': (12, 4, 0.14, 0.25, 0.23),
    'eogonek': (11, 3, 0.14, 0.25, 0.23),
    'ae': (38, 0, 0.14, 0.23, 0.35),
    's': (37, 4, 0.13, 0.24, 0.15),
}

# Exterior anchor chain, measurement axis, two wall anchors, gain and movement cap.
GRAPHIC_SECTORS = {
    'zero': (((0, 4, 8, 12, 0), 0, 0, 24, 0.29, 0.1885),),
    'zero.sups': (((0, 4, 8, 12, 0), 0, 0, 22, 0.25, 0.1625),),
    '_zero_percent': (((0, 4, 8), 0, 0, 28, 0.15, 0.0975), ((11, 15, 19), 0, 11, 20, 0.15, 0.0975)),
    'degree': (((0, 4, 8, 12, 0), 0, 0, 24, 0.15, 0.0975),),
    'numero': (((89, 93, 97, 101, 89), 0, 101, 117, 0.15, 0.0975),),
    'uni2315': (((0, 5, 10, 15, 18), 0, 15, 54, 0.13, 0.0845),
         ((36, 0), 1, 0, 49, 0.09, 0.0585)),
    'currency': (((0, 3, 6), 1, 3, 96, 0.15, 0.0975), ((23, 26, 29), 0, 26, 92, 0.15, 0.0975),
         ((46, 49, 52), 1, 49, 104, 0.15, 0.0975), ((69, 72, 75), 0, 72, 100, 0.15, 0.0975)),
    'infinity': (((0, 4, 8), 0, 4, 39, 0.27, 0.18), ((18, 22, 26), 0, 22, 58, 0.27, 0.18)),
    'ampersand': (((0, 3, 7, 10), 1, 3, 67, 0.24, 0.16),
         ((12, 16, 20, 24, 28), 1, 20, 93, 0.22, 0.15)),
    'section': (((34, 37, 41), 0, 37, 102, 0.14, 0.091),
         ((77, 80, 84), 0, 80, 94, 0.14, 0.091)),
    'two': (((42, 46, 51, 56), 1, 46, 24, 0.18, 0.117),),
    'two.sups': (((35, 38, 42, 45), 1, 38, 20, 0.15, 0.0975),),
    'three': (((91, 0, 4, 8), 1, 4, 26, 0.17, 0.1105),
         ((78, 82, 86, 90), 1, 82, 60, 0.17, 0.1105)),
    'three.sups': (((77, 0, 4, 7), 1, 4, 22, 0.14, 0.091),
         ((66, 69, 73, 76), 1, 69, 51, 0.14, 0.091)),
    'five': (((79, 83, 0, 5, 9), 1, 5, 27, 0.17, 0.1105),),
    'five.sups': (((69, 72, 0, 4, 7), 1, 4, 21, 0.14, 0.091),),
    'six': (((46, 0, 5, 10, 15, 19), 1, 5, 54, 0.17, 0.1105),),
    'six.sups': (((38, 0, 4, 8, 12, 15), 1, 4, 45, 0.15, 0.0975),),
    'nine': (((37, 41, 46, 0, 5, 10), 1, 46, 63, 0.17, 0.1105),),
    'nine.sups': (((29, 33, 37, 0, 4, 7), 1, 37, 51, 0.15, 0.0975),),
    'six.ss01': (((36, 40, 45), 0, 40, 63, 0.17, 0.1105),
         ((0, 5, 8), 0, 5, 51, 0.17, 0.1105)),
    'nine.ss01': (((0, 4, 9), 0, 4, 53, 0.17, 0.1105),
         ((13, 18, 21), 0, 18, 71, 0.17, 0.1105)),
    'eight': (((30, 0, 4, 8, 12), 1, 4, 38, 0.22, 0.145),
         ((13, 17, 21, 25, 29), 1, 21, 62, 0.13, 0.085)),
    'eight.sups': (((27, 0, 4, 8, 11), 1, 4, 33, 0.19, 0.13),
         ((12, 15, 19, 23, 26), 1, 19, 51, 0.115, 0.08)),
}


# U with horn shares the arch of u; use its unaltered shoulder to gauge x-height.
LETTER_SECTORS['uhorn'] = LETTER_SECTORS['u']
LETTER_GAINS['uhorn'] = LETTER_GAINS['u']
LETTER_INK['uhorn'] = (37, 3, .14, .30, .32)


def shift_chain(shifts, coords, flags, ends, anchors, gains, limits, preserve_extrema=False):
    first = next((end + 1 for end in reversed(ends) if end < anchors[0]), 0)
    last = next(end for end in ends if end >= anchors[0])
    for a, b, gain, limit in zip(anchors, anchors[1:], gains, limits):
        handles = range(a + 1, b) if a < b else [*range(a + 1, last + 1), *range(first, b)]
        if handles:
            tighten_arc(shifts, coords, flags, a, b, gain, limit, handles, preserve_extrema)


def bowl_shifts(name, coords, flags, ends):
    shifts = GlyphCoordinates.zeros(len(coords))
    for anchors, side, pole, hole, strength in BOWLS[name]:
        xs, ys = zip(*coords[ends[hole - 1] + 1:ends[hole] + 1])
        rx, ry = (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
        wall_x = min(abs(coords[side][0] - x) for x in (min(xs), max(xs)))
        wall_y = min(abs(coords[pole][1] - y) for y in (min(ys), max(ys)))
        # Match the inner curve's maximum quarter displacement in both dimensions.
        chamber_ratio = sqrt(rx * ry / max(1, (rx + wall_x) * (ry + wall_y)))
        limit = strength * hypot(min(rx, 2 * wall_x), min(ry, 2 * wall_y)) * chamber_ratio / 4
        shift_chain(shifts, coords, flags, ends, anchors, [.30] * len(anchors), [limit] * len(anchors))
    return shifts


def letter_shifts(name, coords, flags, ends):
    shifts = GlyphCoordinates.zeros(len(coords))
    top, bottom, regular, black, floor = LETTER_INK[name]
    height = abs(coords[top][1] - coords[bottom][1])
    outer, inner = LETTER_SECTORS[name][0][1]
    thickness = abs(coords[outer][1] - coords[inner][1]) / max(1, height)
    progress = max(0, min(1, (thickness - regular) / (black - regular)))
    weight_scale = 1 - progress * (1 - floor)
    for anchors, (outside, inside), tapers in LETTER_SECTORS[name]:
        wall = abs(coords[outside][1] - coords[inside][1])
        gains = [LETTER_GAINS[name] * taper * weight_scale for taper in tapers]
        shift_chain(shifts, coords, flags, ends, anchors, gains, [gain * wall for gain in gains])
    return shifts


def graphics_shifts(name, coords, flags, ends):
    shifts = GlyphCoordinates.zeros(len(coords))
    for anchors, axis, p, q, gain, wall_limit in GRAPHIC_SECTORS[name]:
        limit = wall_limit * abs(coords[p][axis] - coords[q][axis])
        shift_chain(shifts, coords, flags, ends, anchors, [gain] * len(anchors), [limit] * len(anchors), True)
    return shifts


def at_shifts(coords, flags, ends, exterior):
    """Tighten the spiral and the letter inside it at their own stroke widths."""
    shifts = GlyphCoordinates.zeros(len(coords))
    wrap_wall = min(coords[78][0] - coords[9][0], coords[14][1] - coords[73][1],
                    coords[83][1] - coords[4][1], coords[19][0] - coords[68][0])
    eye_wall = min(coords[99][0] - coords[36][0], coords[40][1] - coords[111][1],
                   coords[103][1] - coords[32][1])
    if exterior:
        # Keep the outer lowercase bowl clear of the spiral surrounding it.
        gap = min(coords[36][0] - coords[78][0], coords[73][1] - coords[40][1],
                  coords[32][1] - coords[83][1])
        wrap = (0, 4, 9, 14, 19, 24)
        bowl = (29, 32, 36, 40, 44)
        bowl_limit = min(.23 * eye_wall, .18 * gap)
        wrap_tapers = (.55, 1, 1, 1, .6)
        bowl_tapers = (.5, 1, 1, .5)
    else:
        wrap = (64, 68, 73, 78, 83, 87)
        bowl = (99, 103, 107, 111, 99)
        bowl_limit = .23 * eye_wall
        wrap_tapers = (.6, 1, 1, 1, .55)
        bowl_tapers = (1, 1, 1, 1)
    # The taper lets the open end and the spiral-to-stem join keep their angle.
    for anchors, tapers, gain, limit in ((wrap, wrap_tapers, .22, .27 * wrap_wall),
                                         (bowl, bowl_tapers, .18, bowl_limit)):
        shift_chain(shifts, coords, flags, ends, anchors, [gain * t for t in tapers],
                    [limit * t for t in tapers], True)
    return shifts
