"""Tighten the inner turns of round letters and figures in the existing masters."""
from itertools import product

from fontTools.misc.fixedTools import otRound
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib.models import VariationModel


def counter_shifts(coords, first_end, last_end, strength):
    """Expand diagonal quarters, keeping cardinal points and outside contours fixed."""
    exterior = coords[:first_end + 1]
    inside = coords[first_end + 1:last_end + 1]
    shifts = [[0, 0] for _ in coords]
    for axis in (0, 1):
        values = [p[axis] for p in inside]
        low, high = min(values), max(values)
        center, radius = (low + high) / 2, (high - low) / 2
        # Hairline weights have less ink available at the four corners.
        stem = min(low - min(p[axis] for p in exterior), max(p[axis] for p in exterior) - high)
        amplitude = strength * min(radius, 2 * stem)
        for i, value in enumerate(values, first_end + 1):
            u = (value - center) / radius
            shifts[i][axis] = otRound(amplitude * u * (1 - abs(u)))
    return shifts


def tune_counters(font, strength=.46):
    # Accents and dotted, slashed, tabular and denominator zeroes inherit
    # these four base drawings through their existing TrueType components.
    axes = ('opsz', 'wght')
    masters = [dict(zip(axes, values)) for values in product((9, 14, 20, 32), (100, 400, 580, 900))]
    normalized = [font.normalizeLocation(m) for m in masters]
    model = VariationModel(normalized, axisOrder=list(axes))
    sets = [font.getGlyphSet(location=m) for m in masters]
    for name in ('o', 'O', 'zero', 'zero.sups'):
        glyph = font['glyf'][name]
        original, _ = font['glyf']._getCoordinatesAndControls(name, font['hmtx'].metrics)
        tuples = font['gvar'].variations[name]
        shifts = []
        for gs in sets:
            coords = gs[name]._getGlyphInstance().coordinates
            shifts.append(GlyphCoordinates(counter_shifts(coords, *glyph.endPtsOfContours, strength)))
        # Freeze inferred counter deltas against their original coordinates.
        # Leave IUP intact on the exterior, preserving its exact interpolation.
        first_inside = glyph.endPtsOfContours[0] + 1
        for variation in tuples:
            outside = variation.coordinates[:first_inside]
            variation.calcInferredDeltas(original, glyph.endPtsOfContours)
            variation.roundDeltas()
            variation.coordinates[:first_inside] = outside

        deltas = model.getDeltas(shifts)
        glyph.coordinates += deltas[0]
        for support, delta in zip(model.supports, deltas):
            delta.toInt()
            if not any(x or y for x, y in delta):
                continue
            values = list(delta) + [(0, 0)] * 4
            if support:
                tuples.append(TupleVariation(support, values))
            # The selected design is the default. At zero, cancel its
            # adjustment at every optical size and weight; at 100, double it.
            reverse = [(-x, -y) for x, y in values]
            tuples.append(TupleVariation({**support, "CNTR": (-1, -1, 0)}, reverse))
            tuples.append(TupleVariation({**support, "CNTR": (0, 1, 1)}, values.copy()))
