"""Build the carved-terminal study from Allo's released variable TTF."""
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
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
    result = []
    for i, point in enumerate(points):
        flare, cut = moves.get(i, ((0, 0), (0, 0)))
        x, y = point
        # The two faces of s turn in opposite directions toward their counters.
        if name == "s" and 8 <= i <= 19:
            t = (x - 108) / 152
            cut = (round(30 - 144*t), round(-38 + 118*t))
        elif name == "s" and 41 <= i <= 54:
            t = (930 - x) / 143
            cut = (round(-20 + 133*t), round(38 - 118*t))
        elif name == "r" and 25 <= i <= 38:
            t = (1123 - y) / 174
            cut = (round(13*t), round(-50*t))
        elif name == "r" and i in (39, 40):
            cut = ((10, -38) if i == 39 else (3, -6))
        result.append((point, flags[i], flare, cut))
        for shoulder, flag in sorted(shoulders.get(i, []), key=lambda item: abs(item[0][1] - point[1])):
            result.append((shoulder, flag, (0, 0), (0, 0)))
    return result


def capital_e(reach):
    # Straight segments at zero; off-curve controls hold the tangents at each root.
    rows = []
    def point(x, y, flare=(0, 0), cut=(0, 0), on=1):
        rows.append(((x, y), on, flare, cut))

    point(170, 0, (-32, 0))
    point(170, reach // 3, on=0)
    point(170, reach)
    point(170, 1490 - reach)
    point(170, 1490 - reach // 3, on=0)
    point(170, 1490, (-32, 0))
    for tip, high, low, top_lift, bottom_lift, skew in [
        (1123, 1490, 1322, 0, -70, 38),
        (1075, 836, 668, 30, -30, 0),
        (1132, 168, 0, 70, 0, -38),
    ]:
        point(tip - reach, high)
        point(tip - reach // 3, high, on=0)
        point(tip, high, (0, top_lift), (max(-skew, 0), 0))
        point(tip, low, (0, bottom_lift), (max(skew, 0), 0))
        point(tip - reach // 3, low, on=0)
        point(tip - reach, low)
        if low:
            point(358, low)
            point(358, 836 if high == 1490 else 168)
    return rows


def build(reach, filename):
    source = HERE.parent / "fonts/variable/AlloVariable.ttf"
    font = instantiateVariableFont(TTFont(source), {"opsz": 14, "wght": 400, "ROND": 0})
    builder = FontBuilder(font=font)
    builder.setupFvar(AXES, [])
    builder.setupStat([dict(tag=tag, name=name) for tag, _, _, _, name in AXES])
    variations = {}
    for name in font.getGlyphOrder():
        glyph = font["glyf"][name]
        if glyph.numberOfContours <= 0:
            continue
        rows, ends = [], []
        start = 0
        for end in glyph.endPtsOfContours:
            if name == "E":
                rows.extend(capital_e(reach))
            else:
                rows.extend(terminals(glyph.coordinates[start:end + 1], glyph.flags[start:end + 1], name, reach))
            ends.append(len(rows) - 1)
            start = end + 1
        if not any(flare != (0, 0) or cut != (0, 0) for _, _, flare, cut in rows):
            continue
        coords, flags, flare, cut = zip(*rows)
        glyph.coordinates = GlyphCoordinates(coords)
        glyph.flags = bytearray(flags)
        glyph.endPtsOfContours = ends
        variations[name] = [
            TupleVariation({tag: (0, 1, 1)}, list(deltas) + [(0, 0)] * 4)
            for tag, deltas in [("FLAR", flare), ("CHSL", cut)]
        ]

    builder.setupGvar(variations)
    names = {1: "Carved Study", 2: "Regular", 3: "Carved Study Regular 1.0",
             4: "Carved Study Regular", 6: "CarvedStudy-Regular", 16: "Carved Study",
             17: "Regular", 25: "CarvedStudy"}
    for record in font["name"].names:
        if record.nameID in names:
            record.string = names[record.nameID].replace("Study", "Study Short") if filename.endswith("Short.ttf") else names[record.nameID]
            if record.nameID in (6, 25):
                record.string = record.string.replace(" ", "")
    font.recalcTimestamp = False
    font.save(HERE / filename)
    print(f"Added terminal variations to {len(variations)} base outlines.")


if __name__ == "__main__":
    build(310, "CarvedStudy.ttf")
    build(145, "CarvedStudyShort.ttf")
