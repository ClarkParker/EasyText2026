"""Function library: calculations several groups share, each built once as a hidden group (docs/08 §3j, C4).

`.ET Falloff` is the weight by distance from an object, used by the animation and the selection. It is a pure field
of the point it is given, so the caller decides what is measured (both pass the element's et_pivot).
`.ET Range Shape` is the weight across a range (Square, Ramp Up, Ramp Down, Triangle, Round, Smooth), used by the
animation's Selector and the selection's Range. It is a pure field of the position it is given: the animation passes
the position in its order and adds its Range Offset to both ends, the selection passes the position by index.

Sources (see docs/03): Object Info `transform_space`, Transform Direction, Noise Texture 4D, Map Range with
`interpolation_type` SMOOTHSTEP and `clamp`.
"""

import math
from collections.abc import Callable
from typing import NamedTuple

from ..core import GroupBuilder

FALLOFF = ".ET Falloff"
RANGE_SHAPE = ".ET Range Shape"


def build_falloff():
    g = GroupBuilder(
        FALLOFF,
        description="Weight 0..1 by distance of a point from an object: Linear, Sphere, Box or Noise.",
    )
    g.input("Falloff", "menu", description="None, Linear (along the object's X), Sphere, Box or Noise.")
    g.input("Pivot", "vector", description="The point that is measured, in the space of the text.")
    g.input("Origin", "object", description="Object the distance is measured from.")
    g.input("Radius", "float", 1.0, min=0.0, max=1000.0, description="Full weight inside, none outside.")
    g.input("Feather", "float", 0.5, min=0.0, max=1000.0, description="Soft edge of the falloff; 0 is a hard edge.")
    g.input("Seed", "int", 0, min=0, max=10000, description="Noise: its offset.")
    g.input(
        "None Weight",
        "float",
        1.0,
        min=-1.0,
        max=1.0,
        description="Weight under None. A caller that must tell None from a weight of 1 passes -1.",
    )
    g.output("Weight", "float", description="0..1; None Weight under None.")
    g.output("Distance", "float", description="Distance of the point from the object, whatever Falloff says.")
    g.menu_default("Falloff", "None")

    with g.frame("Distances"):
        gi = g.inputs("Pivot", "Origin", label="Distances")
        info = g.node(
            "GeometryNodeObjectInfo",
            "Origin Info",
            props={"transform_space": "RELATIVE"},
            inputs={"Object": gi["Origin"]},
        )
        rel = g.vmath("SUBTRACT", gi["Pivot"], info["Location"], name="Pivot - Origin")[0]
        axis = g.node(
            "FunctionNodeTransformDirection",
            "Origin X Axis",
            inputs={"Direction": (1.0, 0.0, 0.0), "Transform": info["Transform"]},
        )["Direction"]
        axis = g.vmath("NORMALIZE", axis, name="Axis Normalized")[0]
        d_sphere = g.vmath("LENGTH", rel, name="Distance")["Value"]
        d_linear = g.vmath("DOT_PRODUCT", rel, axis, name="Along Axis")["Value"]
        xyz = g.separate_xyz(g.vmath("ABSOLUTE", rel, name="|Pivot - Origin|")[0], name="Box Axes")
        d_box = g.math(
            "MAXIMUM", g.math("MAXIMUM", xyz["X"], xyz["Y"], name="Max XY")[0], xyz["Z"], name="Box Distance"
        )[0]

    with g.frame("Weight"):
        gi = g.inputs("Falloff", "Radius", "Feather", "Seed", "None Weight", label="Weight")
        inner = g.math("SUBTRACT", gi["Radius"], gi["Feather"], name="Radius - Feather")[0]
        # Feather 0 is a hard edge. Map Range with From Min = From Max returns To Min for every value
        # (safe_divide in node_shader_map_range.cc, v5.2.0), which gave every letter full weight (order 6).
        feathered = g.compare("GREATER_THAN", gi["Feather"], 0.0, name="Feathered?")[0]

        def edge(distance, label):
            soft = g.node(
                "ShaderNodeMapRange",
                f"{label} Falloff",
                props={"interpolation_type": "SMOOTHSTEP", "clamp": True},
                inputs={"Value": distance, "From Min": inner, "From Max": gi["Radius"], "To Min": 1.0, "To Max": 0.0},
            )["Result"]
            inside = g.compare("LESS_EQUAL", distance, gi["Radius"], name=f"{label} ≤ Radius")[0]
            hard = g.switch("FLOAT", inside, 0.0, 1.0, name=f"{label} Hard Edge")[0]
            return g.switch("FLOAT", feathered, hard, soft, name=f"{label} Weight")[0]

        radius = g.math("MAXIMUM", gi["Radius"], 1e-4, name="Radius (min)")[0]
        noise = g.node(
            "ShaderNodeTexNoise",
            "Noise Falloff",
            props={"noise_dimensions": "4D"},
            inputs={
                "Vector": g.vmath(
                    "SCALE", rel, scale=g.math("DIVIDE", 1.0, radius, name="1/Radius")[0], name="Pivot / Radius"
                )[0],
                "W": gi["Seed"],
                "Scale": 1.0,
                "Detail": 2.0,
            },
        )["Fac"]
        weight = g.menu(
            "Falloff",
            {
                "None": gi["None Weight"],
                "Linear": edge(d_linear, "Linear"),
                "Sphere": edge(d_sphere, "Sphere"),
                "Box": edge(d_box, "Box"),
                "Noise": noise,
            },
            type="FLOAT",
            select=gi["Falloff"],
        )[0]
    g.set_output("Weight", weight)
    g.set_output("Distance", d_sphere)
    return g.finish()


