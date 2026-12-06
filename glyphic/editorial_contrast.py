"""Draw the native Contrast axis in the compatible Allo outlines."""

from itertools import product

import numpy as np
from fontTools.varLib.iup import iup_delta
from fontTools.varLib.models import VariationModel, supportScalar

from editorial_repairs import (
    CLEAN_CUTS,
    REPLACED_TERMINALS,
    STRUCTURAL_MARKS,
    align_join,
    capital_finishes,
    cut_faces,
    eye_crossbar,
    retain_clean_faces,
    rounded_aperture,
)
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
            if not len(stop) or stop[0] != 13:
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
            caps.append(
                (face, (run[-1], run[stop[0]]), np.sign(before[1] - y), np.sign(right - left))
            )
    return caps


def bracket(caps, sharp, drawing, result):
    target = drawing + result
    for face, neighbors, inward, across in caps:
        x0, x1 = target[face[[0, -1]], 0]
        width = abs(x1 - x0)
        reach = min(137, 40 + 0.24 * width)
        height = min(132, 71 + 0.21 * width)
        y = sharp[face, 1].mean()
        entry = inward < 0 and 900 < y < 1240
        # The x-height entry keeps its inner edge in line with the stem.
        # Its outer side receives a slanted, single-sided nib.
        y0, y1 = y, y
        reach0 = reach1 = reach
        if entry:
            if across > 0:
                y0 -= 48
                reach1 = 0
            else:
                y1 -= 48
                reach0 = 0
        lip0, lip1 = x0 - across * reach0, x1 + across * reach1

        # On each side the first handle follows the stem. The second runs
        # into the serif at its baseline tangent. The intermediate on-curve
        # between them is implied by TrueType.
        def side(x, lip, y, neighbor):
            # Leave room between the bracket and the next stem handle,
            # even on short turns and at maximum optical sizing.
            room = (target[neighbor, 1] - y) * inward
            depth = max(8, min(height, room - 20))
            lip_depth = min(18, depth * 0.18)
            return [
                (x, y + inward * depth),
                (x, y + inward * 0.22 * depth),
                (lip, y + inward * lip_depth),
                (lip, y),
            ]

        middle = np.linspace((lip0, y0), (lip1, y1), 7)[1:-1]
        target[face] = np.vstack(
            (side(x0, lip0, y0, neighbors[0]), middle, side(x1, lip1, y1, neighbors[1])[::-1])
        )
    result[:] = target - drawing


def draw_e_terminals(drawing, shift):
    target = drawing + shift
    for start, stop, lean in ((14, 26, 28), (39, 51, 9), (64, 76, -28)):
        # End the thin bars with a sloped face. Turn the corner on each
        # rail with one small radius, leaving the span of the bar intact.
        a, b = target[[start, stop]].copy()
        sign = np.sign(b[1] - a[1])
        r = min(12, abs(a[1] - b[1]) / 5)
        outer = max(a[0], b[0])
        # Top and bottom arms turn out on the exposed tips. The center
        # bar has a subtler slope to match the horizontal stroke.
        a[0], b[0] = outer - max(lean, 0), outer + min(lean, 0)
        arc_start = a + [0, r * sign]
        arc_end = b - [0, r * sign]
        target[start : stop + 1] = [
            a - [r, 0],
            a,
            arc_start,
            *np.linspace(arc_start, arc_end, 9)[1:-1],
            arc_end,
            b,
            b - [r, 0],
        ]
    for end, neighbor, inward in (([0, 1, 2, 3], 4, 1), ([11, 10, 9, 8], 7, -1)):
        x = target[neighbor, 0]
        y = target[end[0], 1]
        target[end] = [(x - 85, y), (x - 85, y), (x, y + inward * 24), (x, y + inward * 78)]
    shift[:] = target - drawing


