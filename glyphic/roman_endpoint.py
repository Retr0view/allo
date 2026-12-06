"""Fit an upright serif drawing to the original font's layout cells."""

from array import array
from copy import copy
from itertools import product
from pathlib import Path
from unicodedata import category

import numpy as np
from fontTools.otlLib.builder import buildLookup, buildSingleSubstSubtable
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib.featureVars import addFeatureVariationsRaw
from fontTools.varLib.models import VariationModel
from profile_axes import BURN_OUT, append_outline

ROMAN_START = 0.90
ROMAN_SOURCE = Path(__file__).with_name("roman") / "SourceSerif4.ttf"
FIGURES = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
LIGATURES = {f"f_{letter}": 0xFB00 + index for index, letter in enumerate(("f", "i", "l"))}


def roman_names(font, source):
    cmap = source.getBestCmap()
    names = {
        name: cmap[cp]
        for cp, name in font.getBestCmap().items()
        if cp in cmap and category(chr(cp))[0] in "LNPS" and category(chr(cp)) != "Co"
    }
    for i, figure in enumerate(FIGURES):
        if ord(str(i)) not in cmap:
            continue
        for suffix in (".tf", ".foot", ".foot.tf"):
            name = figure + suffix
            if name in font["glyf"]:
                names[name] = cmap[ord(str(i))]
        for suffix, codepoint in ((".sups", "⁰¹²³⁴⁵⁶⁷⁸⁹"), (".subs", "₀₁₂₃₄₅₆₇₈₉")):
            name = figure + suffix
            if name in font["glyf"] and ord(codepoint[i]) in cmap:
                names[name] = cmap[ord(codepoint[i])]
    for name, cp in LIGATURES.items():
        if cp in cmap and name in font["glyf"]:
            names[name] = cmap[cp]
    for name in ("fi", "fl", "f_f_i", "f_f_l"):
        cp = {"fi": 0xFB01, "fl": 0xFB02, "f_f_i": 0xFB03, "f_f_l": 0xFB04}[name]
        if cp in cmap and name in font["glyf"]:
            names[name] = cmap[cp]
    return names


def fitted_outline(glyphs, name, scale, cell, proportions):
    recording = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(recording)
    pen = TTGlyphPen(None)
    recording.replay(pen)
    glyph = pen.glyph(dropImpliedOnCurves=False)
    if glyph.numberOfContours == 0:
        return glyph

    points = np.asarray(glyph.coordinates, dtype=float)
    width = np.ptp(points[:, 0]) * scale
    # Keep side bearings from collapsing when the wider serif drawing is
    # fitted to a narrow glyph such as i or a tabular figure.
    fit = min(1.0, max(cell - 100, cell * 0.78) / max(1.0, width))
    points[:, 0] = (points[:, 0] - (points[:, 0].min() + points[:, 0].max()) / 2) * scale * fit
    points[:, 0] += cell / 2
    # Match the parent font's x-height and cap height independently.
    y = points[:, 1].copy()
    x_height, cap_height, body_scale, ascender_scale = proportions
    points[:, 1] = y * body_scale + np.maximum(0, y - x_height) * (ascender_scale - body_scale)
    points[:, 1] += np.maximum(0, y - cap_height) * (scale - ascender_scale)
    if name == "G":
        # Round the drop at the aperture, keeping the outer shoulder and
        # inner return tangent to the new end of the stroke.
        outer, inner = points[15:17]
        radius = min(66, abs(outer[0] - inner[0]) * 0.45)
        stem, return_stem = points[14], points[17]
        tip = [
            outer + (stem - outer) * radius / max(1, np.linalg.norm(stem - outer)),
            outer,
            (outer + inner) / 2,
            inner,
            inner + (return_stem - inner) * radius / max(1, np.linalg.norm(return_stem - inner)),
        ]
        points = np.vstack((points[:15], tip, points[17:]))
        glyph.flags[15:17] = array("B", [1, 0, 1, 0, 1])
        glyph.endPtsOfContours = [index + 3 for index in glyph.endPtsOfContours]
    glyph.coordinates = GlyphCoordinates(np.floor(points + 0.5).astype(int).tolist())
    return glyph


