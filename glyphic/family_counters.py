"""Find sustained curved strokes in the rest of the character set."""
from math import atan2, degrees, hypot
from unicodedata import category

from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from counter_balance import apply_balance_variations, fit_ink_budget, ink_area
from counter_exteriors import shift_chain
from counters import apply_counter_variations, master_grid, upper_curve_gain
from open_counters import tighten_arc
from symbol_curves import CURVED_SIGNS, sign_curves


# C and G share a rhythm. The aperture and spur, S spine, and Q tail have
# deliberately shorter treatment than an uninterrupted quadrant.
CAPS = {
    'C': (((0, 4, 9, 14, 18), (.55, 1, 1, .55), (31, 35, 39, 43, 47), (.55, 1, 1, .55), (9, 39, 0), .24),),
    'G': (((0, 5, 10, 15, 19), (.80, 1, 1, .55), (33, 37, 41, 45, 49), (.55, 1, 1, .80), (10, 41, 0), .24),),
    'U': (((0, 4, 8), (1, 1), (26, 30, 34), (1, 1), (4, 30, 1), .26),),
    'J': (((0, 4, 8), (1, .7), (26, 30, 34), (.7, 1), (4, 30, 1), .23),),
    'Q': (((3, 8, 13, 18), (1, 1, 1), (56, 60, 64, 68), (1, 1, 1), (8, 64, 0), .25),),
    'S': (((0, 4, 8), (1, .60), (20, 24, 28, 31), (.60, 1, .45), (4, 24, 1), .16),
          ((35, 39, 43), (1, .60), (57, 61, 65, 69), (.60, 1, .45), (39, 61, 1), .16)),
}

CAPS['Uhorn'] = CAPS['U']
CAPS['Uogonek'] = (((3, 7), (1,), (25, 29, 33), (1, 1), (3, 29, 1), .26),)

# Add a second swept stroke on selected already-treated letters.
SUPPLEMENTAL = {
    'a': {(17, 21), (21, 25), (38, 42), (42, 47)},
    'aogonek': {(17, 21), (21, 25), (38, 42), (42, 47)},
    'a.sups': {(14, 17), (17, 20), (31, 34), (34, 38)},
    'ordfeminine': {(14, 17), (17, 20), (31, 34), (34, 38)},
    'e.sups': {(20, 23), (23, 26), (0, 3), (3, 7)},
    'g': {(21, 25), (25, 29), (0, 5), (5, 9)},
    'ljecyrillic': {(10, 14), (39, 43)},
}

# The construction pass shapes these strokes and diagrams. In Д, the short
# clockwise return belongs to the triangular counter rather than the exterior.
GEOMETRIC = {'circleblack', 'uni25CB', 'brokenCircleNorthWestArrow', 'placeofinterestsign',
             'asciitilde', 'afii57636', 'approxequal', 'uni2248', 'blackSquare', 'whiteSquare',
             'blackstar', 'afii10021', 'decyrillic'}


def capital_shifts(name, glyph, exterior):
    coords = glyph.coordinates
    shifts = GlyphCoordinates.zeros(len(coords))
    for outer, outer_tapers, inner, inner_tapers, (p, q, axis), gain in CAPS[name]:
        wall = abs(coords[p][axis] - coords[q][axis])
        anchors, tapers = (outer, outer_tapers) if exterior else (inner, inner_tapers)
        limit = gain * wall
        if exterior:
            xs, ys = zip(*(coords[i] for i in inner))
            size = max(max(xs) - min(xs), max(ys) - min(ys))
            limit *= size / max(1, size + 2 * wall)
        shift_chain(shifts, coords, glyph.flags, glyph.endPtsOfContours, anchors,
                    [gain * taper for taper in tapers], [limit * taper for taper in tapers], True)
    return shifts


def curved_spans(name, glyph):
    """Select by curvature on the sharp master so rounded caps and traps stay independent."""
    coords = glyph.coordinates
    result = []
    first = 0
    for ring, last in enumerate(glyph.endPtsOfContours):
        anchors = [i for i in range(first, last + 1) if glyph.flags[i] & 1]
        for a, b in zip(anchors, anchors[1:] + anchors[:1]):
            if (name.startswith('question') and ring > 0) or (name.startswith('uni060B') and ring > 1):
                continue
            handles = list(range(a + 1, b)) if a < b else [*range(a + 1, last + 1), *range(first, b)]
            if len(handles) < 2:
                continue
            start, end = coords[a], coords[b]
            dx, dy = end[0] - start[0], end[1] - start[1]
            chord = hypot(dx, dy)
            if chord < 140:
                continue
            rise = max(abs(dx * (coords[i][1] - start[1]) - dy * (coords[i][0] - start[0])) for i in handles)
            if rise < chord * max(20, .06 * chord):
                continue
            points = [start, *(coords[i] for i in handles), end]
            vectors = [(q[0] - p[0], q[1] - p[1]) for p, q in zip(points, points[1:])]
            (ux, uy), (vx, vy) = vectors[0], vectors[-1]
            turn = degrees(atan2(ux * vy - uy * vx, ux * vx + uy * vy))
            if not 25 <= abs(turn) <= 150:
                continue
            if any((x * v - y * u) * turn < -1 for (x, y), (u, v) in zip(vectors, vectors[1:])):
                continue
            result.append((a, b, handles, turn < 0))
        first = last + 1
    return result