def add_editorial_contrast(font):
    # Evaluate just the source shape axes. Each drawing uses the optical
    # size and roundness of its own thin and heavy pen strokes.
    locations = [dict(wght=w, ROND=r, opsz=o) for w, r, o in product((-1, 0, 1), repeat=3)]
    model = VariationModel(locations)
    # Check crossings through the new terminal and where it meets an ink trap.
    proofs = []
    for weight, rounding, traps in (
        (400, 33, 0),
        (640, 33, 0),
        (900, 100, 0),
        (640, 0, 100),
        (640, 100, 100),
    ):
        loc = dict(wght=weight, ROND=rounding, opsz=32, TRAP=traps)
        mapped = font.normalizeLocation(loc)
        point = {tag: mapped.get(tag, 0) for tag in ("wght", "ROND", "opsz")}
        proofs.append((font.getGlyphSet(location=loc), model.getMasterScalars(point)))
    for name in font.getGlyphOrder():
        glyph = font["glyf"][name]
        if glyph.numberOfContours <= 0 or name.startswith("_join.") or name in STRUCTURAL_MARKS:
            continue
        coords, ctrl = font["glyf"]._getCoordinatesAndControls(name, font["hmtx"].metrics)
        base = np.asarray(coords, dtype=float)
        tuples = font["gvar"].variations[name]
        source_count = len(tuples)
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
        trap_relief = []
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
            # Keep fine strokes printable at the text optical sizes.
            thinning = {-1: 0.68, 0: 0.80, 1: 0.94}[o]
            shift = np.column_stack((0.13 * fine + 0.17 * heavy[:-4, 0], thinning * fine))
            shift *= active
            bracket(caps, masters[w, -1, o][:-4], d[:-4], shift)
            if name == "E":
                draw_e_terminals(d[:-4], shift)
            target = d[:-4] + shift
            if name in CLEAN_CUTS:
                target = cut_faces(name, target)
            if name in {"G", "C", "c"}:
                rounded_aperture(name, target)
            if name in {"A", "X", "Z", "Q"}:
                capital_finishes(name, target)
            if name == "e":
                eye_crossbar(target)
            if name in {"Zhe-cy", "zhecyrillic"}:
                open_join = target.copy()
                align_join(name, target)
                trap_relief.append(open_join - target)
            else:
                align_join(name, target)
            shift = target - d[:-4]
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
            while scale > 0 and any(
                probe.crossings(drawing + fraction * scale * shift) > limit for fraction in (1, 0.5)
            ):
                scale = round(scale - 0.1, 1)
        for support, delta in zip(
            model.supports, model.getDeltas([np.rint(d * scale) for d in deltas])
        ):
            append_outline(tuples, {"CTST": POSITIVE, **support}, delta)

        # Open traps have their own tangents; blend back to those where
        # the narrow corner is fully opened by the Ink traps dial.
        if trap_relief:
            for support, delta in zip(model.supports, model.getDeltas(trap_relief)):
                append_outline(
                    tuples, {"CTST": POSITIVE, "TRAP": POSITIVE, **support}, scale * delta
                )

        if name in CLEAN_CUTS:
            retain_clean_faces(name, coords, ctrl.endPts, tuples, source_count)

        if caps or name in {"E", "A", "X", "Z", "r"} or name in REPLACED_TERMINALS:
            # At full Contrast the new terminal replaces the carved shape.
            # Remove its outline contribution while preserving pair spacing.
            for v in tuples[:source_count]:
                if not {"CHSL", "FLAR"}.intersection(v.axes):
                    continue
                change = v.coordinates
                if None in change:
                    change = iup_delta(change, coords, ctrl.endPts)
                change = np.asarray(change[:-4])
                if name in REPLACED_TERMINALS:
                    local = np.zeros_like(change)
                    part = REPLACED_TERMINALS[name]
                    local[part] = change[part]
                    change = local
                append_outline(tuples, {**v.axes, "CTST": POSITIVE}, -change)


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
