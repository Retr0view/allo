"""Fit native quadratic contact bridges between neighboring glyph silhouettes."""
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
    "En": 3, "en": 2, "ns": 2, "so": 2, "or": 1,
    "oo": 1, "OO": 1, "oO": 1, "Oo": 1, ")(": 1, "..": 1, "::": 2,
    "••": 1, "··": 1, "●●": 1, "●•": 1, "•●": 1, "•·": 1, "·•": 1,
}

# Search for the widest clearance between contacts in these em intervals.
VALLEYS = {"En": ((.16, .26), (.46, .55)), "en": ((.17, .32),),
           "ns": ((.15, .26),), "so": ((.23, .36),)}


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
    """Roll a circle into each valley and fit its tangent arc as a native fillet."""
    gap = right - left
    near = np.flatnonzero(gap < gap.min() + 6)
    closest = near[len(near) // 2]
    anchor = np.array([right[closest] + 24, ys[closest]])
    inside = np.flatnonzero(gap <= 0)
    boundaries = (inside[-1], inside[0]) if len(inside) else (closest, closest)
    base = [np.tile([(left[i] + right[i]) / 2, ys[i]] if len(inside) else anchor, (4, 1))
            for i in boundaries]

    # A zero-area horizontal filament reaches into both strokes. When the
    # axis crosses the contact threshold it can gain thickness from both
    # sides without first extruding a one-sided spike into the white gap.
    mid = (left[closest] + right[closest]) / 2
    xs = np.linspace(min(left[closest] - 24, mid), max(right[closest] + 24, mid), 4)
    line = np.column_stack((xs, np.full(4, ys[closest])))
    flat = np.vstack((line, line[-1], line[::-1], line[0]))
    if not radius or len(ys) < 3:
        return flat
    # A thin neck can reach across a small positive gap. At its outer limit
    # shrink the radius continuously, so distant outlines stay independent.
    radius = min(radius, .36 * (ys[-1] - ys[0]))
    radius *= np.clip(1 - max(0, gap[closest]) / (.70 * radius), 0, 1)
    step = ys[1] - ys[0]
    half = int(radius / step)
    if half < 2:
        return flat

    # Offset the two facing outlines by the same disc. At the intersection
    # of the offsets its center is equidistant from both original strokes.
    offsets = np.arange(-half, half + 1)
    disc = np.sqrt(np.maximum(0, radius**2 - (offsets * step)**2))

    def windows(edge, outside):
        return np.lib.stride_tricks.sliding_window_view(
            np.pad(edge, 2 * half, constant_values=outside), len(disc))

    left_samples = windows(left, -np.inf) + disc
    right_samples = windows(right, np.inf) - disc
    left_offset, right_offset = left_samples.max(axis=1), right_samples.min(axis=1)
    meets = np.flatnonzero(left_offset >= right_offset)
    if len(meets) < 2:
        return flat
    curves = []
    fitted = 0
    for side, i, collapsed in zip((1, -1), (meets[-1], meets[0]), base):
        j = i + side
        if not 0 <= j < len(left_offset) or not np.isfinite(left_offset[j] + right_offset[j]):
            curves.append(collapsed)
            continue
        dl, dr = left_offset[i] - right_offset[i], right_offset[j] - left_offset[j]
        t = dl / max(dl + dr, 1e-8)
        center = np.array([(1 - t) * left_offset[i] + t * left_offset[j],
                           ys[0] + (i - half + t * side) * step])
        left_row = int(np.clip(i - half + offsets[np.argmax(left_samples[i])], 0, len(ys) - 1))
        right_row = int(np.clip(i - half + offsets[np.argmin(right_samples[i])], 0, len(ys) - 1))
        a, b = np.array([left[left_row], ys[left_row]]), np.array([right[right_row], ys[right_row]])
        # The lower arc of the upper disc and upper arc of the lower disc
        # form the hourglass. Two quadratics share the tangent at the waist.
        va, vb = a - center, b - center
        angle_a = np.arctan2(-side * va[1], -va[0])
        angle_b = np.arctan2(-side * vb[1], vb[0])
        angle_a, angle_b = np.clip([angle_a, angle_b], 0, np.pi / 2)
        depth = radius * np.tan((np.pi / 2 - np.array([angle_a, angle_b])) / 2)
        waist = center + [0, -side * radius]
        if a[0] >= b[0] or side * (waist[1] - anchor[1]) <= 0:
            curves.append(collapsed)
            continue
        curve = [a - [2, 0], waist - [depth[0], 0], waist + [depth[1], 0], b + [2, 0]]
        curves.append(curve if side > 0 else curve[::-1])
        fitted += 1
    if not fitted or (not len(inside) and fitted < 2):
        return flat
    left_anchor = [left[closest] - 24, ys[closest]]
    return np.vstack((curves[0], anchor, curves[1], left_anchor))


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
    # Keep the E arms and the two lobes of s independently compatible.
    if text in VALLEYS:
        cuts = []
        for low, high in VALLEYS[text]:
            zone = np.flatnonzero((ys[rows] >= low * font.face.upem) &
                                  (ys[rows] <= high * font.face.upem))
            if len(zone):
                cuts.append(zone[np.argmax((right - left)[rows[zone]])])
        bands = np.split(rows, cuts)
    elif count == 2 and len(bands) == 1:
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
                                           (0, 50, 100), (0, -50, -75, -90, -100), (0, 50, 75, 100)):
        loc = dict(wght=w, opsz=op, ROND=rnd, EXPO=expo, VISC=visc, FLAR=100, CHSL=100)
        # Sample the outlines at the mapped VISC coordinate used by the
        # join. At intermediate Exposure only part of that axis is reachable.
        limit = font.normalizeLocation({**loc, "VISC": 100}).get("VISC", 0)
        loc["VISC"] = min(100, visc / limit) if limit else 0
        shaper.set_variations(loc)
        coords = font.normalizeLocation(loc)
        # Store the fit at its mapped position, including the onset and widening of the neck.
        locations.append({tag: coords.get(tag, 0) for tag in ("wght", "opsz", "ROND", "EXPO")}
                         | {"VISC": visc / 100})
        profiles = {gid: edges(shaper, gid, ys) for gid in ids}
        for key, count in PAIRS.items():
            shape = pair_outline(shaper, key, count, profiles, ys, .12 * em * visc / 100)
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
        for lobe in base.reshape(-1, 10, 2):
            pen.moveTo(lobe[0])
            pen.qCurveTo(*lobe[1:4])
            pen.lineTo(lobe[4])
            pen.lineTo(lobe[5])
            pen.qCurveTo(*lobe[6:9])
            pen.lineTo(lobe[9])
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