def build_range_shape():
    g = GroupBuilder(
        RANGE_SHAPE,
        description="Weight 0..1 across a range: Square, Ramp Up, Ramp Down, Triangle, Round or Smooth.",
    )
    g.input("Shape", "menu", description="Square, Ramp Up, Ramp Down, Triangle, Round or Smooth.")
    g.input("Position", "float", 0.0, min=-10.0, max=10.0, description="Place of the element: first 0, last 1.")
    g.input("Start", "float", 0.0, min=-10.0, max=10.0, description="Start of the range.")
    g.input("End", "float", 1.0, min=-10.0, max=10.0, description="End of the range.")
    g.output(
        "Weight", "float", description="0..1; 0 outside the range, but Ramp Up stays 1 after it, Ramp Down before."
    )
    g.menu_default("Shape", "Square")

    with g.frame("Range"):
        gi = g.inputs("Shape", "Position", "Start", "End", label="Range")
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
                g.math("SUBTRACT", 1.0, g.math("MULTIPLY", off_mid, off_mid, name="(from middle)²")[0], name="1 - x²")[
                    0
                ],
                0.0,
                name="≥ 0",
            )[0],
            name="Round",
        )[0]
        # Smooth is the raised cosine over the range, measured from the middle like Triangle and Round (order 8):
        # 0.5 + 0.5·cos(π·min(|u - mid| / half width, 1)) is the same curve as 0.5 - 0.5·cos(2π·ramp) for every
        # width above the clamp, and at zero width it gives 1 to the letter at Start and 0 to every other (the
        # ramp form gave 0 to all, its bump being 1e-4 wide).
        smooth = g.math(
            "MULTIPLY_ADD",
            g.math(
                "COSINE",
                g.math(
                    "MULTIPLY",
                    g.math("MINIMUM", off_mid, 1.0, name="From Middle ≤ 1")[0],
                    math.pi,
                    name="π·from middle",
                )[0],
                name="cos from middle",
            )[0],
            0.5,
            0.5,
            name="Smooth",
        )[0]
        weight = g.menu(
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
    g.set_output("Weight", weight)
    return g.finish()


class Function(NamedTuple):
    """One group of the library, in the form the registry reads from a module: NAME and build()."""

    NAME: str
    build: Callable


FUNCTIONS = (Function(FALLOFF, build_falloff), Function(RANGE_SHAPE, build_range_shape))
