"""Fit native quadratic fillets into the two cusps where round neighbors meet."""
from io import BytesIO
from itertools import product

import numpy as np
import uharfbuzz as hb
from fontTools.otlLib.builder import buildCoverage, buildLookup, buildMultipleSubstSubtable
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.featureVars import addFeatureVariationsRaw
from fontTools.varLib.models import VariationModel

from profile_axes import append_outline


# Each entry has one facing lobe per row of dots. Preserve the two separate
# joints of a colon throughout interpolation, including its collapsed masters.
PAIRS = {
    "oo": 1, "OO": 1, "oO": 1, "Oo": 1, ")(": 1, "..": 1, "::": 2,
    "••": 1, "··": 1, "●●": 1, "●•": 1, "•●": 1, "•·": 1, "·•": 1,
}


def edges(font, gid, ys):
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    lo, hi = np.full(len(ys), np.inf), np.full(len(ys), -np.inf)
    def edge(p, q):
        if abs(p[1] - q[1]) < .001:
            return
        a, b = np.searchsorted(ys, sorted((p[1], q[1])))
        x = p[0] + (q[0] - p[0]) * (ys[a:b] - p[1]) / (q[1] - p[1])
        np.minimum(lo[a:b], x, out=lo[a:b])
        np.maximum(hi[a:b], x, out=hi[a:b])

    for op, args in pen.value:
        if op == "moveTo":
            prev = start = np.asarray(args[0])
        elif op == "qCurveTo":
            control, end = np.asarray(args)
            t = np.linspace(0, 1, 17)[:, None]
            path = (1-t)**2 * prev + 2*t*(1-t)*control + t**2 * end
            for p, q in zip(path, path[1:]):
                edge(p, q)
            prev = end
        elif op in ("lineTo", "closePath"):
            end = np.asarray(args[0]) if args else start
            edge(prev, end)
            prev = end
    return lo, hi


def joint(ys, left, right, radius):
    gap = right - left
    radius = min(radius, .36 * (ys[-1] - ys[0]))
    inside = np.flatnonzero(gap <= 0)
    near = np.flatnonzero(gap < gap.min() + 6)
    closest = near[len(near) // 2]
    anchor = [right[closest] + 24, ys[closest]]
    # A degenerate outline has no area at any interpolation of dormant
    # masters. Keep it registered to the two contact cusps.
    boundaries = (inside[-1], inside[0]) if len(inside) else (closest, closest)
    base = [np.tile([(left[i] + right[i]) / 2, ys[i]] if len(inside) else anchor, (4, 1))
            for i in boundaries]
    if not len(inside) or not radius:
        return np.vstack([np.vstack((curve, anchor)) for curve in base])
    curves = []
    for side, origin in zip((1, -1), boundaries):
        candidates = np.arange(origin, len(ys) if side > 0 else -1, side)
        hits = candidates[gap[candidates] >= radius]
        if not len(hits) and gap[candidates[-1]] > .25 * radius:
            hits = candidates[-1:]
        if not len(hits):
            curves.append(base[0] if side > 0 else base[1])
            continue
        i = hits[0]
        low, high = max(i-2, 0), min(i+2, len(ys)-1)
        dy = ys[high] - ys[low]
        # dx/dy gives the end tangent without exploding at a vertical edge.
        a = -side * (left[high] - left[low]) / dy
        b = side * (right[high] - right[low]) / dy
        if min(a, b) < 0:
            curves.append(base[0] if side > 0 else base[1])
            continue
        span = gap[i]
        depth = min(.48 * abs(ys[i] - ys[origin]), .85 * span / max(.05, a+b))
        y = ys[i]
        mid = y - side * depth
        # The two quadratic handles share a horizontal tangent at their
        # implied midpoint. Sink the ends slightly into each painted stroke.
        curve = [[left[i]-2, y], [left[i]-2+a*depth, mid],
                 [right[i]+2-b*depth, mid], [right[i]+2, y]]
        curves.append(curve if side > 0 else curve[::-1])
    # Close each fillet inside the facing stroke. Even during first contact
    # an interpolated patch grows out of ink instead of hanging in the gap.
    return np.vstack([np.vstack((curve, anchor)) for curve in curves])


def pair_outline(font, text, count, profiles, ys, radius):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    a, b = buf.glyph_infos
    pos, nxt = buf.glyph_positions
    left = profiles[a.codepoint][1] + pos.x_offset - pos.x_advance
    right = profiles[b.codepoint][0] + nxt.x_offset
    rows = np.flatnonzero(np.isfinite(left) & np.isfinite(right))
    # At display Black the two dots can touch. Keep their respective
    # regions anchored to the bottom and top halves of the glyph.
    bands = np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1)
    if count == 2 and len(bands) == 1:
        bands = np.array_split(rows, 2)
    if len(bands) != count:
        raise ValueError(f"Unexpected contact contours for {text!r}")
    return np.vstack([joint(ys[idx], left[idx], right[idx], radius) for idx in bands])


