"""Refine terminal shapes and carry straight cuts through the source masters."""

import numpy as np
from fontTools.varLib.iup import iup_delta
from profile_axes import POSITIVE, append_outline

# Two free ends on each s; the raised s has its own drawing. The numbers use
# one cut where the lower bowl or hook returns toward the white space.
CLEAN_CUTS = {
    "s": ((8, 19), (41, 54)),
    "S": ((8, 20), (43, 57)),
    "s.sups": ((7, 17), (36, 46)),
    "five": ((9, 23),),
    "six": ((19, 32),),
    "nine": ((10, 23),),
    "five.sups": ((7, 18),),
    "six.sups": ((15, 27),),
    "nine.sups": ((7, 18),),
}

# The displacement is confined to the pieces replaced by the drawn terminals.
# In g only the carved upright entry intrudes into the bowl.
REPLACED_TERMINALS = {
    "five": slice(8, 25),
    "six": slice(18, 34),
    "nine": slice(9, 25),
    "five.sups": slice(6, 20),
    "six.sups": slice(14, 29),
    "nine.sups": slice(6, 20),
    "g": slice(48, 73),
}

# Maintain exact geometric tips and junctions in these symbols while Exposure
# controls their weight. Their sharp geometry carries their meaning at text size.
STRUCTURAL_MARKS = {
    "bar",
    "brokenbar",
    "dagger",
    "daggerdbl",
    "exclam",
    "exclamdown",
    "numbersign",
    "yen",
    "northEastArrow",
    "northWestArrow",
    "southEastArrow",
    "southWestArrow",
}


def rounded_aperture(name, target):
    """Draw a curved pen terminal into the open bowl using the existing points."""
    start, stop, reach, depth = {
        "G": (19, 33, 1.0, 0.66),
        "C": (18, 31, 0.87, 0.42),
        "c": (18, 32, 0.91, 0.43),
    }[name]
    outer, inner = target[[start, stop]]
    width = np.clip(outer[0] - inner[0], 95, 235)
    # The upper-right bowl wall reaches farther right before descending
    # into the terminal. The inside turns back into the aperture sooner.
    radius_x = width * 0.50 * reach
    radius_y = max(31, width * depth)
    center = (outer + inner) * 0.5 + [width * 0.11, radius_y * 0.27]
    angles = np.linspace(0.10, -np.pi - 0.12, stop - start + 1)
    target[start : stop + 1] = center + np.column_stack(
        (radius_x * np.cos(angles), radius_y * np.sin(angles))
    )
    target[start - 1] = target[start] + [-radius_x * 0.14, radius_y * 1.46]
    target[stop + 1] = target[stop] + [-radius_x * 0.39, radius_y * 1.19]
    if name == "G":
        # Broaden the shoulder into the cap, leaving the crown and the
        # opening above the crossbar in their original positions.
        target[start - 2, 0] += width * 0.25
        # Give the inside end of the bar a short rounded pen finish.
        bottom, top = target[[50, 62]]
        x = target[50:63, 0].min()
        radius = max(11, (top[1] - bottom[1]) / 2)
        theta = np.linspace(-np.pi / 2, -3 * np.pi / 2, 13)
        target[50:63] = [x + 31, (top[1] + bottom[1]) / 2] + np.column_stack(
            (31 * np.cos(theta), radius * np.sin(theta))
        )
    else:
        first = 48 if name == "c" else 47
        last = len(target) - 1
        face = np.r_[np.arange(first, last + 1), 0]
        inner, outer = target[face[[0, -1]]]
        width = np.clip(outer[0] - inner[0], 95, 205)
        radius_x, radius_y = width * 0.50, width * 0.33
        center = (outer + inner) * 0.5 + [width * 0.06, -radius_y * 0.12]
        theta = np.linspace(np.pi + 0.08, -0.08, len(face))
        target[face] = center + np.column_stack(
            (radius_x * np.cos(theta), radius_y * np.sin(theta))
        )
        target[first - 1] = target[first] + [-radius_x * 0.39, -radius_y * 1.17]
        target[1] = target[0] + [-radius_x * 0.24, -radius_y * 1.5]


