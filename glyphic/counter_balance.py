"""Transfer the Counter tension adjustment from inner to outer curves."""
from itertools import product

from fontTools.misc.fixedTools import otRound
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel

from counters import apply_counter_variations
from counter_exteriors import BOWLS, GRAPHIC_SECTORS, LETTER_SECTORS, at_shifts, bowl_shifts, graphics_shifts, letter_shifts


def ink_area(glyph):
    pen = AreaPen(None)
    glyph.draw(pen, None)
    return abs(pen.value)


def graphic_master(name, neutral, inside, flags, ends):
    glyph = neutral[name]._getGlyphInstance()
    shifts = graphics_shifts(name, glyph.coordinates, flags, ends)
    # A long outer perimeter can gain much more ink than a small eye loses,
    # particularly in bold % and degree. Balance their visible strength.
    base_area = ink_area(glyph)
    inner_change = abs(ink_area(inside[name]._getGlyphInstance()) - base_area)
    return fit_ink_budget(glyph, shifts, base_area, 1.25 * inner_change)


def fit_ink_budget(glyph, shifts, base_area, budget, keep_visible=False):
    original = glyph.coordinates
    glyph.coordinates = original + shifts
    outer_change = abs(ink_area(glyph) - base_area)
    glyph.coordinates = original
    if outer_change <= budget:
        return shifts

    # At small counters one font unit matters. Check the rounded shape when
    # fitting the gain, so a long outer edge stays in proportion to its eye.
    low, high = 0., 1.
    best = GlyphCoordinates.zeros(len(shifts))
    gain = budget / outer_change
    for _ in range(10):
        candidate = GlyphCoordinates((otRound(dx * gain), otRound(dy * gain)) for dx, dy in shifts)
        glyph.coordinates = original + candidate
        if abs(ink_area(glyph) - base_area) <= budget:
            low, best = gain, candidate
        else:
            high = gain
        gain = (low + high) / 2
    glyph.coordinates = original
    if keep_visible and budget > 0 and not any(x or y for x, y in best):
        # A tiny inner hook can have a smaller budget than the first printable
        # unit on its outer stroke. Keep the smallest representable response.
        peak = max(max(abs(x), abs(y)) for x, y in shifts)
        if peak:
            best = GlyphCoordinates((otRound(dx * .501 / peak), otRound(dy * .501 / peak))
                                    for dx, dy in shifts)
    return best


def add_counter_balance(font):
    axes = ("opsz", "wght", "ROND")
    levels = ((9, 14, 20, 32), (100, 400, 580, 900), (0, 50, 100))
    locations = [dict(zip(axes, values)) for values in product(*levels)]
    model = VariationModel([font.normalizeLocation(loc) for loc in locations], axisOrder=axes)
    # Both treatments start from the unmodified contour at tension zero.
    sets = [font.getGlyphSet(location={**loc, "CNTR": 0}) for loc in locations]
    inner_sets = [font.getGlyphSet(location=loc) for loc in locations]
    for names, shaping in ((BOWLS, bowl_shifts), (LETTER_SECTORS, letter_shifts),
                           (GRAPHIC_SECTORS, graphics_shifts)):
        for name in sorted(names):
            glyph = font["glyf"][name]
            variations = font["gvar"].variations[name]
            if names is GRAPHIC_SECTORS:
                masters = [graphic_master(name, gs, inside, glyph.flags, glyph.endPtsOfContours)
                           for gs, inside in zip(sets, inner_sets)]
            else:
                masters = [shaping(name, gs[name]._getGlyphInstance().coordinates, glyph.flags,
                                   glyph.endPtsOfContours) for gs in sets]
            apply_balance_variations(variations, variations, model, masters, 1.28)

    # The two sides of the spiral are part of the same contour. Give the open
    # channel its own weight instead of limiting the whole glyph by its small eye.
    name = "at"
    glyph = font["glyf"][name]
    inner, outer = [], []
    for gs in sets:
        coords = gs[name]._getGlyphInstance().coordinates
        inner.append(at_shifts(coords, glyph.flags, glyph.endPtsOfContours, False))
        outer.append(at_shifts(coords, glyph.flags, glyph.endPtsOfContours, True))
    variations = font["gvar"].variations[name]
    start = len(variations)
    upper = [master * 1.55 for master in inner]
    apply_counter_variations(font, name, model, inner, 0, len(glyph.coordinates), upper)
    apply_balance_variations(variations, variations[start:], model, outer, 1.55)


def apply_balance_variations(variations, inner_variations, model, masters, upper_gain=1):
    # At full balance replace the actual inner tuples, including overlapping
    # treatments on e, by the exterior. Each half of CNTR has its own slope.
    inner_variations = list(inner_variations)
    # getDeltas subtracts its supports in place. Prepare the second set of
    # master coordinates before converting the first to tuple deltas.
    upper = [m * upper_gain for m in masters]
    for direction, steps in (((-1, -1, 0), masters), ((0, 1, 1), upper)):
        lower = direction[0] < 0
        corrections = {}
        for region, delta in zip(model.supports, model.getDeltas(steps)):
            delta.toInt()
            corrections[tuple(sorted(region.items()))] = GlyphCoordinates(list(delta) + [(0, 0)] * 4)
        for variation in inner_variations:
            if variation.axes.get("CNTR") != direction or "CBAL" in variation.axes:
                continue
            key = tuple(sorted((k, v) for k, v in variation.axes.items() if k != "CNTR"))
            if key not in corrections:
                corrections[key] = GlyphCoordinates.zeros(len(variation.coordinates))
            if lower:
                corrections[key] += GlyphCoordinates(variation.coordinates)
            else:
                corrections[key] -= GlyphCoordinates(variation.coordinates)
        for region, correction in corrections.items():
            if not any(x or y for x, y in correction):
                continue
            support = {**dict(region), "CBAL": (0, 1, 1)}
            if lower:
                variations.append(TupleVariation(support, list(correction)))
                correction *= -1
            variations.append(TupleVariation({**support, "CNTR": direction}, list(correction)))
