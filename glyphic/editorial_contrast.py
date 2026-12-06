"""Draw the native Contrast axis in the compatible Allo outlines."""

from itertools import product

import numpy as np
from fontTools.varLib.iup import iup_delta
from fontTools.varLib.models import VariationModel, supportScalar

from exposure_geometry import CurveProbe
from profile_axes import POSITIVE, append_outline


def stem_caps(points, ends):
    """Find flat faces between two vertical stem sides in the sharp master."""
    caps = []
    first = 0
    for end in ends:
        ring = np.arange(first, end + 1)
        first = end + 1
        if np.ptp(points[ring, 1]) < 520:
            continue
        sides = points[ring, 1] - np.roll(points[ring, 1], 1)
        for start in np.flatnonzero(abs(sides) > 2):
            run = np.roll(ring, -start)
            y = points[run[0], 1]
            stop = np.flatnonzero(abs(points[run, 1] - y) > 2)
            if not len(stop) or stop[0] < 6:
                continue
            face = run[: stop[0]]
            left, right = points[face[[0, -1]], 0]
            before, after = points[run[[-1, stop[0]]]]
            if (
                not 95 <= abs(right - left) <= 265
                or max(abs(before[0] - left), abs(after[0] - right)) > 3
            ):
                continue
            if (before[1] - y) * (after[1] - y) <= 0 or min(
                abs(before[1] - y), abs(after[1] - y)
            ) < 38:
                continue
            caps.append((face, np.sign(before[1] - y), np.sign(right - left)))
    return caps


def bracket(caps, sharp, drawing, result):
    for face, inward, across in caps:
        # Compatible rounded masters already have a run of controls at each
        # corner. Use them for a concave bracket and a thin, flat serif lip.
        side0, side1 = sharp[face[[0, -1]], 0]
        width = abs(side1 - side0)
        reach = min(132, 64 + 0.28 * width)
        height = min(98, 50 + 0.18 * width)
        position = (sharp[face, 0] - side0) / (side1 - side0)
        x = sharp[face, 0] + across * (2 * position - 1) * reach
        y = sharp[face, 1].copy()
        for start, direction in ((True, -across), (False, across)):
            part = (
                np.flatnonzero(position < 0.012)
                if start
                else np.flatnonzero(position > 0.988)[::-1]
            )
            if len(part) < 3:
                continue
            t = np.linspace(0, 1, len(part))
            x[part] = (side0 if start else side1) + direction * reach * np.interp(
                t, [0, 0.28, 0.66, 1], [0, 0, 0.92, 1]
            )
            y[part] += inward * height * np.interp(t, [0, 0.28, 0.66, 1], [1, 0.23, 0.10, 0])
        # The x-height entry of a lowercase stem receives the angled nib.
        # Leave cap-height serifs level and give the entry a shorter right lip.
        if inward < 0 and 900 < sharp[face, 1].mean() < 1240:
            left_share = position if across < 0 else 1 - position
            y -= 42 * left_share
            x -= (1 - left_share) * (x - sharp[face, 0]) * 0.60
        result[face] = np.column_stack((x, y)) - drawing[face]


