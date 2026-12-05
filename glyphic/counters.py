"""Shape selected closed counters while retaining each glyph's exterior and advance."""
from itertools import product

from fontTools.misc.fixedTools import otRound
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib.models import VariationModel

from open_counters import APERTURES, ARCHES, FIGURES, aperture_shifts, arch_shifts, figure_shifts, s_shifts


# Each entry names an enclosing contour and the strengths of its consecutive holes.
# Other contours, including fused accents and the underline in dong, stay in place.
ORIGINAL = (("o O zero zero.sups", 0, (.46,)),)
EXTENDED = (
    ("Ohorn ohorn ohorntilde", 0, (.46,)),
    ("b d p q g a.1 aogonek.1 thorn dong eth", 0, (.28,)),
    ("becyrillic becyrillic.SRB afii10048 iucyrillic iucyrillic.BGR", 0, (.26,)),
    ("o.sups ordmasculine", 0, (.24,)),
    ("a aogonek a.sups ordfeminine", 0, (.12,)),
    ("e eogonek eturn e.sups", 0, (.14,)),
    ("ae", 0, (.12, .14)),
    ("D P R Thorn OE peso uni20BD", 0, (.20,)),
    ("B bitcoin baht", 0, (.20, .18)),
    ("theta", 0, (.18, .16)),
    ("six nine", 0, (.17,)),
    ("six.ss01 nine.ss01", 0, (.19,)),
    ("six.sups nine.sups", 0, (.21,)),
    ("eight", 0, (.18, .16)),
    ("eight.sups", 0, (.19, .19)),
    ("_zero_percent degree", 0, (.18,)),
    ("currency uni2315", 0, (.15,)),
    ("numero", 1, (.18,)),
    ("infinity", 0, (.10, .10)),
    ("ampersand", 0, (.11, .11)),
    ("section", 0, (.10,)),
    ("at", 0, (.055,)),
)


def counter_shifts(coords, ends, flags, outer, strengths):
    """Expand diagonal quarters, limiting the movement by nearby ink thickness."""
    starts = [0] + [end + 1 for end in ends[:-1]]
    contours = [coords[start:end + 1] for start, end in zip(starts, ends)]
    holes = range(outer + 1, outer + 1 + len(strengths))
    shifts = [[0, 0] for _ in coords]
    for axis in (0, 1):
        bounds = [(min(p[axis] for p in ring), max(p[axis] for p in ring)) for ring in contours]
        outside_low, outside_high = bounds[outer]
        for hole, strength in zip(holes, strengths):
            low, high = bounds[hole]
            center, radius = (low + high) / 2, (high - low) / 2
            wall = min(low - outside_low, outside_high - high)
            for sibling in holes:
                other_low, other_high = bounds[sibling]
                if other_high < low:
                    wall = min(wall, low - other_high)
                elif other_low > high:
                    wall = min(wall, other_low - high)
            amplitude = strength * min(radius, 2 * max(0, wall))
            ring = contours[hole]
            for j, p in enumerate(ring):
                i = starts[hole] + j
                # Preserve both ends of straight edges, including bowl ledges
                # and the crossbar in e. Curved handles nearby still respond.
                if flags[i] & 1 and (
                    flags[starts[hole] + (j - 1) % len(ring)] & 1 or
                    flags[starts[hole] + (j + 1) % len(ring)] & 1
                ):
                    continue
                u = (p[axis] - center) / radius
                shifts[i][axis] = otRound(amplitude * u * (1 - abs(u)))
    return GlyphCoordinates(shifts)


def master_grid(font, axes, levels):
    locations = [dict(zip(axes, values)) for values in product(*levels)]
    model = VariationModel([font.normalizeLocation(m) for m in locations], axisOrder=axes)
    return model, [font.getGlyphSet(location=m) for m in locations]


def apply_counter_variations(font, name, model, shifts, first, end):
    glyph = font['glyf'][name]
    original, _ = font['glyf']._getCoordinatesAndControls(name, font['hmtx'].metrics)
    variations = font['gvar'].variations[name]
    # IUP interpolates within one contour. Resolve it against the original
    # shape wherever the default moves, preserving other contours and bearings.
    for variation in variations:
        before = variation.coordinates[:first]
        after = variation.coordinates[end:]
        variation.calcInferredDeltas(original, glyph.endPtsOfContours)
        variation.roundDeltas()
        variation.coordinates[:first] = before
        variation.coordinates[end:] = after

    deltas = model.getDeltas(shifts)
    glyph.coordinates += deltas[0]
    for support, delta in zip(model.supports, deltas):
        delta.toInt()
        if not any(x or y for x, y in delta):
            continue
        values = list(delta) + [(0, 0)] * 4
        if support:
            variations.append(TupleVariation(support, values))
        # At zero cancel the adjustment, at 50 apply it once, at 100 twice.
        reverse = [(-x, -y) for x, y in values]
        variations.append(TupleVariation({**support, "CNTR": (-1, -1, 0)}, reverse))
        variations.append(TupleVariation({**support, "CNTR": (0, 1, 1)}, values.copy()))


def tune_open_counters(font):
    model, sets = master_grid(font, ('opsz', 'wght', 'ROND'),
                              ((9, 14, 20, 32), (100, 400, 580, 900), (0, 50, 100)))
    for names, shaping in ((ARCHES, arch_shifts), (APERTURES, aperture_shifts),
                           (FIGURES, figure_shifts), (('s',), s_shifts)):
        for name in names:
            glyph = font['glyf'][name]
            shifts = [shaping(name, gs[name]._getGlyphInstance().coordinates, glyph.flags) for gs in sets]
            apply_counter_variations(font, name, model, shifts, 0, glyph.endPtsOfContours[0] + 1)


def tune_counters(font):
    model, sets = master_grid(font, ('opsz', 'wght'), ((9, 14, 20, 32), (100, 400, 580, 900)))
    for names, outer, strengths in ORIGINAL + EXTENDED:
        for name in names.split():
            glyph = font['glyf'][name]
            shifts = []
            for gs in sets:
                local_strengths = strengths
                if name == "eight":
                    # The bottom loop carries the stronger cut at regular and heavy
                    # weights. At the hairline, give both bowls the gentler treatment.
                    thin = max(0, -gs.location.get("wght", 0))
                    local_strengths = tuple(s + thin * (.13 - s) for s in strengths)
                coords = gs[name]._getGlyphInstance().coordinates
                shifts.append(counter_shifts(coords, glyph.endPtsOfContours, glyph.flags, outer, local_strengths))
            apply_counter_variations(font, name, model, shifts, glyph.endPtsOfContours[outer] + 1,
                                     glyph.endPtsOfContours[outer + len(strengths)] + 1)
    tune_open_counters(font)
