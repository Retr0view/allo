"""Stroke-specific counter treatments for compound and solid symbols."""
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from counter_exteriors import shift_chain


# Each chain is a run of quadratic turns between fixed on-curve anchors.
# In the enclosing marks, the inner edge of the frame belongs to the same
# balance endpoint as the enclosed letter's counter.
FRAME_TURNS = {
    'copyright': (((20, 25, 30, 35, 20), (65, 68, 72, 76, 79)),
                  ((0, 5, 10, 15, 0), (40, 44, 48, 52), (92, 40))),
    'registered': (((20, 24, 28, 32, 20), (87, 91, 95)),
                   ((0, 5, 10, 15, 0), (68, 71, 74))),
}
CURVED_SIGNS = {*FRAME_TURNS, 'heartBlackSuit', 'paragraph', 'section'}


def sign_curves(name, glyph):
    coords = glyph.coordinates
    inner, outer = (GlyphCoordinates.zeros(len(coords)) for _ in range(2))

    def shape(target, anchors, gain, limit):
        shift_chain(target, coords, glyph.flags, glyph.endPtsOfContours, anchors,
                    [gain] * (len(anchors) - 1), [limit] * (len(anchors) - 1))

    if name in FRAME_TURNS:
        wall = abs(coords[10][0] - coords[20][0])
        for target, chains in zip((inner, outer), FRAME_TURNS[name]):
            shape(target, chains[0], .32, .19 * wall)
            # The inset C and R have much tighter turns than the frame.
            for anchors in chains[1:]:
                shape(target, anchors, .15, .075 * wall)
    elif name == 'paragraph':
        # The pilcrow's bowl is solid. Move the two quadrants together
        # while the whitespace between the parallel verticals stays open.
        radius = abs(coords[12][0] - coords[16][0])
        shape(inner, (12, 16, 20), .29, .14 * radius)
        outer = inner.copy()
    elif name == 'heartBlackSuit':
        # Split the lobes at their shoulders. The inner route faces the
        # cleft, and the outer route follows the two sides down to the tip.
        lobe_width = abs(coords[9][0] - coords[3][0])
        shape(inner, (6, 9, 12), .32, .095 * lobe_width)
        for anchors in ((0, 3, 6), (12, 15, 18)):
            shape(outer, anchors, .26, .075 * lobe_width)
    else:
        # The existing middle eye of § handles the crossover. Add its two
        # open hooks at the same time so the sign reads as a single drawing.
        wall = min(abs(coords[49][1] - coords[70][1]), abs(coords[4][1] - coords[26][1]))
        for target, chains in ((inner, ((22, 26, 30, 33), (67, 70, 73, 76))),
                               (outer, ((0, 4, 8), (45, 49, 53)))):
            for anchors in chains:
                shape(target, anchors, .23, .21 * wall)
    return inner, outer