def add_roman_endpoint(font):
    with TTFont(ROMAN_SOURCE) as serif:
        targets = add_roman_outlines(font, serif)
        copyright_notice = serif["name"].getDebugName(0)
    # This name comes from the actual source shipped alongside the build.
    # Preserve the parent font's copyright lines as well.
    for record in font["name"].names:
        if record.nameID == 0:
            original = record.toUnicode()
            record.string = f"{original}\n{copyright_notice}"
    add_roman_layout(font, targets)
    gsub = font["GSUB"].table
    lookups = gsub.LookupList.Lookup
    index = len(lookups)
    # Append rather than renumbering existing FeatureVariations lookups.
    lookups.append(buildLookup([buildSingleSubstSubtable(targets)], table="GSUB"))
    gsub.LookupList.LookupCount = len(lookups)
    addFeatureVariationsRaw(font, gsub, [({"CTST": (ROMAN_START, 1)}, [index])], "rvrn")


def add_roman_outlines(font, serif):
    weights = {100: 235, 400: 435, 580: 540, 640: 575, 900: 795}
    optical_sizes = {9: 15, 14: 21, 32: 32}
    locations = []
    for weight, size in product(weights, optical_sizes):
        optical = optical_sizes[size]
        loc = dict(wght=weight, opsz=size)
        entry = serif.getGlyphSet(location=dict(wght=weights[weight], opsz=optical + 10))
        end = serif.getGlyphSet(location=dict(wght=weights[weight], opsz=optical))
        locations.append((loc, entry, end))
    model = VariationModel([font.normalizeLocation(loc) for loc, _, _ in locations])
    source_scale = font["OS/2"].sCapHeight / serif["OS/2"].sCapHeight
    x_height = serif["OS/2"].sxHeight
    cap_height = serif["OS/2"].sCapHeight
    local_x = font["OS/2"].sxHeight
    local_cap = font["OS/2"].sCapHeight
    proportions = (
        x_height,
        cap_height,
        local_x / x_height,
        (local_cap - local_x) / (cap_height - x_height),
    )
    local_masters = [font.getGlyphSet(location=loc) for loc, _, _ in locations]

    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    advances = font["HVAR"].table.AdvWidthMap.mapping
    order = font.getGlyphOrder()[:]
    targets = {}
    for name, shape in roman_names(font, serif).items():
        drawings, endpoints = [], []
        for (_, entry, end), local in zip(locations, local_masters):
            cell = local[name].width
            drawings.append(fitted_outline(entry, shape, source_scale, cell, proportions))
            endpoints.append(fitted_outline(end, shape, source_scale, cell, proportions))
        base = drawings[model.reverseMapping[0]]
        if base.numberOfContours <= 0 or any(
            g.numberOfContours != base.numberOfContours
            or g.endPtsOfContours != base.endPtsOfContours
            or len(g.coordinates) != len(base.coordinates)
            for g in drawings + endpoints
        ):
            continue
        new_name = name + ".roman"
        glyf[new_name] = base
        base.recalcBounds(glyf)
        metrics[new_name] = (metrics[name][0], base.xMin)
        advances[new_name] = advances[name]
        deltas = model.getDeltas(
            [np.asarray(drawing.coordinates, dtype=float) for drawing in drawings]
        )
        variations = font["gvar"].variations[new_name] = []
        for support, delta in zip(model.supports[1:], deltas[1:]):
            append_outline(variations, support, delta)
        # The serif drawing starts a little sharper and fills out its
        # brackets through the remaining part of the dial.
        delta_to_end = [
            np.asarray(end.coordinates, dtype=float) - np.asarray(entry.coordinates)
            for entry, end in zip(drawings, endpoints)
        ]
        for support, delta in zip(model.supports, model.getDeltas(delta_to_end)):
            append_outline(variations, {"CTST": (ROMAN_START, 1, 1), **support}, delta)
        # Exposure 100 clears the raw glyph as well as deactivating the
        # serif substitution. Use one collapse point for every contour.
        anchor = np.rint(np.asarray(base.coordinates).mean(axis=0))
        append_outline(variations, {"EXPO": BURN_OUT}, anchor - np.asarray(base.coordinates))
        for support, delta in zip(model.supports[1:], deltas[1:]):
            append_outline(variations, {"EXPO": BURN_OUT, **support}, -np.floor(delta + 0.5))
        order.append(new_name)
        targets[name] = new_name
    font.setGlyphOrder(order)
    return targets


