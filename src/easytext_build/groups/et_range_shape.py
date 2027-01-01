"""Range shape: the weight of a position 0..1 inside a range with one of six shapes (C4 function library).

`.ET Animation` (Selector) and `.ET Select` (Rule Range) carried the same eighteen nodes each; the inventory
of round 7 missed the pair because the animation adds Range Offset to Start and End first (order 28). Square is
1 inside the range; Ramp Up and Ramp Down run across it; Triangle, Round and Smooth are measured from the middle
of the range. Smooth is the raised cosine 0.5 + 0.5·cos(π·min(|u - mid| / half width, 1)), the same curve as
0.5 - 0.5·cos(2π·ramp) for every width above the clamp; at zero width it gives 1 to the element at Start and 0 to
every other (order 8). The width is clamped at 1e-4 so that Start = End does not divide by zero.
"""

import math

from ..core import GroupBuilder

NAME = ".ET Range Shape"
SHAPES = ("Square", "Ramp Up", "Ramp Down", "Triangle", "Round", "Smooth")


def build():
    g = GroupBuilder(
        NAME,
        description="Weight of a position 0..1 inside a range: Square, Ramp Up, Ramp Down, Triangle, Round or "
        "Smooth (function library).",
        default_width=240,
    )
    g.input("Position", "float", 0.0, description="Position of the element, 0 first to 1 last.")
    g.input("Start", "float", 0.0, description="Start of the range.")
    g.input("End", "float", 1.0, description="End of the range.")
    g.input("Shape", "menu", description="Weight across the range.")
    g.output("Weight", "float", description="0..1 by the shape; 0 outside the range.")
    g.menu_default("Shape", "Square")

    gi = g.inputs("Position", "Start", "End", "Shape", label="Range")
    u, s, e = gi["Position"], gi["Start"], gi["End"]
    width = g.math("MAXIMUM", g.math("SUBTRACT", e, s, name="End - Start")[0], 1e-4, name="Range Width")[0]
    mid = g.math("MULTIPLY", g.math("ADD", s, e, name="Start + End")[0], 0.5, name="Range Middle")[0]
    half_w = g.math("MULTIPLY", width, 0.5, name="Half Width")[0]
    ramp = g.math("DIVIDE", g.math("SUBTRACT", u, s, name="u - Start")[0], width, name="Ramp Up", clamp=True)[0]
    ramp_down = g.math("SUBTRACT", 1.0, ramp, name="Ramp Down")[0]
    square = g.math(
        "MULTIPLY",
        g.compare("GREATER_EQUAL", u, s, name="u ≥ Start")[0],
        g.compare("LESS_EQUAL", u, e, name="u ≤ End")[0],
        name="Square",
    )[0]
    off_mid = g.math(
        "DIVIDE",
        g.math("ABSOLUTE", g.math("SUBTRACT", u, mid, name="u - Middle")[0], name="|u - Middle|")[0],
        half_w,
        name="From Middle 0..1",
    )[0]
    triangle = g.math("SUBTRACT", 1.0, off_mid, name="Triangle", clamp=True)[0]
    round_shape = g.math(
        "SQRT",
        g.math(
            "MAXIMUM",
            g.math("SUBTRACT", 1.0, g.math("MULTIPLY", off_mid, off_mid, name="(from middle)²")[0], name="1 - x²")[0],
            0.0,
            name="≥ 0",
        )[0],
        name="Round",
    )[0]
    smooth = g.math(
        "MULTIPLY_ADD",
        g.math(
            "COSINE",
            g.math("MULTIPLY", g.math("MINIMUM", off_mid, 1.0, name="From Middle ≤ 1")[0], math.pi, name="π·x")[0],
            name="cos",
        )[0],
        0.5,
        0.5,
        name="Smooth",
    )[0]
    shape = g.menu(
        "Shape",
        {
            "Square": square,
            "Ramp Up": ramp,
            "Ramp Down": ramp_down,
            "Triangle": triangle,
            "Round": round_shape,
            "Smooth": smooth,
        },
        type="FLOAT",
        select=gi["Shape"],
    )[0]
    g.set_output("Weight", shape)
    return g.finish()
