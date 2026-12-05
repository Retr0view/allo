"""Counter tension at the junctions, terminals and marks of angular drawings."""
from math import hypot

from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from angular_joins import diagonal_joins
from counter_balance import apply_balance_variations
from counters import apply_counter_variations, master_grid
from open_counters import tighten_arc


# These adjacent ends can meet at a physical master or when carving is on.
# Leave that short face intact and shape the other turns in its drawing.
TOUCHING_CORNERS = {
    'circumflexcomb': {12, 17}, 'caroncomb': {17, 22},
    'circumflexhookcomb.cn': {37, 41, 49, 53}, 'ogonekcomb': {22},
    'grave.spacingPart': {34}, 'won': {156, 157},
    'brevetildecomb.cn': {15, 49},
}


def corner_groups(glyph, name=''):
    """Identify a corner once, including all its coincident round-master handles."""
    coords = glyph.coordinates
    first = 0
    corners, arcs, ledges, straights = [], [], [], []
    for last in glyph.endPtsOfContours:
        ring = list(range(first, last + 1))
        first = last + 1
        # TrueType holes wind counterclockwise. An inflection can reverse
        # the local turn of a hole without moving it onto the silhouette.
        hole = sum(coords[i][0] * coords[j][1] - coords[j][0] * coords[i][1]
                   for i, j in zip(ring, ring[1:] + ring[:1])) > 0
        # A corner can straddle the start of the TrueType contour.
        start = next((i for i in range(len(ring)) if coords[ring[i - 1]] != coords[ring[i]]), None)
        if start is None:
            continue
        ring = ring[start:] + ring[:start]
        groups = []
        for i in ring:
            if not groups or coords[i] != coords[groups[-1][0]]:
                groups.append([])
            groups[-1].append(i)
        # Save intermediate nodes on straight caps and limbs. Extending a
        # sharp corner must also carry these otherwise-collinear handles.
        turns = []
        for k, group in enumerate(groups):
            p, q = coords[groups[k - 1][-1]], coords[groups[(k + 1) % len(groups)][0]]
            x, y = coords[group[0]]
            ax, ay, bx, by = x - p[0], y - p[1], q[0] - x, q[1] - y
            if (ax * bx + ay * by) < .996 * hypot(ax, ay) * hypot(bx, by):
                turns.append(k)
        for k, a in enumerate(turns):
            b = turns[(k + 1) % len(turns)]
            middle = groups[a + 1:b] if b > a else groups[a + 1:] + groups[:b]
            if middle:
                straights.append((groups[a][-1], groups[b][0], [i for group in middle for i in group]))
        # The beak of 1, the elbow of 7 and many diagonal joins have a
        # deliberately short flat between two long strokes. Treat the two
        # vertices as a single floor so their lips cannot overrun each other.
        paired = set()
        for k, left in enumerate(groups):
            right = groups[(k + 1) % len(groups)]
            if max(len(left), len(right)) > 2 or not all(glyph.flags[i] & 1 for i in left + right):
                continue
            a, b = left[0], right[-1]
            p, q = groups[k - 1][-1], groups[(k + 2) % len(groups)][0]
            ax, ay = coords[p][0] - coords[a][0], coords[p][1] - coords[a][1]
            bx, by = coords[q][0] - coords[b][0], coords[q][1] - coords[b][1]
            span = hypot(coords[b][0] - coords[a][0], coords[b][1] - coords[a][1])
            reach = min(hypot(ax, ay), hypot(bx, by))
            if span > min(32, .19 * reach) or bx * ay - by * ax < .26 * hypot(ax, ay) * hypot(bx, by):
                continue
            ledges.append((a, b, left[1:] + right[:-1], p, q))
            paired.update((left[0], right[0]))
        for k, group in enumerate(groups):
            if group[0] in paired or group[0] in TOUCHING_CORNERS.get(name, ()):
                continue
            on = [i for i in group if glyph.flags[i] & 1]
            if not on:
                continue
            before, after = groups[k - 1][-1], groups[(k + 1) % len(groups)][0]
            x, y = coords[group[0]]
            ax, ay = coords[before][0] - x, coords[before][1] - y
            bx, by = coords[after][0] - x, coords[after][1] - y
            length = hypot(ax, ay) * hypot(bx, by)
            if not length or (ax * bx + ay * by) / length < -.82:
                continue
            cross = bx * ay - by * ax
            if name in ('afii10021', 'decyrillic') and not hole and cross > 0:
                # The hanging feet frame the enclosed counter of Cyrillic De.
                continue
            if abs(cross) > .05 * length:
                corners.append((group, on[0], on[-1], before, after, hole or cross > 0))

        anchors = [i for i, index in enumerate(ring) if glyph.flags[index] & 1]
        for j, a in enumerate(anchors):
            b = anchors[(j + 1) % len(anchors)]
            between = ring[a + 1:b] if b > a else ring[a + 1:] + ring[:b]
            if not between:
                continue
            p, q = coords[ring[a]], coords[ring[b]]
            u, v = coords[between[0]], coords[between[-1]]
            ux, uy = u[0] - p[0], u[1] - p[1]
            vx, vy = q[0] - v[0], q[1] - v[1]
            turn = ux * vy - uy * vx
            if abs(turn) > .25 * hypot(ux, uy) * hypot(vx, vy):
                arcs.append((ring[a], ring[b], between, hole or (turn > 0 and name not in ('afii10021', 'decyrillic'))))
    return corners, arcs, ledges, straights