def angled_serifs(name, target):
    """Bracket the diagonal strokes into thin horizontal plate serifs."""
    if name == "A":
        faces = (np.r_[43:52, :5], np.arange(21, 35))
        # The source apex is flat and broad. At high Contrast give it a
        # narrower crown while the counter and cap height remain legible.
        center = target[5:21, 0].mean()
        target[5:21, 0] = center + 0.40 * (target[5:21, 0] - center)
    else:
        faces = (np.r_[65:73, :5], np.arange(9, 22), np.arange(28, 42), np.arange(46, 59))
        for points, anchors in ((faces[0], (4, 65)), (faces[2], (28, 41))):
            center = target[list(anchors), 0].mean()
            target[points, 0] = center + 0.61 * (target[points, 0] - center)

    for face in faces:
        x0, x1 = target[face[[0, -1]], 0]
        across = np.sign(x1 - x0)
        reach = min(115, abs(x1 - x0) * 0.27 + 33)
        y = 1490 if target[face, 1].mean() > 900 else 0
        inward = -1 if y else 1
        length = len(target) if name == "X" else 52
        before, after = target[(face[0] - 1) % length], target[(face[-1] + 1) % length]

        def bracket(x, neighbor, outside):
            rise = neighbor[1] - y
            slope = (neighbor[0] - x) / rise if abs(rise) > 160 else 0
            depth = max(25, min(98, abs(rise) * 0.32))
            tip = x + outside * reach
            return [
                (x + slope * depth * inward, y + depth * inward),
                (x + slope * 18 * inward, y + 18 * inward),
                (tip, y + inward * min(15, depth * 0.18)),
                (tip, y),
            ]

        first = bracket(x0, before, -across)
        last = bracket(x1, after, across)
        between = np.linspace(first[-1], last[-1], len(face) - 6)[1:-1]
        target[face] = np.vstack((first, between, last[::-1]))


def capital_finishes(name, target):
    if name in {"A", "X"}:
        angled_serifs(name, target)
    elif name == "Z":
        # The opposing horizontal bars end in matching tapered beaks.
        for start, direction in ((25, -1), (63, 1)):
            face = target[start : start + 13]
            bottom, top = face[[0, -1]]
            tip = face[:, 0].max() if direction > 0 else face[:, 0].min()
            y_span = abs(top[1] - bottom[1])
            rise = np.sign(top[1] - bottom[1])
            lean = min(35, y_span * 0.32)
            a = (tip - direction * lean, bottom[1])
            b = (tip, top[1] + rise * 16)
            face[:] = np.linspace(a, b, len(face))
    elif name == "Q":
        # Set the inward end lower in the bowl and extend the free tail.
        # Preserve the diagonal connection through the ring.
        target[39:52, 1] -= 18
        target[24:37, 1] -= 28 * np.sin(np.linspace(0, np.pi, 13))


def align_join(name, target):
    """Keep duplicated points at curved joins on one side of the ink."""
    if name == "afii10038":
        for left, right in ((48, 49), (50, 51), (63, 64), (65, 66)):
            target[[left, right]] = target[[left, right]].mean(axis=0)
    elif name in {"Zhe-cy", "zhecyrillic"}:
        right = (60, 61) if name == "Zhe-cy" else (58, 59)
        for indices, direction in (((7, 8), 1), (right, -1)):
            center = target[list(indices)].mean(axis=0)
            target[list(indices)] = center + [[0, -4 * direction], [0, 4 * direction]]


def eye_crossbar(target):
    # Connect the rounded edge of the bowl straight into the crossbar.
    upper, lower = target[[17, 20]]
    x = max(upper[0], lower[0])
    radius = np.clip(abs(upper[1] - lower[1]) * 0.45, 8, 24)
    target[17:21] = [(x - radius, upper[1]), (x, upper[1]), (x, lower[1]), (x - radius, lower[1])]


def cut_faces(name, points):
    result = points.astype(float)
    for start, stop in CLEAN_CUTS[name]:
        result[start : stop + 1] = np.linspace(points[start], points[stop], stop - start + 1)
    return result


def retain_clean_faces(name, base, ends, variations, source_count):
    """Project the actual source variations onto each high-Contrast face.

    Interpolating a straight cut at a few coarse masters leaves out the
    source's interior supports. Carry the correction on those exact supports
    so an intermediate size or roundness cannot bring the old face back.
    """
    origin = np.asarray(base[:-4])
    deltas = {(): cut_faces(name, origin) - origin}

    def add(axes, delta):
        region = tuple(sorted(axes.items()))
        if region in deltas:
            deltas[region] += delta
        else:
            deltas[region] = delta.copy()

    for variation in variations[:source_count]:
        if not variation.axes.keys() <= {"opsz", "wght", "ROND"}:
            continue
        coords = variation.coordinates
        if None in coords:
            coords = iup_delta(coords, base, ends)
        delta = np.asarray(coords[:-4])
        add(variation.axes, cut_faces(name, delta) - delta)
    for variation in variations[source_count:]:
        axes = {tag: limits for tag, limits in variation.axes.items() if tag != "CTST"}
        add(axes, cut_faces(name, np.asarray(variation.coordinates[:-4])))
    del variations[source_count:]

    # Combine corrections with matching support before quantizing the
    # TrueType deltas to whole font units.
    for region, delta in deltas.items():
        append_outline(variations, {**dict(region), "CTST": POSITIVE}, delta)
