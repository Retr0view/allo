"""Small ink wells at selected bowl, shoulder and crossing joins."""
from itertools import product
from math import hypot

from fontTools.misc.fixedTools import otRound
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel


# Each entry identifies the two ends of an existing ledge (one point at a
# sharp junction) and its regular-weight depth in the 2048-unit design.
# These are the finished outlines, after the other axes have been built.
SITES = {
    'at': ((28, 29, 48), (44, 45, 28)),
    'ampersand': ((30, 30, 32),),
    'registered': ((74, 74, 13),),
    'section': ((41, 42, 28), (84, 85, 28)),
    'infinity': ((13, 13, 25), (31, 31, 25)),
    'sterling': ((95, 95, 30),),
    'B': ((16, 17, 26),), 'vecyrillic': ((15, 15, 20),),
    'becyrillic': ((35, 36, 30),),
    'a': ((61, 0, 36),), 'a.sups': ((51, 0, 19),),
    'a.1': ((12, 13, 28), (42, 43, 30)),
    'b': ((8, 9, 28), (40, 41, 32)),
    'd': ((16, 17, 32), (48, 0, 28)),
    'p': ((21, 22, 28), (38, 39, 32)),
    'q': ((15, 16, 32), (32, 33, 28)),
    'thorn': ((23, 24, 32), (40, 41, 32)),
    'eth': ((23, 24, 26),),
    'h': ((39, 39, 44),), 'eng': ((21, 21, 44),),
    'u': ((0, 0, 38),), 'uhorn': ((0, 0, 38),),
    'uogonek': ((0, 0, 38),), 'u.sups': ((0, 0, 19),),
    'six': ((41, 42, 34),), 'nine': ((32, 33, 34),),
    'six.ss01': ((27, 27, 25),), 'nine.ss01': ((40, 40, 25),),
    'six.sups': ((34, 35, 18),), 'nine.sups': ((25, 26, 18),),
    'eight': ((12, 13, 26), (29, 30, 26)),
    'eight.sups': ((11, 12, 14), (26, 27, 14)),
}


def well(coords, ends, first, last, depth, roundness):
    contour = next(i for i, end in enumerate(ends) if end >= first)
    start = ends[contour - 1] + 1 if contour else 0
    end = ends[contour]
    a, b = coords[first], coords[last]
    p, q = coords[first - 1 if first > start else end], coords[last + 1 if last < end else start]

    def direction(origin, neighbor):
        dx, dy = neighbor[0] - origin[0], neighbor[1] - origin[1]
        length = hypot(dx, dy)
        return dx / max(length, 1), dy / max(length, 1), length

    ax, ay, al = direction(a, p)
    bx, by, bl = direction(b, q)
    ux, uy = ax + bx, ay + by
    length = hypot(ux, uy)
    if min(al, bl, length) < .01:
        return [(0, 0)] * 6
    ux, uy = ux / length, uy / length
    # The shoulders sit on the adjacent tangents. The two middle controls
    # straddle the bottom, so the opening widens smoothly with Roundness.
    reach = min(depth, .90 * min(al, bl))
    # A shorter well collapses when its handles are rounded to font units.
    if reach < 4:
        return [(0, 0)] * 6
    mouth = reach * (.30 + .18 * roundness)
    opening = reach * (.20 + .19 * roundness)
    floor = reach * (1.08 - .29 * roundness)
    nx, ny = uy, -ux
    if (ax - bx) * nx + (ay - by) * ny < 0:
        nx, ny = -nx, -ny
    radius = reach * (.14 + .14 * roundness)
    out = []
    for vx, vy, sign in ((ax, ay, 1), (bx, by, -1)):
        spread_x, spread_y = sign * nx * opening, sign * ny * opening
        lip = (vx * mouth + spread_x, vy * mouth + spread_y)
        # A short tangent at each lip blends the relief into the original limb.
        handle = (vx * mouth * .28 + spread_x, vy * mouth * .28 + spread_y)
        bottom = (-ux * floor + sign * nx * radius, -uy * floor + sign * ny * radius)
        out.extend((lip, handle, bottom) if sign == 1 else (bottom, handle, lip))
    return [(otRound(x), otRound(y)) for x, y in out]


def add_join_traps(font):
    tags = ('wght', 'ROND', 'opsz')
    locations = [dict(zip(tags, values)) for values in product((100, 400, 900), (0, 50, 100), (9, 14, 32))]
    model = VariationModel([font.normalizeLocation(loc) for loc in locations], axisOrder=tags)
    sets = [font.getGlyphSet(location={**loc, 'TRAP': 0}) for loc in locations]
    for name, sites in SITES.items():
        glyph = font['glyf'][name]
        # Expand only the ledge. At zero trap its two added control pairs
        # coincide with the old endpoints, including through every other axis.
        groups = [[i] for i in range(len(glyph.coordinates))]
        for first, last, _ in sites:
            groups[first] = [first] * 3
            groups[last] = [last] * (6 if first == last else 3)
        mapping, starts = [], []
        for group in groups:
            starts.append(len(mapping))
            mapping.extend(group)
        flags = bytearray(glyph.flags[i] for i in mapping)
        indices = []
        for first, last, _ in sites:
            a = starts[first]
            b = a + 3 if first == last else starts[last]
            points = [a, a+1, a+2, b, b+1, b+2]
            for i, flag in zip(points, (1, 0, 0, 0, 0, 1)):
                flags[i] = flag
            indices.append(points)
        flags[0] |= glyph.flags[0] & flagOverlapSimple

        masters = []
        for loc, gs in zip(locations, sets):
            coords = gs[name]._getGlyphInstance().coordinates
            weight = {100: .06, 400: 1., 900: 1.40}[loc['wght']]
            shifts = GlyphCoordinates.zeros(len(mapping))
            for (first, last, depth), points in zip(sites, indices):
                offsets = well(coords, glyph.endPtsOfContours, first, last, depth * weight, loc['ROND'] / 100)
                for i, delta in zip(points, offsets):
                    shifts[i] = delta
            masters.append(shifts)

        variations = font['gvar'].variations[name]
        for variation in variations:
            old = variation.coordinates
            variation.coordinates = [old[i] for i in mapping] + old[-4:]
        glyph.coordinates = GlyphCoordinates(glyph.coordinates[i] for i in mapping)
        glyph.flags = flags
        glyph.endPtsOfContours = [starts[e] + len(groups[e]) - 1 for e in glyph.endPtsOfContours]
        for support, delta in zip(model.supports, model.getDeltas(masters)):
            delta.toInt()
            if any(x or y for x, y in delta):
                variations.append(TupleVariation({**support, 'TRAP': (0, 1, 1)}, list(delta) + [(0, 0)] * 4))