def corner_topology(glyph, corners, ledges):
    # A one-point mitre needs handles for a localized change. Co-locating
    # them at the original on-curve node reproduces the original quadratic.
    expand = {a for _, a, b, *_ in corners if a == b}
    expand.update(i for a, b, *_ in ledges for i in (a, b))
    mapping, indices, flags, ends = [], [], bytearray(), []
    for i, flag in enumerate(glyph.flags):
        indices.append(len(mapping))
        if i in expand:
            mapping.extend([i] * 4)
            flags.extend((1, 0, 0, 1))
        else:
            mapping.append(i)
            flags.append(flag)
        if i in glyph.endPtsOfContours:
            ends.append(len(mapping) - 1)
    return mapping, indices, flags, ends


def shape_corner(target, coords, flags, indices, corner, wall, extended, open_join_reach=0):
    group, a, b, before, after, inner = corner
    begin, end = indices[a], indices[b] + (3 if a == b else 0)
    ring = [indices[i] for i in group]
    if a == b:
        insert_at = ring.index(begin) + 1
        ring[insert_at:insert_at] = range(begin + 1, end + 1)
    p, q = coords[begin], coords[end]
    x, y = coords[indices[before]]
    u, v = coords[indices[after]]
    ax, ay = x - p[0], y - p[1]
    bx, by = u - q[0], v - q[1]
    al, bl = hypot(ax, ay), hypot(bx, by)
    # A rounded corner may meet another quadrant at the same extremum
    # (dot, light stroke). Its own handles supply both tangent directions.
    if hypot(q[0] - p[0], q[1] - p[1]) > 2:
        handles = ring[ring.index(begin) + 1:ring.index(end)]
        if handles and not any(flags[i] & 1 for i in handles):
            gain, reach = (.55, .40) if open_join_reach else (.30, .22)
            tighten_arc(target, coords, flags, begin, end, gain, wall * reach,
                        handles, True, True)
        return
    if min(al, bl) < 5 or (bx * ay - by * ax) * (1 if inner else -1) <= 0:
        return
    ax, ay, bx, by = ax / al, ay / al, bx / bl, by / bl
    sx, sy = ax + bx, ay + by
    den = max(.001, hypot(sx, sy))
    sx, sy = sx / den, sy / den
    if not inner:
        # Keep a flat end flat. The sharp corner extends outward in the
        # same direction a rounded quadrant gains ink as its sides tighten.
        amount = min(.085 * wall, .18 * min(al, bl))
        move = round(-sx * amount), round(-sy * amount)
        for i in ring:
            target[i] = move
        extended.update(ring)
        return
    # A sharp white join gets a little more room at its apex. The lips stay
    # on the old limbs while the two handles form a blunt floor.
    acute = max(0., ax * bx + ay * by)
    reach = .23 + .13 * acute
    if open_join_reach:
        # A long straight operator draws its character from the crossing.
        # Let the white corners reach into it while leaving the flat arms level.
        length = min(.30 * wall, open_join_reach * min(al, bl))
    else:
        length = min(wall * (.075 + .11 * acute), reach * min(al, bl))
    left, right = ring.index(begin), ring.index(end)
    for j, i in enumerate(ring):
        t = max(0., min(1., (j - left) / max(1, right - left)))
        if t == 0:
            dx, dy = ax * length, ay * length
        elif t == 1:
            dx, dy = bx * length, by * length
        else:
            tangent = (1 - t) * ax + t * bx, (1 - t) * ay + t * by
            dx = length * (.30 * tangent[0] - .46 * sx)
            dy = length * (.30 * tangent[1] - .46 * sy)
            if acute:
                # At the narrow ends of A and M give the floor a
                # little transverse width, independent of notch depth.
                lateral = (1 - 2 * t) * acute * .52 * length
                nx, ny = sy, -sx
                if (ax - bx) * nx + (ay - by) * ny < 0:
                    nx, ny = -nx, -ny
                dx += lateral * nx
                dy += lateral * ny
        target[i] = round(dx), round(dy)


