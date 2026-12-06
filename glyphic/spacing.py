"""Measure horizontal ink clearance and encode the adjustments as variable kerning."""
import ctypes
from io import BytesIO
from itertools import product

import freetype
import numpy as np
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphs, buildValue
from fontTools.varLib.builder import buildVarData, buildVarDevTable, buildVarRegion
from fontTools.varLib.models import VariationModel
from fontTools.varLib.varStore import VarStoreInstancer

PPEM = 192
# Four font units per step filters subpixel raster noise in the kerning data.
QUANTUM = 4


def ink_edges(face, ids, location):
    face.set_var_design_coords(location)
    profiles = []
    for gid in ids:
        face.load_glyph(gid, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        slot = face.glyph
        bitmap = slot.bitmap
        buf = ctypes.string_at(bitmap._FT_Bitmap.buffer, bitmap.rows * bitmap.pitch)
        ink = np.frombuffer(buf, np.uint8).reshape(bitmap.rows, bitmap.pitch)[:, :bitmap.width] >= 128
        if not ink.any():
            profiles.append((0, [], [], []))
            continue
        rows = np.flatnonzero(ink.any(axis=1))
        left = slot.bitmap_left + np.argmax(ink[rows], axis=1)
        right = slot.bitmap_left + bitmap.width - np.argmax(ink[rows, ::-1], axis=1)
        advance = slot.linearHoriAdvance / 65536
        profiles.append((slot.bitmap_top, rows, left, advance - right))
    # Positive distances are clear space; negative distances are overlapping
    # horizontal ink extents. A row absent from either glyph cannot constrain it.
    top = max(p[0] for p in profiles)
    bottom = min(p[0] - max(p[1]) for p in profiles if len(p[1]))
    shape = (top - bottom + 1, len(ids))
    left = np.full(shape, 10000, np.float32)
    right = left.copy()
    for i, (origin, rows, l, r) in enumerate(profiles):
        if len(rows):
            left[top - origin + rows, i] = l
            right[top - origin + rows, i] = r
    return left, right


def ink_gaps(face, ids, location):
    left, right = ink_edges(face, ids, location)
    gaps = np.full((len(ids), len(ids)), 10000, np.float32)
    for l, r in zip(left, right):
        np.minimum(gaps, r[:, None] + l, out=gaps)
    return gaps * face.units_per_EM / PPEM


def kern_matrix(font, names, location, lookups):
    """Apply Allo's existing horizontal PairPos lookups, first match per lookup."""
    index = {name: i for i, name in enumerate(names)}
    store = VarStoreInstancer(font['GDEF'].table.VarStore, font['fvar'].axes, location)
    def advance(record):
        value = record.Value1
        device = getattr(value, 'XAdvDevice', None)
        return getattr(value, 'XAdvance', 0) + (store[device.StartSize << 16 | device.EndSize] if device else 0)

    result = np.zeros((len(names), len(names)), np.float32)
    for lookup in lookups:
        adjustment = np.zeros_like(result)
        for extension in reversed(lookup.SubTable):
            sub = extension.ExtSubTable
            if sub.Format == 1:
                for first, pairs in zip(sub.Coverage.glyphs, sub.PairSet):
                    if first in index:
                        for rec in pairs.PairValueRecord:
                            if rec.SecondGlyph in index:
                                adjustment[index[first], index[rec.SecondGlyph]] = advance(rec)
            else:
                second = [sub.ClassDef2.classDefs.get(n, 0) for n in names]
                classes = np.array([[advance(rec) for rec in row.Class2Record] for row in sub.Class1Record])
                for first in sub.Coverage.glyphs:
                    if first in index:
                        adjustment[index[first]] = classes[sub.ClassDef1.classDefs.get(first, 0), second]
        result += adjustment
    return result


def tune_spacing(font):
    data = BytesIO()
    font.save(data)
    face = freetype.Face(BytesIO(data.getvalue()))
    face.set_pixel_sizes(0, PPEM)
    order = font.getGlyphOrder()
    classes = font['GDEF'].table.GlyphClassDef.classDefs
    ids = [i for i, n in enumerate(order) if i and classes.get(n) != 3 and
           font['glyf'][n].numberOfContours and font['hmtx'][n][0] > 0]
    names = [order[i] for i in ids]
    layout = font['GPOS'].table
    feature = next(f.Feature for f in layout.FeatureList.FeatureRecord if f.FeatureTag == 'kern')
    lookups = [layout.LookupList.Lookup[i] for i in feature.LookupListIndex]
    # Include accented composites built from the same lowercase body.
    bodies = []
    for name in names:
        glyph = font['glyf'][name]
        bodies.append(glyph.components[0].glyphName if glyph.isComposite() else name)
    bodies = np.array(bodies)
    around_s = ((bodies[:, None] == 'n') & (bodies == 's') |
                (bodies[:, None] == 's') & (bodies == 'o'))
    units = face.units_per_EM
    locations, masters = [], []
    for op, weight, rnd in product((9, 14, 32), (100, 400, 900), (0, 50, 100)):
        base = dict(opsz=op, wght=weight, ROND=rnd)
        kern = kern_matrix(font, names, font.normalizeLocation(base), lookups)
        for flare, cut in product((0, 100), repeat=2):
            gaps = ink_gaps(face, ids, (op, weight, rnd, flare, cut)) + kern
            if flare == cut == 0:
                neutral = gaps
            # Restore space lost to carving up to 0.045 em. Keep inherited
            # overlaps and already generous gaps. Limit individual corrections.
            opening = np.maximum(0, np.minimum(neutral, .045 * units) - gaps)
            change = np.where(neutral > 0, np.minimum(opening, .04 * units), 0)
            # Balance the open sides of s in "Ensor", preserving a .035 em floor.
            change[around_s] -= np.clip((gaps + change)[around_s] - .035 * units, 0, .025 * units)
            masters.append(np.rint(change / QUANTUM).astype(np.int8))
            locations.append(font.normalizeLocation(dict(base, FLAR=flare, CHSL=cut)))

    used = np.logical_or.reduce([m != 0 for m in masters])
    # Tabular figures must keep equal column widths at every axis location.
    tabular = [i for i, name in enumerate(names) if "tf" in name.split(".")[1:]]
    used[np.ix_(tabular, tabular)] = False
    pairs = np.argwhere(used)
    model = VariationModel(locations)
    deltas = model.getDeltas([m[used].astype(np.int16) * QUANTUM for m in masters])
    vectors, inverse = np.unique(np.array(deltas[1:]).T, axis=0, return_inverse=True)
    store = font['GDEF'].table.VarStore
    regions = store.VarRegionList
    tags = [a.axisTag for a in font['fvar'].axes]
    indices = []
    for support in model.supports[1:]:
        indices.append(len(regions.Region))
        regions.Region.append(buildVarRegion(support, tags))
    regions.RegionCount = len(regions.Region)
    outer = len(store.VarData)
    store.VarData.append(buildVarData(indices, vectors.tolist()))
    store.VarDataCount = len(store.VarData)

    subtables, chunk = [], {}
    glyph_map = font.getReverseGlyphMap()
    for k, (i, j) in enumerate(pairs):
        record = buildValue(dict(XAdvance=int(deltas[0][k]), XAdvDevice=buildVarDevTable(
            outer << 16 | int(inverse[k]))))
        chunk[names[i], names[j]] = record, None
        if len(chunk) >= 500 or k + 1 == len(pairs):
            subtables.extend(buildPairPosGlyphs(chunk, glyph_map))
            chunk = {}
    feature.LookupListIndex.append(len(layout.LookupList.Lookup))
    feature.LookupCount += 1
    layout.LookupList.Lookup.append(buildLookup(subtables, flags=8, table='GPOS', extension=True))
    layout.LookupList.LookupCount += 1
    print(f"Measured {len(ids)**2:,} pairs at {len(masters)} locations; tuned {len(pairs):,}.", flush=True)
