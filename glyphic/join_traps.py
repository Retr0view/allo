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
    'g': ((30, 31, 34), (48, 49, 26)),
    'ae': ((42, 43, 30), (85, 85, 32)),
    'germandbls': ((17, 18, 29),), 'Germandbls': ((21, 21, 24),),
    'iacyrillic': ((30, 30, 27),), 'afii10049': ((30, 30, 31),),
    'Q': ((52, 53, 22),),
    'dollar': ((105, 97, 13), (106, 107, 13)),
    'bitcoin': ((58, 59, 26),), 'euro': ((35, 35, 12), (128, 128, 12)),
    'uni20B9': ((18, 19, 29),),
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


# Terminals on long straight limbs open along the stroke tangent.
FIGURE_SITES = {
    'one': ((24, 31, 26),),
    'one.foot': ((19, 26, 26),),
    'one.sups': ((22, 30, 14),),
    'two': ((57, 58, 28),),
    'two.sups': ((46, 48, 15),),
    'three': ((90, 91, 32),),
    'three.sups': ((76, 77, 18),),
    'four': ((86, 93, 24),),
    'four.tf': ((86, 93, 24),),
    'four.ss01': ((32, 40, 25),),
    'four.sups': ((81, 88, 14),),
    'five': ((78, 79, 33),),
    'five.sups': ((68, 69, 18),),
    'seven': ((7, 14, 26),),
    'seven.tf': ((7, 14, 26),),
    'seven.sups': ((6, 13, 14),),
}
SITES.update(FIGURE_SITES)


STEM_RETURNS = {('g', 48), ('q', 32), ('a.1', 12)}


def well(coords, ends, first, last, depth, roundness, *, stem_return=False, short_handle=False):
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
    if stem_return:
        # The upper return in g, q and single-storey a can turn past the
        # stem as it rounds. Ease out its well before the lips trade sides.
        depth *= min(1., max(0., (ay * bx - ax * by - .12) / .30))
    available = min(al, bl)
    reach = min(depth, max(.90 * available, .55 * depth if short_handle else 0))
    # A shorter well collapses when its handles are rounded to font units.
    if reach < 4:
        return [(0, 0)] * 6
    mouth = min(reach * (.30 + .18 * roundness), .5 * available)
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
            # Two rounded corners on an angular shelf already supply the lips and floor.
            if last - first >= 7:
                continue
            groups[first] = [first] * 3
            groups[last] = [last] * (6 if first == last else 3)
        mapping, starts = [], []
        for group in groups:
            starts.append(len(mapping))
            mapping.extend(group)
        flags = bytearray(glyph.flags[i] for i in mapping)
        indices = []
        for first, last, _ in sites:
            if last - first >= 7:
                indices.append(list(range(starts[first], starts[last] + 1)))
                continue
            a = starts[first]
            b = a + 3 if first == last else starts[last]
            points = [a, a+1, a+2, b, b+1, b+2]
            for i, flag in zip(points, (1, 0, 0, 0, 0, 1)):
                flags[i] = flag
            # Small 2 has a third, on-curve point in its ledge.
            if last == first + 2:
                points.insert(3, starts[first+1])
            indices.append(points)
        flags[0] |= glyph.flags[0] & flagOverlapSimple

        masters = []
        chisel_corrections = []
        upper = [i for (first, _, _), points in zip(sites, indices)
                 if (name, first) in STEM_RETURNS for i in points]
        for loc, gs in zip(locations, sets):
            coords = gs[name]._getGlyphInstance().coordinates
            w = gs.location.get('wght', 0)
            weight = 1 + w * (.94 if w < 0 else .40)
            shifts = GlyphCoordinates.zeros(len(mapping))
            for (first, last, depth), points in zip(sites, indices):
                offsets = well(coords, glyph.endPtsOfContours, first, last, depth * weight, loc['ROND'] / 100,
                               stem_return=(name, first) in STEM_RETURNS,
                               short_handle=name in {'Q', 'a.sups', 'u.sups'})
                # Preserve the line from a distant straight limb to its lip.
                # Lift the mouth along its tangent; relief occurs within the well.
                if name in FIGURE_SITES:
                    for side, vertex, neighbor in ((0, first, first - 1), (-1, last, last + 1)):
                        if not glyph.flags[neighbor] & 1:
                            continue
                        x, y = coords[vertex]
                        nx, ny = coords[neighbor]
                        dx, dy = nx - x, ny - y
                        length = hypot(dx, dy)
                        if length < 1:
                            continue
                        dx, dy = dx / length, dy / length
                        movement = offsets[side][0]*dx + offsets[side][1]*dy
                        offsets[side] = (otRound(movement * dx), otRound(movement * dy))
                if len(points) > 6:
                    left, right = offsets[2:4]
                    count = len(points) - 6
                    fractions = (i / (count + 1) for i in range(1, count + 1))
                    middle = [tuple(otRound(a + (b - a) * t) for a, b in zip(left, right))
                              for t in fractions]
                    offsets[3:3] = middle
                for i, delta in zip(points, offsets):
                    shifts[i] = delta
            masters.append(shifts)
            if upper:
                # The chiseled, rounded upper return curls back under the
                # stem. Withdraw just this well and keep the lower one live.
                correction = GlyphCoordinates.zeros(len(mapping))
                if loc['ROND'] >= 50:
                    for i in upper:
                        x, y = shifts[i]
                        correction[i] = -x, -y
                chisel_corrections.append(correction)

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
        if upper:
            for support, delta in zip(model.supports, model.getDeltas(chisel_corrections)):
                delta.toInt()
                if any(x or y for x, y in delta):
                    for chisel in ((0, .5, 1), (.5, 1, 1)):
                        variations.append(TupleVariation({**support, 'CHSL': chisel, 'TRAP': (0, 1, 1)},
                                                         list(delta) + [(0, 0)] * 4))