def shape_ledge(target, coords, indices, ledge, wall):
    left, right, middle, before, after = ledge
    a, b, p, q = (indices[j] for j in (left, right, before, after))
    ax, ay = coords[p][0] - coords[a][0], coords[p][1] - coords[a][1]
    bx, by = coords[q][0] - coords[b][0], coords[q][1] - coords[b][1]
    al, bl = hypot(ax, ay), hypot(bx, by)
    if min(al, bl) < 1:
        return
    ax, ay, bx, by = ax / al, ay / al, bx / bl, by / bl
    sx, sy = ax + bx, ay + by
    den = hypot(sx, sy)
    if den < .1 or bx * ay - by * ax < .1:
        return
    sx, sy = sx / den, sy / den
    reach = min(.16 * wall, .20 * min(al, bl))
    # The little table between the strokes stays flat. Extend it across
    # the bisector while its two short quadratic lips meet the old limbs.
    nx, ny = sy, -sx
    if (ax - bx) * nx + (ay - by) * ny < 0:
        nx, ny = -nx, -ny
    for anchor, tx, ty, sign, weights in ((a, ax, ay, 1, (0, .35, 1, 1)),
                                         (b, bx, by, -1, (1, 1, .35, 0))):
        for j, t in enumerate(weights):
            dx = (1 - t) * tx + t * (.44 * sign * nx - .33 * sx)
            dy = (1 - t) * ty + t * (.44 * sign * ny - .33 * sy)
            target[anchor + j] = round(reach * dx), round(reach * dy)
    for j, i in enumerate(middle, 1):
        t = j / (len(middle) + 1)
        target[indices[i]] = tuple(round((1 - t) * u + t * v)
                                     for u, v in zip(target[a + 3], target[b]))


def extend_straights(target, coords, indices, straights, extended):
    for a, b, middle in straights:
        i, j = indices[a], indices[b]
        if i not in extended and j not in extended:
            continue
        x, y = coords[i]
        dx, dy = coords[j][0] - x, coords[j][1] - y
        length = hypot(dx, dy)
        if length < 2:
            continue
        nodes = [indices[k] for k in middle]
        if any(abs((coords[k][0] - x) * dy - (coords[k][1] - y) * dx) > length for k in nodes):
            continue
        for k in nodes:
            t = ((coords[k][0] - x) * dx + (coords[k][1] - y) * dy) / length**2
            t = min(1., max(0., t))
            target[k] = tuple(round((1 - t) * u + t * v) for u, v in zip(target[i], target[j]))