def tighten_hook_return(shifts, glyph, a, b, handles, limit):
    """Shorten the bend of a hook while giving its adjoining return the same tangent."""
    coords = glyph.coordinates
    # The apex is the endpoint with a horizontal tangent. The opposite end
    # meets the stem. Move the apex towards that stem to lengthen the flat.
    choices = ((a, b, handles[0], -1), (b, a, handles[-1], 1))
    for pole, stem, handle, step in choices:
        px, py = coords[pole]
        hx, hy = coords[handle]
        span = coords[stem][0] - px
        if abs(span) < 32 or abs(hy - py) > .12 * abs(hx - px):
            continue
        first = next((end + 1 for end in reversed(glyph.endPtsOfContours) if end < pole), 0)
        last = next(end for end in glyph.endPtsOfContours if end >= pole)
        i = first + (pole - first + step) % (last - first + 1)
        returning = []
        while not glyph.flags[i] & 1:
            returning.append(i)
            i = first + (i - first + step) % (last - first + 1)
        if not returning or (coords[i][0] - px) * span >= 0:
            continue
        gain = min(.15, .38 * limit / abs(span))
        for j in (*handles, pole):
            dx, dy = shifts[j]
            shifts[j] = dx + round(gain * (coords[stem][0] - coords[j][0])), dy
        for k, j in enumerate(returning):
            dx, dy = shifts[j]
            shifts[j] = dx + round(gain * span * (1 - k / len(returning))), dy
        break


def family_shifts(name, glyph, spans, limit, strength):
    inner = GlyphCoordinates.zeros(len(glyph.coordinates))
    outer = GlyphCoordinates.zeros(len(glyph.coordinates))
    hook = (name in {'jdotless', 'esh', 't', 'tbar', 'f', 'f.short', '_part.f_base'}
            or (len(name) > 1 and set(name.split('_')) <= {'f', 't'}))
    for a, b, handles, is_outer in spans:
        target = outer if is_outer else inner
        # The outer perimeter is usually longer. Give the inner space the
        # firmer turn and taper both to the ink available in the current master.
        gain = strength * (.76 if is_outer else 1)
        tighten_arc(target, glyph.coordinates, glyph.flags, a, b, gain, limit * gain, handles, True, True)
        if hook:
            tighten_hook_return(target, glyph, a, b, handles, limit)
    base_area = ink_area(glyph)
    inner = fit_ink_budget(glyph, inner, base_area, .035 * base_area)
    original = glyph.coordinates
    glyph.coordinates = original + inner
    inner_change = abs(ink_area(glyph) - base_area)
    glyph.coordinates = original
    outer = fit_ink_budget(glyph, outer, base_area, 1.30 * inner_change, keep_visible=True)
    return inner, outer


def tune_family_counters(font, strength=.30):
    axes = ('opsz', 'wght', 'ROND')
    model, sets = master_grid(font, axes, ((9, 14, 20, 32), (100, 400, 580, 900), (0, 50, 100)))
    sharp = font.getGlyphSet(location=dict(opsz=14, wght=400, ROND=0, CNTR=0))
    limits = []
    for gs in sets:
        cap = gs['O']._getGlyphInstance()
        split = cap.endPtsOfContours[0] + 1
        wall = max(y for _, y in cap.coordinates[:split]) - max(y for _, y in cap.coordinates[split:])
        limits.append(.65 * wall)
    classes = font['GDEF'].table.GlyphClassDef.classDefs
    symbols = {n.split('.')[0] for cp, n in font.getBestCmap().items() if category(chr(cp))[0] in 'PS'}
    fixed_marks = {'Aogonek', 'Eogonek', 'Iogonek', 'Iogonek.1', 'iogonek', 'iogonek.ss05', 'uni012F.ccmp'}
    for name in font.getGlyphOrder():
        glyph = font['glyf'][name]
        if glyph.numberOfContours < 1 or name in GEOMETRIC or name == '.notdef' or classes.get(name) == 3:
            continue
        variations = font['gvar'].variations[name]
        if name in fixed_marks or 'comb' in name or name.startswith(('ogonek.', 'commaaccent')):
            continue
        if name not in SUPPLEMENTAL and name not in CURVED_SIGNS and any('CNTR' in v.axes for v in variations):
            continue
        spans = curved_spans(name, sharp[name]._getGlyphInstance())
        if name in SUPPLEMENTAL:
            spans = [span for span in spans if span[:2] in SUPPLEMENTAL[name]]
        gain = min(strength, .21) if name.split('.')[0] in symbols else strength
        # Route dots, solid emblems and single-sided shapes through the
        # construction pass when they lack a pair of curved strokes.
        if name not in CAPS and name not in CURVED_SIGNS and {outer for *_, outer in spans} != {False, True}:
            continue
        inner_masters, outer_masters = [], []
        for gs, limit in zip(sets, limits):
            instance = gs[name]._getGlyphInstance()
            if name in CURVED_SIGNS:
                inside, outside = sign_curves(name, instance)
            elif name in CAPS:
                inside, outside = (capital_shifts(name, instance, exterior) for exterior in (False, True))
            else:
                inside, outside = family_shifts(name, instance, spans, limit, gain)
            inner_masters.append(inside)
            outer_masters.append(outside)
        if not all(any(dx or dy for master in side for dx, dy in master) for side in (inner_masters, outer_masters)):
            continue
        start = len(variations)
        upper = [m * upper_curve_gain(name) for m in inner_masters]
        apply_counter_variations(font, name, model, inner_masters, 0, len(glyph.coordinates), upper)
        outer_gain = upper_curve_gain(name) if name in CURVED_SIGNS else 1.28
        apply_balance_variations(variations, variations[start:], model, outer_masters, outer_gain)
