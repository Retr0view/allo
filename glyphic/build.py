"""Build the carved-terminal study from Allo's released variable TTF."""
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
AXES = [("FLAR", 0, 0, 100, "Terminal flare"), ("CHSL", 0, 0, 100, "Chisel cut")]


def terminals(points, flags):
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
        if depths[0] * depths[1] <= 0 or min(map(abs, depths)) < 360:
            continue
        if any(points[i][0] != points[j][0] or not (flags[i] & flags[j] & 1)
               for i, j in sides):
            continue
        mid = (x + points[end][0]) / 2
        depth = 155 if depths[0] > 0 else -155
        shoulders.setdefault(before, []).append((x, y + depth))
        shoulders.setdefault(end, []).append((points[end][0], y + depth))
        i = start
        while True:
            fraction = (points[i][0] - mid) / (width / 2)
            moves[i] = ((round(52 * fraction), 0), (0, round(30 * fraction)))
            if i == end:
                break
            i = (i + 1) % n
    result = []
    for i, point in enumerate(points):
        flare, cut = moves.get(i, ((0, 0), (0, 0)))
        result.append((point, flags[i], flare, cut))
        for shoulder in sorted(shoulders.get(i, []), key=lambda p: abs(p[1] - point[1])):
            result.append((shoulder, 1, (0, 0), (0, 0)))
    return result


def build():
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
            rows.extend(terminals(glyph.coordinates[start:end + 1], glyph.flags[start:end + 1]))
            ends.append(len(rows) - 1)
            start = end + 1
        if len(rows) == len(glyph.coordinates):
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
            record.string = names[record.nameID]
    font.recalcTimestamp = False
    font.save(HERE / "CarvedStudy.ttf")
    print(f"Added terminal variations to {len(variations)} base outlines.")


if __name__ == "__main__":
    build()