# Tip and fork corners in the sharp source, in contour order. Case forms
# reference these drawings. Double shafts have a third pocket between the bars.
ARROW_HEADS = {
    'rightArrow': ((51, (15, 33), 1, 0),),
    'leftArrow': ((6, (27, 45), -1, 0),),
    'upArrow': ((6, (27, 45), 0, 1),),
    'downArrow': ((6, (27, 45), 0, -1),),
    'northEastArrow': ((51, (15, 33), 1, 1),),
    'northWestArrow': ((6, (27, 45), -1, 1),),
    'southWestArrow': ((51, (15, 33), -1, -1),),
    'southEastArrow': ((6, (27, 45), 1, -1),),
    'leftRightArrow': ((6, (27, 68), -1, 0), (46, (28, 67), 1, 0)),
    'upDownArrow': ((34, (16, 55), 0, 1), (74, (15, 56), 0, -1)),
    'leftDoubleArrow': ((6, (27, 45, 46, 47, 65), -1, 0),),
    'rightDoubleArrow': ((71, (15, 33, 34, 35, 53), 1, 0),),
    'leftRightDoubleArrow': ((34, (16, 55, 80, 81, 85), -1, 0),
                             (74, (15, 56, 82, 83, 84), 1, 0)),
    'arrowtabright': ((33, (15, 54), 1, 0),),
    'carriagereturn': ((0, (21, 44), -1, 0),),
}


def arrow_shifts(name, glyph, corners, straights, layout, wall):
    mapping, indices, _, _ = layout
    coords = GlyphCoordinates(glyph.coordinates[i] for i in mapping)
    inner, outer = (GlyphCoordinates.zeros(len(coords)) for _ in range(2))
    by_start = {group[0]: group for group, *_ in corners}
    moved_inner, moved_outer = set(), set()
    for tip, forks, x, y in ARROW_HEADS[name]:
        length = hypot(x, y)
        dx, dy = x / length, y / length
        # Push the white pockets into the head along the shaft. Pull back
        # the outside tip along that same line. Both wings retain their
        # symmetry and the shaft, tail, tab and double-bar gap stay level.
        for nodes, target, moved, reach in ((forks, inner, moved_inner, .22),
                                            ((tip,), outer, moved_outer, -.24)):
            shift = round(reach * wall * dx), round(reach * wall * dy)
            for node in nodes:
                for i in by_start[node]:
                    first = indices[i]
                    stop = indices[i + 1] if i + 1 < len(indices) else len(mapping)
                    for j in range(first, stop):
                        target[j] = shift
                        moved.add(j)
    extend_straights(inner, coords, indices, straights, moved_inner)
    extend_straights(outer, coords, indices, straights, moved_outer)
    return inner, outer


def ballot_terminals(target, coords, indices, wall):
    # The ballot X can carry a deep oblique chisel. Extend both corners of
    # each whole cut face together, along the arm, so the cut cannot fold.
    left, bottom, right, top = coords.calcBounds()
    cx, cy = (left + right) / 2, (bottom + top) / 2
    for start, end in ((0, 12), (18, 30), (36, 48), (54, 66)):
        a, b = indices[start], indices[end]
        x = (coords[a][0] + coords[b][0]) / 2 - cx
        y = (coords[a][1] + coords[b][1]) / 2 - cy
        gain = .055 * wall / max(1, hypot(x, y))
        shift = round(gain * x), round(gain * y)
        for i in range(a, b + 1):
            target[i] = shift


