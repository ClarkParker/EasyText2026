"""Easing: one family and one direction turn a progress 0..1 into an eased value (C4 function library).

Moved out of `.ET Animation` with order 28. The inventory (research round 7) counted the easing four times
there, but that was one 61-node argument read by four Float Curve nodes (the three Material curves and Custom
Curve); the maths existed once. It is a group now so that a second consumer (an effect, a stagger on another
hook) gets the same curves and the same direction rule, and so that a fix lands once.

Sixteen families, all written as "ease in" of an argument a in 0..1: Penner's constants after the easings.net
source (maths only, no code copied); Smooth is 1.5a² - 0.5a³, so that In-Out gives the smoothstep 3p² - 2p³ of
3.0.x; the Material 3 motion tokens are Float Curves through five points of their CSS cubic-bezier; Custom Curve
is the Float Curve inside this group (no group input can carry a curve). Direction: In = f(p), Out = 1 - f(1 - p),
In-Out = f(2p) / 2 for the first half and 1 - f(2 - 2p) / 2 for the second.

The owner's FN Ease (FN-Grundbausteine.blend: 13 curves, 4 directions, Overshoot) was checked first: it lacks
Spring, Steps, the Material curves and Custom Curve, names Quintic, Circular and Smootherstep instead and eases
Out-In too, so the animation's sixteen options and its results could not be kept with it.
"""

import math

from ..core import GroupBuilder, NodeRef

NAME = ".ET Ease"
EASINGS = (
    "Linear",
    "Sine",
    "Smooth",
    "Quad",
    "Cubic",
    "Quart",
    "Expo",
    "Back",
    "Elastic",
    "Bounce",
    "Spring",
    "Steps",
    "Material Standard",
    "Material Decelerate",
    "Material Accelerate",
    "Custom Curve",
)
# Material 3 motion tokens as CSS cubic-bezier control points (x1, y1, x2, y2); drawn as Float Curves.
MATERIAL_CURVES = {
    "Material Standard": (0.2, 0.0, 0.0, 1.0),
    "Material Decelerate": (0.05, 0.7, 0.1, 1.0),
    "Material Accelerate": (0.3, 0.0, 0.8, 0.15),
}
BACK_C1 = 1.70158  # Penner overshoot
BACK_C3 = BACK_C1 + 1.0
ELASTIC_C4 = 2.0 * math.pi / 3.0
BOUNCE_N1, BOUNCE_D1 = 7.5625, 2.75
SPRING_DECAY = 6.0  # e^-6 ≈ 0.25 % left at the end of the spring


def bezier_points(x1: float, y1: float, x2: float, y2: float, samples: int = 5) -> list[tuple[float, float]]:
    """Points on a CSS cubic-bezier easing (P0 = 0,0; P3 = 1,1), inner samples only."""
    points = []
    for i in range(1, samples):
        t = i / samples
        u = 1.0 - t
        x = 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3
        y = 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3
        points.append((x, y))
    return points


def _float_curve(g: GroupBuilder, name: str, value, inner_points: list[tuple[float, float]] = ()) -> NodeRef:
    """Float Curve from (0,0) to (1,1) through the given inner points; the input is clamped to 0..1."""
    ref = g.node("ShaderNodeFloatCurve", name, inputs={"Factor": 1.0, "Value": value})
    curve = ref.node.mapping.curves[0]
    for x, y in inner_points:
        curve.points.new(x, y)
    ref.node.mapping.update()
    return ref