def add_editorial_contrast(font):
    # Evaluate just the source shape axes. Each drawing uses the optical
    # size and roundness of its own thin and heavy pen strokes.
    locations = [dict(wght=w, ROND=r, opsz=o) for w, r, o in product((-1, 0, 1), repeat=3)]
    model = VariationModel(locations)
    # Check crossings at the specimen's carved settings. In particular, the
    # inside shoulder of g and the diagonal junction of k have little room.
    proofs = []
    for weight, rounding in ((400, 33), (640, 33), (900, 100)):
        loc = dict(wght=weight, ROND=rounding, opsz=32, FLAR=100, CHSL=100)
        mapped = font.normalizeLocation(loc)
        point = {tag: mapped.get(tag, 0) for tag in ("wght", "ROND", "opsz")}
        proofs.append((font.getGlyphSet(location=loc), model.getMasterScalars(point)))
    for name in font.getGlyphOrder():
        glyph = font["glyf"][name]
        if glyph.numberOfContours <= 0 or name.startswith("_join."):
            continue
        coords, ctrl = font["glyf"]._getCoordinatesAndControls(name, font["hmtx"].metrics)
        base = np.asarray(coords, dtype=float)
        tuples = font["gvar"].variations[name]
        sources = []
        for v in tuples:
            if v.axes.keys() <= {"wght", "ROND", "opsz"}:
                delta = v.coordinates
                if None in delta:
                    delta = iup_delta(delta, coords, ctrl.endPts)
                sources.append((v.axes, np.asarray(delta)))
        if not sources:
            continue
        masters = {}
        for loc in locations:
            pts = base.copy()
            for support, delta in sources:
                scale = supportScalar(loc, support)
                if scale:
                    pts += scale * delta
            masters[tuple(loc.values())] = pts
        sharp = masters[0, -1, 0][:-4]
        caps = stem_caps(sharp, glyph.endPtsOfContours)
        # Keep detached dots and small marks in their original proportions.
        active = np.ones((len(sharp), 1))
        first = 0
        for end in glyph.endPtsOfContours:
            if np.ptp(sharp[first : end + 1], axis=0).max() < 370:
                active[first : end + 1] = 0
            first = end + 1
        deltas = []
        for w, r, o in masters:
            d = masters[w, r, o]
            thin = masters[-1, r, o] - d
            heavy = masters[1, r, o] - d
            # Recenter weight masters in the original advance before mixing
            # their strokes. Pen stress leans slightly through a round bowl.
            for change in (thin, heavy):
                change[:-4, 0] -= (change[-3, 0] + change[-4, 0]) / 2
            stress = 0 if name in {"H", "I", "E", "F", "T", "plus", "equal", "minus"} else 0.10
            fine = thin[:-4, 1] + stress * thin[:-4, 0]
            shift = np.column_stack((0.13 * fine + 0.17 * heavy[:-4, 0], 0.94 * fine))
            shift *= active
            bracket(caps, masters[w, -1, o][:-4], d[:-4], shift)
            if w == -1:
                for face, _, _ in caps:
                    # Follow the thickening of an otherwise hairline stem
                    # through its bracket so the stem never pinches shut.
                    shift[face, 0] += 0.17 * heavy[face, 0]
            # The r's shoulder turns into a small droplet. Keep its narrow
            # neck where the arch springs from the stem.
            if name == "r":
                # These compatible points run clockwise around the arm's
                # existing terminal, from its upper tangent to its return.
                tip = slice(28, 49)
                radius = 72 + 18 * w
                center = d[tip].max(axis=0) - [radius, radius]
                angles = np.radians(np.linspace(130, -142, 21))
                arc = center + radius * np.column_stack((np.cos(angles), np.sin(angles)))
                shift[tip] = arc - d[tip]
                shift[27] = arc[0] - [radius * 0.8, radius * 0.55] - d[27]
                shift[49] = arc[-1] + [-radius * 0.65, radius * 0.40] - d[49]
            if name == "dotaccentcomb":
                # Four pairs of quadratic controls describe a circular dot.
                # The repeated cardinal points close Allo's straight sides.
                center = (d[:-4].min(axis=0) + d[:-4].max(axis=0)) / 2
                radius = np.ptp(d[:-4], axis=0).min() / 2
                k = np.sqrt(2) - 1
                quarter = np.array([(1, 0), (1, -k), (k, -1), (0, -1)])
                rotation = np.array([[0, -1], [1, 0]])
                ring = np.vstack([quarter @ np.linalg.matrix_power(rotation, i) for i in range(4)])
                shift = center + radius * ring - d[:-4]
            deltas.append(np.rint(shift))
        probe = CurveProbe(glyph.flags, glyph.endPtsOfContours)
        scale = 1.0
        for glyphs, scalars in proofs:
            drawing = np.asarray(glyphs[name]._getGlyphInstance().coordinates)
            shift = np.einsum("i,ijk->jk", scalars, deltas)
            limit = probe.crossings(drawing)
            while scale > 0 and probe.crossings(drawing + scale * shift) > limit:
                scale = round(scale - 0.1, 1)
        for support, delta in zip(
            model.supports, model.getDeltas([np.rint(d * scale) for d in deltas])
        ):
            append_outline(tuples, {"CTST": POSITIVE, **support}, delta)


def pack_balance_knots(font):
    """Use a linear end ramp and a midpoint correction for dense gvar headers."""
    tags = [axis.axisTag for axis in font["fvar"].axes]
    for variations in font["gvar"].variations.values():
        if sum(4 + len(v.compileIntermediateCoord(tags) or b"") for v in variations) < 63000:
            continue
        # Both coordinate systems interpolate through the same endpoints.
        # Rebase only regions that carry balance away from its neutral 50.
        for axis in ("CBAL", "TRAP"):
            by_region = {tuple(sorted(v.axes.items())): v for v in variations}
            for v in variations[:]:
                if "CBAL" not in v.axes:
                    continue
                end = v.axes.get(axis)
                if end not in ((0.5, 1, 1), (-1, -1, -0.5)):
                    continue
                if any(
                    (lo, hi) != (min(peak, 0), max(peak, 0))
                    for tag, (lo, peak, hi) in v.axes.items()
                    if tag != axis and not (axis == "CBAL" and tag == "TRAP")
                ):
                    continue
                sign = end[1]
                middle = (0, 0.5, 1) if sign > 0 else (-1, -0.5, 0)
                broad = (0, 1, 1) if sign > 0 else (-1, -1, 0)
                region = {**v.axes, axis: middle}
                correction = by_region.get(tuple(sorted(region.items())))
                if correction is None or None in v.coordinates or None in correction.coordinates:
                    continue
                delta = np.asarray(correction.coordinates) - 0.5 * np.asarray(v.coordinates)
                correction.coordinates = list(map(tuple, delta.tolist()))
                v.axes = {**v.axes, axis: broad}
        # Quantize the resulting drawing at each design knot. Rounding each
        # coefficient independently would accumulate errors from lower-order
        # regions at the extreme physical masters.
        errors = []
        dense = (v for v in variations if "CBAL" in v.axes and None not in v.coordinates)
        for v in sorted(
            dense, key=lambda v: (len(v.axes), -sum(abs(s[1]) for s in v.axes.values()))
        ):
            location = {axis: peak for axis, (_, peak, _) in v.axes.items()}
            ideal = np.asarray(v.coordinates)
            target = ideal.astype(float)
            for region, error in errors:
                scalar = supportScalar(location, region)
                if scalar:
                    target -= scalar * error
            rounded = np.rint(target).astype(int)
            if np.any(rounded != ideal):
                errors.append((v.axes, rounded - ideal))
            v.coordinates = list(map(tuple, rounded.tolist()))