def construction_shifts(name, glyph, corners, arcs, ledges, straights, layout, wall):
    if name in ARROW_HEADS:
        return arrow_shifts(name, glyph, corners, straights, layout, wall)
    mapping, indices, flags, _ = layout
    coords = GlyphCoordinates(glyph.coordinates[i] for i in mapping)
    sides = [GlyphCoordinates.zeros(len(coords)) for _ in range(2)]
    for a, b, handles, inner in arcs:
        # Keep cardinal extremes in place on dot, ring, hook and wave forms.
        tighten_arc(sides[inner], coords, flags, indices[a], indices[b],
                    .26 if inner else .21, .22 * wall,
                    [indices[i] for i in handles], True, True)
    extended = set()
    join_reach = {'plus': .38, 'multiply': .38, 'plusminus': .38, 'logicalnot': .38,
                  'notequal': .20}.get(name, 0)  # Neighboring joins share the slash of ≠.
    for corner in corners:
        if name == 'dngb_ballotx' and not corner[-1]:
            continue
        shape_corner(sides[corner[-1]], coords, flags, indices, corner, wall, extended, join_reach)
    extend_straights(sides[0], coords, indices, straights, extended)
    if name == 'dngb_ballotx':
        ballot_terminals(sides[0], coords, indices, wall)
    for ledge in ledges:
        shape_ledge(sides[1], coords, indices, ledge, wall)
    if name == 'numbersign':
        # The four interior corners define one slanted window. Give that
        # window a little more room across both dimensions; preserve the
        # direction of its sides as the corner relief grows.
        start = layout[3][0] + 1
        left, bottom, right, top = GlyphCoordinates(coords[start:]).calcBounds()
        if right > left and top > bottom:
            for i in range(start, len(coords)):
                x, y = coords[i]
                dx, dy = sides[1][i]
                sides[1][i] = (dx + round(.105 * wall * (2*x-left-right) / (right-left)),
                               dy + round(.105 * wall * (2*y-bottom-top) / (top-bottom)))
        # On the exterior the four projecting arms lengthen together.
        # Taper their movement from the join to the cut face.
        for begin, end, side in ((26, 42, -1), (45, 61, -1), (100, 116, 1), (119, 135, 1)):
            a, b = indices[begin], indices[end]
            xs = [coords[i][0] * side for i in range(a, b + 1)]
            left = min(xs)
            projection = max(1, max(xs) - left)
            for i, x in enumerate(xs, a):
                along = (x - left) / projection
                dx, dy = sides[0][i]
                sides[0][i] = dx + round(.23 * wall * along * side), dy
    diagonal_joins(name, coords, sides, corners, ledges, layout, wall)
    return sides[1], sides[0]


def tune_construction_counters(font):
    shaped = set()
    model, sets = master_grid(font, ('opsz', 'wght', 'ROND'), ((9, 14, 32), (100, 400, 900), (0, 25, 50, 100)))
    sharp = font.getGlyphSet(location=dict(opsz=14, wght=400, ROND=0, CNTR=0))
    walls = []
    for gs in sets:
        cap = gs['O']._getGlyphInstance()
        split = cap.endPtsOfContours[0] + 1
        walls.append(max(y for _, y in cap.coordinates[:split]) -
                     max(y for _, y in cap.coordinates[split:]))
    for name in font.getGlyphOrder():
        glyph = font['glyf'][name]
        variations = font['gvar'].variations.get(name, [])
        if glyph.numberOfContours < 1 or name == '.notdef' or any('CNTR' in v.axes for v in variations):
            continue
        corners, arcs, ledges, straights = corner_groups(sharp[name]._getGlyphInstance(), name)
        layout = corner_topology(glyph, corners, ledges)
        inner, outer = [], []
        for gs, wall in zip(sets, walls):
            inside, outside = construction_shifts(name, gs[name]._getGlyphInstance(), corners, arcs, ledges, straights, layout, wall)
            inner.append(inside)
            outer.append(outside)
        has_inner, has_outer = [any(x or y for master in side for x, y in master) for side in (inner, outer)]
        if not (has_inner or has_outer):
            continue
        # A simple dot or bar only has one outline. Its treatment keeps the
        # same strength throughout the balance range.
        if not has_inner:
            inner = outer
        mapping, _, flags, ends = layout
        if len(mapping) != len(glyph.coordinates):
            original, _ = font['glyf']._getCoordinatesAndControls(name, font['hmtx'].metrics)
            for var in variations:
                var.calcInferredDeltas(original, glyph.endPtsOfContours)
                var.roundDeltas()
                var.coordinates = [var.coordinates[i] for i in mapping] + var.coordinates[-4:]
            glyph.coordinates = GlyphCoordinates(glyph.coordinates[i] for i in mapping)
            glyph.flags, glyph.endPtsOfContours = flags, ends
        start = len(variations)
        apply_counter_variations(font, name, model, inner, 0, len(mapping))
        if has_inner and has_outer:
            apply_balance_variations(variations, variations[start:], model, outer)
        shaped.add(name)
    return shaped
