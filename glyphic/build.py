"""Build the carved-terminal study from Allo's released variable TTF."""
from copy import deepcopy
from math import exp, hypot
from unicodedata import category
from pathlib import Path

from spacing import tune_spacing

from fontTools.misc.fixedTools import otRound
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib.instancer import instantiateVariableFont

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


def graphic_glyphs(font):
    # Stylistic, tabular and fraction variants share their encoded base name.
    bases = {name.split(".")[0] for code, name in font.getBestCmap().items()
             if category(chr(code))[0] in "NPS"}
    return {name for name in font.getGlyphOrder()
            if name.split(".")[0] in bases or name == "_zero_percent"}


def graphic_deltas(points, glyph, reach):
    """Broaden outer stroke ends and angle their faces in glyph coordinates.

    Use a single field for the silhouette and its counters so nested contours
    move together. Horizontal bars use their own thickness to limit the cut.
    """
    half_width = max((glyph.xMax - glyph.xMin) / 2, 1)
    half_height = max((glyph.yMax - glyph.yMin) / 2, 1)
    amount_x = min(72, half_width * .19)
    amount_y = min(65, half_height * .22)
    power = 2 if reach > 200 else 4
    flare, cut = [], []
    for x, y in points:
        u = (x - glyph.xMin) / half_width - 1
        v = (y - glyph.yMin) / half_height - 1
        flare.append((round(amount_x * u * abs(v) ** power),
                      round(amount_y * v * abs(u) ** power)))
        cut.append((round(-amount_x * .65 * v * abs(u) ** 2),
                    round(amount_y * u * (.35 + .65 * abs(v)))))
    if not any(dx or dy for dx, dy in flare):
        # A diamond has every vertex on a centerline. Widen its side tips.
        flare = [(round(amount_x * ((x - glyph.xMin) / half_width - 1)), 0)
                 for x, _ in points]
    return flare, cut


def project(coords, mapping):
    """Split the same straight segments in the base outline and every master."""
    return [coords[i] if i == j else tuple(otRound(a + (b - a) * t)
            for a, b in zip(coords[i], coords[j])) for i, j, t in mapping]


def extend_axes(font):
    for tag, low, default, high, label in AXES:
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
    # Positions, advances and kerning are independent of the two new axes.
    for table in ("GDEF", "HVAR", "MVAR"):
        store = font[table].table.VarStore
        if store:
            regions = store.VarRegionList
            for region in regions.Region:
                for _ in AXES:
                    neutral = otTables.VarRegionAxis()
                    neutral.StartCoord = neutral.PeakCoord = neutral.EndCoord = 0
                    region.VarRegionAxis.append(neutral)
            regions.RegionAxisCount += len(AXES)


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
            rows = terminals(ref.coordinates[start:end + 1], ref.flags[start:end + 1], name, reach)
            for (i, j, t), flag, fl, ch in rows:
                mapping.append((start + i, start + j, t))
                flags.append(flag)
                flare.append(fl)
                cut.append(ch)
            ends.append(len(mapping) - 1)
            start = end + 1
        if name in graphics:
            graphic_flare, graphic_cut = graphic_deltas(project(ref.coordinates, mapping), ref, reach)
            if not any(dx or dy for dx, dy in flare):
                flare = graphic_flare
            if not any(dx or dy for dx, dy in cut):
                cut = graphic_cut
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
    extend_axes(font)
    names = {1: "Carved Study", 2: "Regular", 3: "Carved Study Regular 1.0",
             4: "Carved Study Regular", 6: "CarvedStudy-Regular", 16: "Carved Study",
             17: "Regular", 25: "CarvedStudy"}
    for record in font["name"].names:
        if record.nameID in names:
            record.string = names[record.nameID].replace("Study", "Study Short") if filename.endswith("Short.ttf") else names[record.nameID]
            if record.nameID in (6, 25):
                record.string = record.string.replace(" ", "")
    font.recalcTimestamp = False
    tune_spacing(font)
    font.save(HERE / filename)
    print(f"Added terminal variations to {count} base outlines.")


if __name__ == "__main__":
    build(310, "CarvedStudy.ttf")
    build(145, "CarvedStudyShort.ttf")