def add_liquid_joins(font):
    data = BytesIO()
    font.save(data)
    shaper = hb.Font(hb.Face(data.getvalue()))
    em = shaper.face.upem
    ys = np.arange(-em, 1.5*em, em / 512)
    cmap = font.getBestCmap()
    ids = {shaper.get_nominal_glyph(ord(c)) for pair in PAIRS for c in pair}
    masters = {key: [] for key in PAIRS}
    locations = []
    # The sub-pixel seam is fitted in the actual kerned pair. The extra
    # shoulder at weight 640 captures the onset of contact around display sizes.
    for w, op, rnd, expo, visc in product((100, 260, 400, 640, 900), (9, 14, 32),
                                           (0, 50, 100), (0, -50, -75, -90, -100), (0, 100)):
        loc = dict(wght=w, opsz=op, ROND=rnd, EXPO=expo, VISC=visc, FLAR=100, CHSL=100)
        shaper.set_variations(loc)
        coords = font.normalizeLocation(loc)
        # avar scales VISC with exposure. Store a full-strength response at
        # each master and let the existing mapped coordinate ramp the fillet.
        locations.append({tag: coords.get(tag, 0) for tag in ("wght", "opsz", "ROND", "EXPO")}
                         | {"VISC": visc / 100})
        profiles = {gid: edges(shaper, gid, ys) for gid in ids}
        for key, count in PAIRS.items():
            shape = pair_outline(shaper, key, count, profiles, ys, .22 * em if visc else 0)
            masters[key].append(np.rint(shape))
    model = VariationModel(locations)
    gsub = font["GSUB"].table
    lookups = gsub.LookupList.Lookup
    order = font.getGlyphOrder()[:]
    gvar = font["gvar"].variations
    metrics = font["hmtx"].metrics
    advance_map = font["HVAR"].table.AdvWidthMap.mapping
    contexts = []
    for key, shapes in masters.items():
        first, second = [cmap[ord(c)] for c in key]
        name = f"_join.{first}.{second}"
        base, *deltas = model.getDeltas(shapes)
        pen = TTGlyphPen(None, outputImpliedClosingLine=True)
        for start, first_control, second_control, end, anchor in base.reshape(-1, 5, 2):
            pen.moveTo(start)
            pen.qCurveTo(first_control, second_control, end)
            pen.lineTo(anchor)
            pen.closePath()
        # Retain the compatible knots of dormant, zero-area fillets.
        glyph = pen.glyph(dropImpliedOnCurves=False)
        font["glyf"][name] = glyph
        metrics[name] = (0, int(base[:, 0].min()))
        advance_map[name] = 0xFFFFFFFF
        font["GDEF"].table.GlyphClassDef.classDefs[name] = 3
        variations = gvar[name] = []
        for support, delta in zip(model.supports[1:], deltas):
            append_outline(variations, support, delta)
        order.append(name)
        context = ot.ChainContextSubst()
        context.Format = 3
        context.BacktrackCoverage = []
        context.InputCoverage = [buildCoverage([first], font.getReverseGlyphMap())]
        context.LookAheadCoverage = [buildCoverage([second], font.getReverseGlyphMap())]
        record = ot.SubstLookupRecord()
        record.SequenceIndex = 0
        record.LookupListIndex = len(lookups)
        context.SubstLookupRecord = [record]
        contexts.append(context)
        lookups.append(buildLookup([buildMultipleSubstSubtable({first: [first, name]})], table="GSUB"))
    font.setGlyphOrder(order)
    idx = len(lookups)
    lookups.append(buildLookup(contexts, table="GSUB"))
    gsub.LookupList.LookupCount = len(lookups)
    addFeatureVariationsRaw(font, gsub, [({"VISC": (1/16384, 1)}, [idx])], featureTag="rclt")
