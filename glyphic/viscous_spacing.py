"""Variable kerning from the clearance and facing length of exposed glyph pairs."""
from io import BytesIO
from itertools import product
from unicodedata import category, normalize

import freetype
import numpy as np
from fontTools.otlLib.builder import buildLookup, buildPairPosClassesSubtable, buildValue
from fontTools.varLib.builder import buildVarData, buildVarDevTable, buildVarRegion
from fontTools.varLib.models import VariationModel

from spacing import PPEM, ink_edges, kern_matrix


def pair_pressure(face, ids, settings, kern):
    axes = face.get_variation_info().axes
    left, right = ink_edges(face, ids, tuple(settings.get(a.tag, a.default) for a in axes))
    # Sample horizontal slices in ems, including existing kerning. Glyphs
    # with disjoint vertical spans never enter the contact band.
    left, right = left[::2] / PPEM, right[::2] / PPEM
    gap = np.full(kern.shape, np.inf, np.float32)
    for l, r in zip(left, right):
        np.minimum(gap, r[:, None] + l, out=gap)
    facing = np.zeros_like(gap)
    for l, r in zip(left, right):
        facing += (r[:, None] + l < gap + .028)
    breadth = np.minimum(1, facing * (2 / PPEM) / .22)
    gap += kern / face.units_per_EM
    # Two tips can nest slightly. Broad facing strokes need more of their
    # join relieved. Out of reach, the outlines exert no pull on the pair.
    error = gap + .018 * (1 - breadth)
    reach = np.clip(1 - np.maximum(gap, 0) / .13, 0, 1)
    pull = np.minimum(.024, .48 * np.maximum(error, 0)) * reach
    relief = np.minimum(.045, .48 * np.maximum(-error, 0)) * (.35 + .65 * breadth)
    return (np.rint((relief - pull) * face.units_per_EM / 4) * 4).astype(np.int16)


def tune_viscous_pairs(font):
    cmap = font.getBestCmap()
    mapped = {n for c, n in cmap.items() if category(chr(c))[0] in "LNPS"}
    protected = {"tf", "numr", "dnom", "sups", "subs"}
    names = [n for n in font.getGlyphOrder()
             if (n in mapped or n.split(".")[0] in mapped)
             and not protected.intersection(n.split(".")[1:])
             and font["hmtx"][n][0] and font["glyf"][n].numberOfContours]
    # A close E/e terminal can touch the upright of n while the rest of the
    # pair stays open. Relieving this local contact breaks the middle join.
    base_letters = {name: normalize("NFD", chr(cp))[0] for cp, name in cmap.items()}
    letters = [base_letters.get(name.split(".")[0]) for name in names]
    en_pairs = np.ix_([i for i, ch in enumerate(letters) if ch in ("E", "e")],
                      [i for i, ch in enumerate(letters) if ch == "n"])
    ids = [font.getGlyphID(n) for n in names]
    data = BytesIO()
    font.save(data)
    face = freetype.Face(BytesIO(data.getvalue()))
    face.set_pixel_sizes(0, PPEM)
    layout = font["GPOS"].table
    feature = next(r.Feature for r in layout.FeatureList.FeatureRecord if r.FeatureTag == "kern")
    existing = [layout.LookupList.Lookup[i] for i in feature.LookupListIndex]
    locations, masters = [], []
    for weight, optical in product((100, 400, 900), (9, 14, 32)):
        samples = []
        for exposure in (-100, -65):
            settings = dict(wght=weight, opsz=optical, EXPO=exposure, VISC=100, FLAR=100, CHSL=100)
            normalized = font.normalizeLocation(settings)
            kern = kern_matrix(font, names, normalized, existing)
            pressure = pair_pressure(face, ids, settings, kern)
            pressure[en_pairs] = np.minimum(pressure[en_pairs], 0)
            samples.append(pressure)
        locations.append({tag: normalized.get(tag, 0) for tag in ("wght", "opsz")})
        masters.append(samples)
    model = VariationModel(locations)
    # VISC is already gated on dark EXPO by avar. The second sample lets
    # an almost-touching pair attract before deeper exposure crowds it.
    peak = font.normalizeLocation({"EXPO": -65})["EXPO"]
    visc = {"VISC": (0, 1, 1)}
    regions, deltas = [], []
    for extra, values in (({}, [a for a, b in masters]),
                          ({"EXPO": (-1, peak, 0)}, [b - a for a, b in masters])):
        regions.extend({**r, **visc, **extra} for r in model.supports)
        deltas.extend(model.getDeltas(values))
    vectors, inverse = np.unique(np.stack(deltas, axis=-1).reshape(-1, len(regions)),
                                 axis=0, return_inverse=True)
    matrix = inverse.reshape(len(names), len(names))
    store = font["GDEF"].table.VarStore
    tags = [a.axisTag for a in font["fvar"].axes]
    region_list = store.VarRegionList
    indices = list(range(len(region_list.Region), len(region_list.Region) + len(regions)))
    region_list.Region.extend(buildVarRegion(r, tags) for r in regions)
    region_list.RegionCount = len(region_list.Region)
    records = []
    for start in range(0, len(vectors), 32768):
        chunk = vectors[start:start + 32768]
        outer = len(store.VarData)
        store.VarData.append(buildVarData(indices, chunk.tolist()))
        for i, vector in enumerate(chunk):
            records.append(buildValue(dict(XAdvDevice=buildVarDevTable((outer << 16) | i)))
                           if vector.any() else None)
    store.VarDataCount = len(store.VarData)

    def classes(mapping):
        return [tuple(n for n, j in zip(names, mapping) if j == i) for i in range(mapping.max() + 1)]

    # Accents and alternates that measured alike can share a class. A
    # coverage chunk keeps the subtable's internal offsets within 16 bits.
    rows, row_ids = np.unique(matrix, axis=0, return_inverse=True)
    cols, col_ids = np.unique(rows.T, axis=0, return_inverse=True)
    left, right = classes(row_ids), classes(col_ids)
    glyph_map = font.getReverseGlyphMap()
    subtables = []
    for start in range(0, len(left), 4):
        pairs = {(left[i], r): (records[cols[j, i]], None)
                 for i in range(start, min(start + 4, len(left)))
                 for j, r in enumerate(right) if records[cols[j, i]] is not None}
        if pairs:
            subtables.append(buildPairPosClassesSubtable(pairs, glyph_map))
    feature.LookupListIndex.append(len(layout.LookupList.Lookup))
    feature.LookupCount += 1
    layout.LookupList.Lookup.append(buildLookup(subtables, flags=8, table="GPOS", extension=True))
    layout.LookupList.LookupCount += 1
    print(f"Viscosity measured {len(names):,} glyphs and {matrix.size:,} ordered pairs.", flush=True)
