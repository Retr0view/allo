"""Build the carved-terminal study from Allo's released variable TTF."""
from copy import deepcopy
from math import exp, hypot
from unicodedata import category
from pathlib import Path
from tempfile import TemporaryDirectory

from counters import tune_counters
from counter_balance import add_counter_balance
from family_counters import tune_family_counters
from construction_counters import tune_construction_counters
from balance_strength import calibrate_balance
from join_traps import add_join_traps
from spacing import tune_spacing
from liquid_joins import add_liquid_joins
from roman_endpoint import add_roman_endpoint
from editorial_contrast import add_editorial_contrast, pack_balance_knots
from exposure_components import add_component_clearance
from profile_axes import add_profile_outlines, compact_large_glyphs, finish_exposure_mapping

from fontTools.misc.fixedTools import otRound
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.varLib.models import VariationModel

HERE = Path(__file__).resolve().parent
AXES = [("FLAR", 0, 0, 100, "Terminal flare"), ("CHSL", 0, 0, 100, "Chisel cut")]


def terminals(points, flags, name, reach):
    """Locate horizontal caps between two long straight sides of a stem."""
    n = len(points)
    shoulders = {}
    moves = {}
    for start, (x, y) in enumerate(points):
        before = (start - 1) % n
        if points[before][1] == y:
            continue
        end = start
        while points[(end + 1) % n][1] == y:
            end = (end + 1) % n
        after = (end + 1) % n
        width = abs(points[end][0] - x)
        if not 100 <= width <= 245:
            continue
        sides = [(before, start), (after, end)]
        depths = [points[i][1] - y for i, _ in sides]
        entry = y == 1118 and depths[0] < 0 and min(map(abs, depths)) >= 150
        if depths[0] * depths[1] <= 0 or (not entry and min(map(abs, depths)) < 360):
            continue
        if any(abs(points[i][0] - points[j][0]) > (1 if entry else 0) or not (flags[i] & flags[j] & 1)
               for i, j in sides):
            continue
        mid = (x + points[end][0]) / 2
        for neighbor, corner in sides:
            cx, cy = points[corner]
            if entry and cx > mid:
                continue
            edge = neighbor if corner == start else corner
            length = min(reach, abs(points[neighbor][1] - cy) // 2)
            direction = 1 if points[neighbor][1] > cy else -1
            for distance, on_curve in [(length, 1), (length // 3, 0)]:
                shoulders.setdefault(edge, []).append(((cx, cy + direction * distance), on_curve))
        i = start
        while True:
            fraction = (points[i][0] - mid) / (width / 2)
            left_share = (1 - fraction) / 2
            if entry:
                moves[i] = ((0, 0), (-round(65 * left_share), -round(52 * left_share)))
            else:
                slope = round(24 * fraction) if depths[0] < 0 else 0
                moves[i] = ((round(32 * fraction), 0), (0, slope))
            if i == end:
                break
            i = (i + 1) % n
    if name == "E":
        # The sharp master has coincident corner points. Give each copy the
        # same displacement so the original rounded corners can open up.
        for i, (x, y) in enumerate(points):
            if x == 170:
                moves[i] = ((-32, 0), (0, 0))
            for tip, high, low, lift, drop, skew in [
                (1123, 1490, 1322, 0, -70, 38),
                (1075, 836, 668, 30, -30, 0),
                (1132, 168, 0, 70, 0, -38),
            ]:
                if x == tip and low <= y <= high:
                    t = (high - y) / (high - low)
                    moves[i] = ((0, round(lift + (drop - lift) * t)),
                                (round(max(-skew, 0) * (1 - t) + max(skew, 0) * t), 0))
            j = (i + 1) % n
            xx, yy = points[j]
            if x == xx == 170 and abs(y - yy) > 2 * reach:
                shoulders[i] = [((x, d), flag) for d, flag in
                                [(reach // 3, 0), (reach, 1), (1490 - reach, 1), (1490 - reach // 3, 0)]]
            if y == yy and abs(x - xx) > reach and max(x, xx) > 1000:
                tip = max(x, xx)
                shoulders[i] = [((tip - reach, y), 1), ((tip - reach // 3, y), 0)]
    result = []
    for i, point in enumerate(points):
        flare, cut = moves.get(i, ((0, 0), (0, 0)))
        x, y = point
        if name == "r" and 25 <= i <= 38:
            t = (1123 - y) / 174
            cut = (round(13*t), round(-50*t))
        elif name == "r" and i in (39, 40):
            cut = ((10, -38) if i == 39 else (3, -6))
        result.append(((i, i, 0), flags[i], flare, cut))
        for shoulder, flag in sorted(shoulders.get(i, []), key=lambda item: abs(item[0][1] - y) + abs(item[0][0] - x)):
            j = (i + 1) % n
            axis = 0 if points[j][1] == y else 1
            t = (shoulder[axis] - point[axis]) / (points[j][axis] - point[axis])
            result.append(((i, j, t), flag, (0, 0), (0, 0)))
    return result


def separate_spacing_accents(font):
    # These standalone symbols use the same zero-width drawings as letter
    # accents. Give their components independent variation data.
    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    variations = font["gvar"].variations
    advances = font["HVAR"].table.AdvWidthMap.mapping
    order = list(font.getGlyphOrder())
    for name in ("grave", "dieresis", "macron", "acute", "cedilla"):
        component, = glyf[name].components
        source = component.glyphName
        target = name + ".spacingPart"
        glyf[target] = deepcopy(glyf[source])
        metrics[target] = metrics[source]
        variations[target] = deepcopy(variations[source])
        advances[target] = advances[source]
        component.glyphName = target
        order.append(target)
    font.setGlyphOrder(order)


def operator_finish(base, height, nx, ny, width, fraction, spread, bevel):
    """Keep mathematical bars straight, with matching cuts across either face."""
    if base in {"plus", "minus", "equal", "divide", "multiply", "plusminus", "notequal"}:
        edge = min(fraction, 1 - fraction)
        bevel = min(20, .10 * width) * max(0, 1 - edge / .24)
        spread /= 3
    return spread, bevel


def graphic_glyphs(font):
    # Stylistic, tabular and fraction variants share their encoded base name.
    bases = {name.split(".")[0] for code, name in font.getBestCmap().items()
             if category(chr(code))[0] in "NPS"}
    return {name for name in font.getGlyphOrder()
            if name.split(".")[0] in bases or name == "_zero_percent"}


def currency_finish(base, height, nx, ny, width, fraction, spread, bevel):
    """Keep the repeated strokes subordinate to each sign's main terminal."""
    if base not in {"dollar", "euro", "sterling", "yen"}:
        return spread, bevel

    if base == "dollar":
        if abs(ny) > .95 and (height < .15 or height > .85):
            return spread * .25, fraction * width * .09
        return 0, 0

    # Identical clips at the two corners keep a bar's face centered. Use
    # the face normal as well as height to separate €'s bowl from its bars.
    edge = min(fraction, 1 - fraction)
    clip = min(12, width * .06) * max(0, 1 - edge / .24)
    if .20 < height < .80 and abs(nx) > .90:
        return spread * .25, clip
    if base == "yen":
        return spread * (.45 if height > .85 else .2), clip
    if base == "sterling" and height < .25:
        return spread * .35, clip
    return spread * .55, bevel * .8


def chisel_depth(base, height, normal_x, normal_y, width, fraction):
    """Choose the cut from the cap's role and position in the glyph."""
    if base in {"one", "four", "seven"} and height < .05 and normal_y > .9:
        # Keep the bearing surface flat and clip its outside (right) corner.
        return min(28, .14 * width) * max(0, 1 - fraction / .28)

    depth = fraction * min(65, width * .30)
    if base == "three" and .4 < height < .6 and abs(normal_x) > .9:
        return depth / 2
    return depth


def graphic_terminals(points, flags, reach, base, bottom, top):
    """Find a flat cap between converging stroke sides in any orientation."""
    count = len(points)
    shifts = [((0, 0), (0, 0))] * count
    inserts = {}
    # Rounded-master corners collapse to repeated coordinates in the sharp
    # master. Keep their source indices so the other masters stay compatible.
    groups = []
    for i, point in enumerate(points):
        if not groups or point != points[groups[-1][0]]:
            groups.append([])
        groups[-1].append(i)
    if len(groups) > 1 and points[groups[0][0]] == points[groups[-1][0]]:
        groups[0] = groups.pop() + groups[0]
    corners = [k for k, group in enumerate(groups) if any(flags[i] & 1 for i in group)]
    for k, start in enumerate(corners):
        end = corners[(k + 1) % len(corners)]
        # A true cap has two redrawn corners and a nearly straight face.
        if start == end or min(len(groups[start]), len(groups[end])) < 2:
            continue
        x, y = points[groups[start][0]]
        xx, yy = points[groups[end][0]]
        width = hypot(xx - x, yy - y)
        if not 30 <= width <= 285:
            continue
        ux, uy = (xx - x) / width, (yy - y) / width
        nx, ny = uy, -ux  # inward normal on a clockwise outer contour
        face = [groups[i % len(groups)] for i in
                range(start, start + (end - start) % len(groups) + 1)]
        if any(abs((points[g[0]][0] - x) * nx + (points[g[0]][1] - y) * ny) > 1.6 for g in face):
            continue
        sides = [(groups[start][0], groups[(start - 1) % len(groups)][-1]),
                 (groups[end][-1], groups[(end + 1) % len(groups)][0])]
        directions = []
        for tip, side in sides:
            dx, dy = points[side][0] - points[tip][0], points[side][1] - points[tip][1]
            length = hypot(dx, dy)
            directions.append((dx / length, dy / length, length))
        if any(dx * nx + dy * ny < .56 for dx, dy, _ in directions):
            continue
        if sum(directions[0][i] * directions[1][i] for i in (0, 1)) < .55:
            continue
        if max((px - x) * nx + (py - y) * ny for px, py in points) < 1.65 * width:
            continue
        height = ((y + yy) / 2 - bottom) / max(1, top - bottom)
        for group in face:
            px, py = points[group[0]]
            fraction = ((px - x) * ux + (py - y) * uy) / width
            spread = (2 * fraction - 1) * min(38, width * .19)
            bevel = chisel_depth(base, height, nx, ny, width, fraction)
            for finish in (operator_finish, currency_finish, paired_finish):
                spread, bevel = finish(base, height, nx, ny, width, fraction, spread, bevel)
            for i in group:
                shifts[i] = ((round(spread * ux), round(spread * uy)),
                             (round(bevel * nx), round(bevel * ny)))
        # On long straight sides, anchor the flare locally. A quadratic
        # control between the cap and shoulder gives a tangent into the stem.
        for (tip, side), (_, _, length) in zip(sides, directions):
            if flags[tip] & flags[side] & 1 and length > .6 * width:
                edge = tip if (tip + 1) % count == side else side
                depth = min(reach, 1.5 * width, length * .44) / length
                for t, flag in [(depth / 3, 0), (depth, 1)]:
                    inserts.setdefault(edge, []).append((t if edge == tip else 1 - t, flag))
    rows = []
    for i, (flare, cut) in enumerate(shifts):
        rows.append(((i, i, 0), flags[i], flare, cut))
        for t, flag in sorted(inserts.get(i, [])):
            rows.append(((i, (i + 1) % count, t), flag, (0, 0), (0, 0)))
    return rows


def project(coords, mapping):
    """Split the same straight segments in the base outline and every master."""
    return [coords[i] if i == j else tuple(otRound(a + (b - a) * t)
            for a, b in zip(coords[i], coords[j])) for i, j, t in mapping]


def paired_finish(base, height, nx, ny, width, fraction, spread, bevel):
    """Mirror terminal cuts across paired symbols' axes of reflection."""
    if base in {"leftArrow", "rightArrow", "upArrow", "downArrow"}:
        # Only the tail has an axial normal. Keep both diagonal head caps intact.
        if max(abs(nx), abs(ny)) < .99:
            return 0, 0
        # Cut the lower corner on horizontal arrows and the left on verticals.
        corner = fraction if nx < -.99 or ny > .99 else 1 - fraction
        return spread / 5, min(18, .10 * width) * corner

    if base in {"parenleft", "parenright", "bracketleft", "bracketright",
                "braceleft", "braceright"}:
        if .4 < height < .6:
            # The central face of a brace stays square about its waist.
            return 0, 0
        # Keep the outer corner and pare the corner facing the enclosed text.
        corner = fraction if (nx < 0) == (height > .5) else 1 - fraction
        return spread, min(30, .18 * width) * corner
    return spread, bevel


def extend_axes(font, axes):
    for tag, low, default, high, label in axes:
        axis = Axis()
        axis.axisTag = tag
        axis.minValue, axis.defaultValue, axis.maxValue = low, default, high
        axis.axisNameID = font["name"].addName(label)
        font["fvar"].axes.append(axis)
        for instance in font["fvar"].instances:
            instance.coordinates[tag] = default
        font["avar"].segments[tag] = {-1: -1, 0: 0, 1: 1}
        stat = font["STAT"].table
        record = otTables.AxisRecord()
        record.AxisTag, record.AxisNameID = tag, axis.axisNameID
        record.AxisOrdering = stat.DesignAxisCount
        stat.DesignAxisRecord.Axis.append(record)
        stat.DesignAxisCount += 1
    # Positions, advances and kerning are independent of the added outline axes.
    for table in ("GDEF", "HVAR", "MVAR"):
        store = font[table].table.VarStore
        if store:
            regions = store.VarRegionList
            for region in regions.Region:
                for _ in axes:
                    neutral = otTables.VarRegionAxis()
                    neutral.StartCoord = neutral.PeakCoord = neutral.EndCoord = 0
                    region.VarRegionAxis.append(neutral)
            regions.RegionAxisCount += len(axes)


def rounded_deltas(coords, ends, deltas, radius):
    """Spread each displacement along the rounded contour's control polygon.

    Round caps can collapse several original points to one location. Sampling
    by arc length gives those points the same motion and keeps the tip joined.
    """
    result = []
    start = 0
    for end in ends:
        contour = coords[start:end + 1]
        shifts = deltas[start:end + 1]
        start = end + 1
        if not any(x or y for x, y in shifts):
            result.extend(shifts)
            continue
        lengths = [hypot(x - u, y - v) for (x, y), (u, v) in
                   zip(contour, contour[1:] + contour[:1])]
        perimeter = sum(lengths)
        sites = []
        distance = 0
        for i, length in enumerate(lengths):
            sites.append((distance, (lengths[i - 1] + length) / 2))
            distance += length
        for at, _ in sites:
            total = dx = dy = 0
            for (position, span), (x, y) in zip(sites, shifts):
                gap = abs(position - at)
                gap = min(gap, perimeter - gap)
                if gap < 4 * radius:
                    weight = span * exp(-0.5 * (gap / radius) ** 2)
                    total += weight
                    dx += weight * x
                    dy += weight * y
            result.append((round(dx / total), round(dy / total)) if total else (0, 0))
    return result


def add_ink_traps(font):
    """Open tapered wells with rounded bottoms at acute inside joins."""
    candidates = set("AKMNRVWXYkmnrvwxy")
    location = dict(opsz=14, wght=400, ROND=0, FLAR=0, CHSL=0)
    reference = font.getGlyphSet(location=location)
    for name in font.getGlyphOrder():
        glyph = font["glyf"][name]
        if name.split(".")[0] not in candidates or glyph.numberOfContours <= 0:
            continue
        coords = reference[name]._getGlyphInstance().coordinates
        indices, flags, ends = [], bytearray(), []
        relief_levels = (0, 50, 100) if name in {"n", "m", "r"} else (50,)
        profiles = {(level, relief): [] for level in (0, 50, 100) for relief in relief_levels}
        start = 0
        for end in glyph.endPtsOfContours:
            for i in range(start, end + 1):
                indices.append(i)
                flags.append(glyph.flags[i])
                for deltas in profiles.values():
                    deltas.append((0, 0))
                if not glyph.flags[i] & 1:
                    continue
                x, y = coords[i]
                previous = coords[i - 1 if i > start else end]
                following = coords[i + 1 if i < end else start]
                ax, ay = previous[0] - x, previous[1] - y
                bx, by = following[0] - x, following[1] - y
                a, b = hypot(ax, ay), hypot(bx, by)
                if (name == "r" and 0 < -ax < 22 and ay == 0 and by > 0
                        and i > start and glyph.flags[i - 1] & 1):
                    # The shoulder already has a short horizontal ledge.
                    # Extend its stem-side tangent into a shallow rounded well.
                    indices[-1:] = [i - 1, i, i]
                    flags[-1:] = bytes((0, 0, 1))
                    for level, relief in profiles:
                        profile = {0: (45, 12), 50: (40, 17), 100: (31, 23)}
                        wide = {0: (50, 24), 50: (45, 30), 100: (37, 40)}
                        depth, opening = (wide if relief == 100 else profile)[level]
                        profiles[level, relief][-1:] = ([(0, -depth), (opening, -depth), (opening, 4)]
                                                        if relief else [(0, 0)] * 3)
                    continue
                if min(a, b) < 22 or ax * by - ay * bx >= 0:
                    continue
                ax, ay, bx, by = ax / a, ay / a, bx / b, by / b
                if ax * bx + ay * by < -.12:
                    continue
                # The bisector points out into the white space. Extend the tip
                # in the opposite direction and open the two lips across it.
                length = hypot(ax + bx, ay + by)
                ux, uy = (ax + bx) / length, (ay + by) / length
                depth = min(72, 1.18 * min(a, b))
                lip = depth * .23
                # Meet each adjacent segment along its own tangent. The two
                # central off-curve points share an implied, rounded bottom.
                def shoulder(tx, ty, side, distance):
                    px = tx * depth * .30 - side * uy * lip
                    py = ty * depth * .30 + side * ux * lip
                    scale = min(.38 * depth / distance, .55)
                    return (px, py), (px + scale * (px - tx * distance),
                                      py + scale * (py - ty * distance))

                left, left_handle = shoulder(ax, ay, 1, a)
                right, right_handle = shoulder(bx, by, -1, b)
                radius = .72 * lip
                curve = [left, left_handle,
                         (-ux * depth - uy * radius, -uy * depth + ux * radius),
                         (-ux * depth + uy * radius, -uy * depth - ux * radius),
                         right_handle, right]
                indices.extend([i] * 5)
                flags.extend((0, 0, 0, 0, 1))
                # Work in the join’s own coordinate system: a round well
                # gains width across the stroke and loses depth into it.
                for level, relief in profiles:
                    across, along = {0: (.80, 1.04), 50: (1, 1), 100: (1.55, .78)}[level]
                    if name == "k" and uy < 0:
                        # The lower diagonal return runs out of straight stem
                        # at maximum roundness. Keep its lip on the limb.
                        clearance = {0: 1., 50: .40, 100: 0.}[level]
                        across *= clearance
                        along *= clearance
                    shaped = []
                    for dx, dy in curve:
                        axial = dx * ux + dy * uy
                        lateral = -dx * uy + dy * ux
                        if name in {"n", "m"} and relief:
                            # Open the shoulder side of the join, preserving
                            # the stem-side lip and the letter's exterior.
                            lateral *= (1.50 if relief == 50 else 2.10) if lateral < 0 else .90
                            axial *= .83
                        shaped.append((round(along * axial * ux - across * lateral * uy),
                                       round(along * axial * uy + across * lateral * ux)))
                    profiles[level, relief][-1:] = shaped
            ends.append(len(indices) - 1)
            start = end + 1
        if len(indices) == len(coords):
            continue
        variations = font["gvar"].variations[name]
        for variation in variations:
            original = variation.coordinates
            variation.coordinates = [original[i] for i in indices] + original[-4:]
        glyph.coordinates = GlyphCoordinates([glyph.coordinates[i] for i in indices])
        glyph.flags = flags
        glyph.endPtsOfContours = ends
        model = VariationModel([{"ROND": (level - 50) / 50, "SHLD": (relief - 50) / 50}
                                for level, relief in profiles])
        for weight, factor in [(None, 1), ((-1, -1, 0), -.94), ((0, 1, 1), .45)]:
            support = {"TRAP": (0, 1, 1)}
            if weight:
                support["wght"] = weight
            masters = [GlyphCoordinates([(round(x * factor), round(y * factor)) for x, y in pts])
                       for pts in profiles.values()]
            for region, deltas in zip(model.supports, model.getDeltas(masters)):
                if any(x or y for x, y in deltas):
                    deltas.toInt()
                    variations.append(TupleVariation({**support, **region}, list(deltas) + [(0, 0)] * 4))
    extend_axes(font, [("TRAP", 0, 0, 100, "Ink traps"), ("SHLD", 0, 50, 100, "Shoulder relief")])


def update_default_bearings(font):
    # Allo places the pen origin at x=0. The balanced default can move the
    # left edge, including in composites that inherit a wider base glyph.
    outlines, metrics = font["glyf"], font["hmtx"].metrics
    for name in font.getGlyphOrder():
        glyph = outlines[name]
        if glyph.numberOfContours:
            glyph.recalcBounds(outlines)
            metrics[name] = (metrics[name][0], glyph.xMin)


def build(reach, filename):
    source = HERE.parent / "fonts/variable/AlloVariable.ttf"
    font = TTFont(source, lazy=False)
    separate_spacing_accents(font)
    sharp = instantiateVariableFont(font, {"opsz": 14, "wght": 400, "ROND": 0})
    round_masters = {
        level: instantiateVariableFont(font, {"opsz": 14, "wght": 400, "ROND": level})
        for level in (50, 100)
    }
    variations = font["gvar"].variations
    graphics = graphic_glyphs(font)
    count = 0
    for name in font.getGlyphOrder():
        ref = sharp["glyf"][name]
        if ref.numberOfContours <= 0:
            continue
        mapping, flags, flare, cut, ends = [], bytearray(), [], [], []
        start = 0
        for end in ref.endPtsOfContours:
            points, on_curve = ref.coordinates[start:end + 1], ref.flags[start:end + 1]
            if name in graphics:
                rows = graphic_terminals(points, on_curve, reach, name.split(".")[0], ref.yMin, ref.yMax)
            else:
                rows = terminals(points, on_curve, name, reach)
            for (i, j, t), flag, fl, ch in rows:
                mapping.append((start + i, start + j, t))
                flags.append(flag)
                flare.append(fl)
                cut.append(ch)
            ends.append(len(mapping) - 1)
            start = end + 1
        if not any(delta != (0, 0) for delta in flare + cut):
            continue
        glyph = font["glyf"][name]
        coords, _ = font["glyf"]._getCoordinatesAndControls(name, font["hmtx"].metrics)
        for variation in variations[name]:
            variation.calcInferredDeltas(coords, glyph.endPtsOfContours)
            variation.coordinates = project(variation.coordinates, mapping) + variation.coordinates[-4:]
            variation.roundDeltas()
        glyph.coordinates = GlyphCoordinates(project(coords, mapping))
        glyph.flags = flags
        glyph.endPtsOfContours = ends
        for tag, deltas in [("FLAR", flare), ("CHSL", cut)]:
            if any(delta != (0, 0) for delta in deltas):
                rounded = {}
                for level, master in round_masters.items():
                    points = project(master["glyf"][name].coordinates, mapping)
                    rounded[level] = rounded_deltas(points, ends, deltas, 85 if level == 50 else 125)
                # ROND's normalized origin is 50. Add corrections on either
                # side so zero roundness recovers the original sharp carving.
                for support, target in [({}, rounded[50]), ({"ROND": (-1, -1, 0)}, deltas),
                                        ({"ROND": (0, 1, 1)}, rounded[100])]:
                    change = target if not support else [
                        (x - u, y - v) for (x, y), (u, v) in zip(target, rounded[50])]
                    axes = {tag: (0, 1, 1), **support}
                    variations[name].append(TupleVariation(axes, change + [(0, 0)] * 4))
                    thin = [(round(-0.88 * x), round(-0.88 * y)) for x, y in change]
                    variations[name].append(TupleVariation({**axes, "wght": (-1, -1, 0)},
                                                           thin + [(0, 0)] * 4))
        count += 1
    extend_axes(font, AXES)
    names = {1: "Carved Study", 2: "Regular", 3: "Carved Study Regular 1.0",
             4: "Carved Study Regular", 6: "CarvedStudy-Regular", 16: "Carved Study",
             17: "Regular", 25: "CarvedStudy"}
    for record in font["name"].names:
        if record.nameID in names:
            record.string = names[record.nameID].replace("Study", "Study Short") if str(filename).endswith("Short.ttf") else names[record.nameID]
            if record.nameID in (6, 25):
                record.string = record.string.replace(" ", "")
    font.recalcTimestamp = False
    tune_spacing(font)
    add_ink_traps(font)
    tune_counters(font)
    extend_axes(font, [("CNTR", 0, 50, 100, "Counter tension"), ("CBAL", 0, 50, 100, "Counter balance")])
    add_counter_balance(font)
    tune_family_counters(font)
    angular_names = tune_construction_counters(font)
    calibrate_balance(font, angular_names)
    add_join_traps(font)
    update_default_bearings(font)
    font.save(HERE / filename)
    print(f"Added terminal variations to {count} base outlines.")


def finish_profiles(long_path, short_path, output):
    for source, other, default in ((long_path, short_path, 100), (short_path, long_path, 0)):
        with TTFont(source) as font, TTFont(other) as opposite:
            add_profile_outlines(font, opposite, default)
            extend_axes(font, [("FLEN", 0, default, 100, "Flare length"),
                               ("EXPO", -100, 0, 100, "Exposure"),
                               ("VISC", 0, 0, 100, "Viscosity")])
            finish_exposure_mapping(font)
            add_component_clearance(font)
            compact_large_glyphs(font)
            font.recalcTimestamp = False
            add_liquid_joins(font)
            finish_contrast(font)
            add_roman_endpoint(font)
            font.save(output / source.name)


def finish_contrast(font):
    add_editorial_contrast(font)
    extend_axes(font, [("CTST", 0, 0, 100, "Contrast")])
    finish_exposure_mapping(font)
    pack_balance_knots(font)
    compact_large_glyphs(font)


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        long = Path(work) / "CarvedStudy.ttf"
        short = Path(work) / "CarvedStudyShort.ttf"
        build(310, long)
        build(145, short)
        finish_profiles(long, short, HERE)
