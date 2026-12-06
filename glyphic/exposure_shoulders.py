"""Fair the dark shoulder masters of the source h and u on their existing knots."""
import numpy as np


# Indices are in the compatible Allo source outlines. Each side lists the
# counter's spring point, a point on its straight wall, and the three quadratic
# controls in order from that wall to the crown. The u bowl turns upside down.
U = ((0, 5), 32, ((28, 27, (29, 30, 31)), (36, 37, (35, 34, 33))))
SHOULDERS = {
    "h": ((39, 44), 0, ((4, 5, (3, 2, 1)), (69, 68, (70, 71, 72)))),
    "u": U, "uogonek": U, "uhorn": U,
    "u.sups": ((0, 5), 31, ((28, 27, (29, 30)), (34, 35, (33, 32)))),
}


def fit_dark_shoulder(name, start, delta, flags):
    """Return a dark offset with smooth wall, crown, and crotch connections."""
    if name not in SHOULDERS:
        return delta
    (first, last), crown, sides = SHOULDERS[name]
    points = start + delta
    count = len(points)

    # In the source the trap's endpoints and controls coincide. Use an exact
    # subdivision of one quadratic to round this narrowing exterior notch.
    tip = points[first:last + 1].mean(axis=0)
    incoming = points[first - 1] - tip
    outgoing = points[(last + 1) % count] - tip
    a, b = np.linalg.norm(incoming), np.linalg.norm(outgoing)
    opening = incoming[1] * outgoing[0] - incoming[0] * outgoing[1]
    if min(a, b) > 2 and opening > .10 * a * b:
        spread = np.linalg.norm(delta, axis=1).max()
        reach = min(.54 * a, .85 * b, .43 * spread)
        left = tip + reach * incoming / a
        right = tip + reach * outgoing / b
        points[first], points[last] = left, right
        segments = last - first - 1
        t = ((np.arange(segments) + .5) / segments)[:, None]
        middle = (1 - t)**2 * left + 2 * t * (1 - t) * tip + t**2 * right
        points[first + 1:last] = middle - (left - 2 * tip + right) / (4 * segments**2)

    # As a counter closes, preserve its endpoints and reconstruct each arc
    # with a horizontal crown tangent and the incoming stem's tangent.
    left, right = sides[0][0], sides[1][0]
    width_ratio = (points[right, 0] - points[left, 0]) / (start[right, 0] - start[left, 0])
    strength = np.clip((.83 - width_ratio) / .43, 0, 1)
    top = points[crown]
    for side, wall, handles in sides:
        foot = points[side]
        tangent = foot - points[wall]
        if abs(tangent[1]) <= 1:
            continue
        corner = foot + tangent * ((top[1] - foot[1]) / tangent[1])
        corner[0] = np.clip(corner[0], min(foot[0], top[0]), max(foot[0], top[0]))
        center = foot + top - corner
        count_handles = len(handles)
        step = np.pi / (2 * count_handles)
        angles = step * (np.arange(count_handles) + .5)[:, None]
        arc = center + (np.cos(angles) * (foot - center) +
                        np.sin(angles) * (top - center)) / np.cos(step / 2)
        indices = list(handles)
        points[indices] += strength * (arc - points[indices])

    # A single quadratic handle may serve two neighboring joins. Solve the
    # collinearity constraints together, retaining the relative handle
    # lengths and moving on-curve knots less than their controls.
    constraints = []
    for i in np.flatnonzero(np.asarray(flags) & 1):
        if first <= i <= last:
            continue
        # The independent ogonek and horn drawings share the u bowl and wall.
        # Keep the attachment itself outside the smoothing constraints.
        if (name == "uogonek" and i >= 52) or (name == "uhorn" and 37 <= i <= 63):
            continue
        prev, following = (i - 1) % count, (i + 1) % count
        incoming = start[i] - start[prev]
        outgoing = start[following] - start[i]
        lengths = np.linalg.norm(incoming) * np.linalg.norm(outgoing)
        if lengths < 4 or incoming @ outgoing < .965 * lengths:
            continue
        a = np.linalg.norm(points[i] - points[prev])
        b = np.linalg.norm(points[following] - points[i])
        if min(a, b) < 1:
            continue
        row = np.zeros(count)
        row[[prev, i, following]] = [b / (a + b), -1, a / (a + b)]
        constraints.append(row)
    if constraints:
        matrix = np.array(constraints)
        mobility = np.where(np.asarray(flags) & 1, .3, 1)
        mobility[first:last + 1] = 0
        if name == "uhorn":
            mobility[36:65] = 0
        if name == "uogonek":
            mobility[52:] = 0
        change = np.linalg.lstsq(matrix * mobility, -(matrix @ points), rcond=1e-8)[0]
        points += change * mobility[:, None]
    return points - start