def add_roman_layout(font, targets):
    """Reuse the existing layout data for the serif drawing's glyph IDs."""
    reverse = font.getReverseGlyphMap()
    gdef = font["GDEF"].table

    def extend_classes(table):
        if table is not None:
            table.classDefs.update(
                {
                    alt: table.classDefs[base]
                    for base, alt in targets.items()
                    if base in table.classDefs
                }
            )

    extend_classes(gdef.GlyphClassDef)
    extend_classes(getattr(gdef, "MarkAttachClassDef", None))

    def add_coverage(table, records=None):
        rows = list(enumerate(table.glyphs))
        rows += [(index, targets[name]) for index, name in rows if name in targets]
        rows.sort(key=lambda row: reverse[row[1]])
        table.glyphs = [name for _, name in rows]
        if records is not None:
            records[:] = [records[index] for index, _ in rows]

    for lookup in font["GPOS"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            kind = lookup.LookupType
            if kind == 9:
                kind, sub = sub.ExtensionLookupType, sub.ExtSubTable
            if kind == 2 and sub.Format == 1:
                for pair_set in sub.PairSet:
                    extra = []
                    for pair in pair_set.PairValueRecord:
                        if pair.SecondGlyph in targets:
                            alt = copy(pair)
                            alt.SecondGlyph = targets[pair.SecondGlyph]
                            extra.append(alt)
                    pair_set.PairValueRecord.extend(extra)
                    pair_set.PairValueRecord.sort(key=lambda record: reverse[record.SecondGlyph])
                    pair_set.PairValueCount = len(pair_set.PairValueRecord)
                add_coverage(sub.Coverage, sub.PairSet)
                sub.PairSetCount = len(sub.PairSet)
            elif kind == 2 and sub.Format == 2:
                add_coverage(sub.Coverage)
                extend_classes(sub.ClassDef1)
                extend_classes(sub.ClassDef2)
            elif kind == 4:
                add_coverage(sub.BaseCoverage, sub.BaseArray.BaseRecord)
                sub.BaseArray.BaseCount = len(sub.BaseArray.BaseRecord)
            elif kind == 5:
                add_coverage(sub.LigatureCoverage, sub.LigatureArray.LigatureAttach)
                sub.LigatureArray.LigatureCount = len(sub.LigatureArray.LigatureAttach)

    # rvrn runs before other GSUB features. Mirror single substitutions
    # (including tabular and super/subscript figures) and ligature sequences.
    for lookup in font["GSUB"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            if lookup.LookupType == 1:
                sub.mapping.update(
                    {targets[a]: targets.get(b, b) for a, b in sub.mapping.items() if a in targets}
                )
            elif lookup.LookupType == 6:
                if sub.Format == 2:
                    add_coverage(sub.Coverage)
                    for tag in ("BacktrackClassDef", "InputClassDef", "LookAheadClassDef"):
                        extend_classes(getattr(sub, tag, None))
                elif sub.Format == 3:
                    for tag in ("BacktrackCoverage", "InputCoverage", "LookAheadCoverage"):
                        for coverage in getattr(sub, tag, ()):
                            add_coverage(coverage)
            elif lookup.LookupType == 4:
                extra = {}
                for first, ligatures in sub.ligatures.items():
                    if first not in targets:
                        continue
                    for ligature in ligatures:
                        if ligature.LigGlyph not in targets or not all(
                            g in targets for g in ligature.Component
                        ):
                            continue
                        new_ligature = copy(ligature)
                        new_ligature.LigGlyph = targets[ligature.LigGlyph]
                        new_ligature.Component = [targets[g] for g in ligature.Component]
                        extra.setdefault(targets[first], []).append(new_ligature)
                sub.ligatures.update(extra)