def build():
    g = GroupBuilder(
        NAME,
        description="Easing: a progress 0..1 eased by one of sixteen families in the direction In, Out or In-Out "
        "(function library).",
        default_width=240,
    )
    g.input("Factor", "float", 0.0, description="The progress; clamped to 0..1 inside.")
    g.input("Easing", "menu", description="The curve family.")
    g.input("Ease Direction", "menu", description="In: slow start. Out: slow end. In-Out: both.")
    g.input("Spring Bounce", "float", 0.3, min=0.0, max=1.0, description="Spring only: 0 = no overshoot.")
    g.input("Steps", "int", 4, min=1, max=100, description="Steps only: number of steps.")
    g.output("Eased", "float", description="The eased progress; Back, Elastic and Spring leave 0..1 on the way.")
    g.menu_default("Easing", "Quad")
    g.menu_default("Ease Direction", "Out")

    # ------------------------------------------------------------------ the argument a of the "ease in" curves
    with g.frame("Argument"):
        gi = g.inputs("Factor", "Ease Direction", label="Argument")
        ease_code = g.menu(
            "Ease Direction", {"In": 0.0, "Out": 1.0, "In-Out": 2.0}, type="FLOAT", select=gi["Ease Direction"]
        )[0]
        ease_out = g.compare("EQUAL", ease_code, 1.0, name="Ease Out?")[0]
        ease_in_out = g.compare("EQUAL", ease_code, 2.0, name="Ease In-Out?")[0]
        p = g.math("MINIMUM", g.math("MAXIMUM", gi["Factor"], 0.0, name="p ≥ 0")[0], 1.0, name="p 0..1")[0]
        first_half = g.compare("LESS_THAN", p, 0.5, name="First Half")[0]
        inv = g.math("SUBTRACT", 1.0, p, name="1 - p")[0]
        doubled = g.math("MULTIPLY", p, 2.0, name="2p")[0]
        mirrored = g.math("SUBTRACT", 2.0, doubled, name="2 - 2p")[0]
        q = g.switch("FLOAT", first_half, mirrored, doubled, name="In-Out Argument")[0]
        a = g.switch(
            "FLOAT", ease_in_out, g.switch("FLOAT", ease_out, p, inv, name="In or Out Argument")[0], q, name="Argument"
        )[0]

    # ------------------------------------------------------------------ the families, all as "ease in" of a
    with g.frame("Families"):
        gi = g.inputs("Easing", "Spring Bounce", "Steps", label="Families")
        sine = g.math(
            "SUBTRACT",
            1.0,
            g.math("COSINE", g.math("MULTIPLY", a, math.pi / 2.0, name="a·π/2")[0], name="cos")[0],
            name="Sine",
        )[0]
        quad = g.math("MULTIPLY", a, a, name="Quad")[0]
        cubic = g.math("MULTIPLY", quad, a, name="Cubic")[0]
        smooth = g.math("MULTIPLY_ADD", quad, 1.5, g.math("MULTIPLY", cubic, -0.5, name="-0.5a³")[0], name="Smooth")[0]
        quart = g.math("MULTIPLY", quad, quad, name="Quart")[0]
        ten_a = g.math("MULTIPLY_ADD", a, 10.0, -10.0, name="10a - 10")[0]
        expo_raw = g.math("POWER", 2.0, ten_a, name="2^(10a-10)")[0]
        started = g.compare("GREATER_THAN", a, 0.0, name="a > 0")[0]
        expo = g.switch("FLOAT", started, 0.0, expo_raw, name="Expo")[0]
        back = g.math(
            "SUBTRACT",
            g.math("MULTIPLY", cubic, BACK_C3, name="c3·a³")[0],
            g.math("MULTIPLY", quad, BACK_C1, name="c1·a²")[0],
            name="Back",
        )[0]
        elastic_angle = g.math(
            "MULTIPLY", g.math("SUBTRACT", ten_a, 0.75, name="10a - 10.75")[0], ELASTIC_C4, name="elastic angle"
        )[0]
        elastic_raw = g.math(
            "MULTIPLY",
            g.math("MULTIPLY", expo_raw, -1.0, name="-2^(10a-10)")[0],
            g.math("SINE", elastic_angle, name="sin")[0],
            name="elastic raw",
        )[0]
        finished = g.compare("GREATER_EQUAL", a, 1.0, name="a ≥ 1")[0]
        elastic = g.switch(
            "FLOAT",
            finished,
            g.switch("FLOAT", started, 0.0, elastic_raw, name="Elastic (started)")[0],
            1.0,
            name="Elastic",
        )[0]

        def bounce_out(x, label):
            n1, d1 = BOUNCE_N1, BOUNCE_D1

            def seg(shift, lift):
                s = g.math("SUBTRACT", x, shift / d1, name=f"{label} x - {shift}/d1")[0]
                return g.math(
                    "MULTIPLY_ADD", g.math("MULTIPLY", s, s, name=f"{label} s²")[0], n1, lift, name=f"{label} segment"
                )[0]

            seg1 = g.math("MULTIPLY", g.math("MULTIPLY", x, x, name=f"{label} x²")[0], n1, name=f"{label} n1·x²")[0]
            seg2, seg3, seg4 = seg(1.5, 0.75), seg(2.25, 0.9375), seg(2.625, 0.984375)
            lt1 = g.compare("LESS_THAN", x, 1.0 / d1, name=f"{label} x < 1/d1")[0]
            lt2 = g.compare("LESS_THAN", x, 2.0 / d1, name=f"{label} x < 2/d1")[0]
            lt3 = g.compare("LESS_THAN", x, 2.5 / d1, name=f"{label} x < 2.5/d1")[0]
            tail = g.switch("FLOAT", lt3, seg4, seg3, name=f"{label} tail")[0]
            mid = g.switch("FLOAT", lt2, tail, seg2, name=f"{label} mid")[0]
            return g.switch("FLOAT", lt1, mid, seg1, name=f"{label} out")[0]

        inv_a = g.math("SUBTRACT", 1.0, a, name="1 - a")[0]
        bounce = g.math("SUBTRACT", 1.0, bounce_out(inv_a, "Bounce"), name="Bounce")[0]
        # spring as "in": e^(-6(1-a)) · cos(2π · cycles · (1-a)); cycles grow with Spring Bounce (0.25 .. 2)
        cycles = g.math("MULTIPLY_ADD", gi["Spring Bounce"], 1.75, 0.25, name="Spring Cycles")[0]
        spring_angle = g.math(
            "MULTIPLY", g.math("MULTIPLY", inv_a, cycles, name="(1-a)·cycles")[0], 2.0 * math.pi, name="spring angle"
        )[0]
        spring_decay = g.math(
            "EXPONENT", g.math("MULTIPLY", inv_a, -SPRING_DECAY, name="-6(1-a)")[0], name="e^-6(1-a)"
        )[0]
        spring = g.math("MULTIPLY", spring_decay, g.math("COSINE", spring_angle, name="cos spring")[0], name="Spring")[
            0
        ]
        steps_n = g.math("MAXIMUM", gi["Steps"], 1.0, name="Steps (min 1)")[0]
        steps = g.math(
            "DIVIDE",
            g.math("FLOOR", g.math("MULTIPLY", a, steps_n, name="a·n")[0], name="floor")[0],
            steps_n,
            name="Steps",
        )[0]
        material = {
            name: _float_curve(g, name, a, bezier_points(*points))["Value"] for name, points in MATERIAL_CURVES.items()
        }
        custom = _float_curve(g, "Custom Curve", a)["Value"]
        eased = g.menu(
            "Easing",
            {
                "Linear": a,
                "Sine": sine,
                "Smooth": smooth,
                "Quad": quad,
                "Cubic": cubic,
                "Quart": quart,
                "Expo": expo,
                "Back": back,
                "Elastic": elastic,
                "Bounce": bounce,
                "Spring": spring,
                "Steps": steps,
                **material,
                "Custom Curve": custom,
            },
            type="FLOAT",
            select=gi["Easing"],
        )[0]

    # ------------------------------------------------------------------ direction: In = f(p); Out = 1 - f(1 - p)
    with g.frame("Direction"):
        out_value = g.math("SUBTRACT", 1.0, eased, name="1 - f")[0]
        half_value = g.math("MULTIPLY", eased, 0.5, name="f/2")[0]
        in_out_value = g.switch(
            "FLOAT", first_half, g.math("SUBTRACT", 1.0, half_value, name="1 - f/2")[0], half_value, name="In-Out Value"
        )[0]
        ease_value = g.switch(
            "FLOAT",
            ease_in_out,
            g.switch("FLOAT", ease_out, eased, out_value, name="In or Out Value")[0],
            in_out_value,
            name="Eased",
        )[0]
    g.set_output("Eased", ease_value)
    return g.finish()
