"""Falloff: weight 1 inside, 0 outside, by the distance of a position from an Origin object (C4 function library).

Built once for `.ET Animation` and `.ET Select`, which carried the same thirty nodes each (order 28). Shapes:
Linear (along the object's local X axis), Sphere, Box (the largest axis distance) and Noise (4D noise in units of
the Radius, W = Seed); None gives the weight 1 and Active off. Feather is the soft edge inward from the Radius,
drawn by a Map Range Smooth Step from Radius - Feather (1) to Radius (0). Feather 0 is a hard edge at the
Radius: Map Range with From Min = From Max returns To Min for every value (safe_divide in
node_shader_map_range.cc, v5.3.1), which gave every letter full weight once (order 6).

The owner's FN Falloff (FN-Grundbausteine.blend: Sphere, Direction along the local Z, Box by a size vector,
Cylinder, Geometry; the transition runs outward from Size through FN Ease) was checked first: other shapes,
the edge on the other side, no Noise, so the results of both consumers could not be kept with it.
"""

from ..core import GroupBuilder

NAME = ".ET Falloff"
SHAPES = ("None", "Linear", "Sphere", "Box", "Noise")


def build():
    g = GroupBuilder(
        NAME,
        description="Falloff weight 1..0 by the distance from an Origin object: Linear, Sphere, Box, Noise "
        "(function library).",
        default_width=240,
    )
    g.input("Falloff", "menu", description="None, Linear (along the object's X), Sphere, Box or Noise.")
    g.input(
        "Position",
        "vector",
        (0.0, 0.0, 0.0),
        description="The point that is weighed, in the text's space: the letter pivot.",
    )
    g.input("Origin", "object", description="Object whose location (and X axis) the distance is measured from.")
    g.input("Radius", "float", 1.0, min=0.0, max=1000.0, description="Full weight inside, none outside.")
    g.input("Feather", "float", 0.5, min=0.0, max=1000.0, description="Soft edge inward from the Radius; 0 is hard.")
    g.input("Seed", "int", 0, min=0, max=10000, description="Noise: its offset (W).")
    g.output("Weight", "float", description="1 inside, 0 outside; 1 everywhere for None.")
    g.output("Active", "bool", description="False for None.")
    g.menu_default("Falloff", "None")

    # ------------------------------------------------------------------ distances from the origin
    with g.frame("Distance"):
        gi = g.inputs("Position", "Origin", label="Distance")
        info = g.node(
            "GeometryNodeObjectInfo",
            "Origin Info",
            props={"transform_space": "RELATIVE"},
            inputs={"Object": gi["Origin"]},
        )
        rel = g.vmath("SUBTRACT", gi["Position"], info["Location"], name="Position - Origin")[0]
        axis = g.node(
            "FunctionNodeTransformDirection",
            "Origin X Axis",
            inputs={"Direction": (1.0, 0.0, 0.0), "Transform": info["Transform"]},
        )["Direction"]
        d_sphere = g.vmath("LENGTH", rel, name="Distance")["Value"]
        d_linear = g.vmath("DOT_PRODUCT", rel, g.vmath("NORMALIZE", axis, name="Axis")[0], name="Along Axis")["Value"]
        xyz = g.separate_xyz(g.vmath("ABSOLUTE", rel, name="|Position - Origin|")[0], name="Box Axes")
        d_box = g.math("MAXIMUM", g.math("MAXIMUM", xyz["X"], xyz["Y"], name="Max XY")[0], xyz["Z"], name="Box")[0]

    # ------------------------------------------------------------------ weight by shape
    with g.frame("Weight"):
        gi = g.inputs("Falloff", "Radius", "Feather", "Seed", label="Weight")
        inner = g.math("SUBTRACT", gi["Radius"], gi["Feather"], name="Radius - Feather")[0]
        feathered = g.compare("GREATER_THAN", gi["Feather"], 0.0, name="Feathered?")[0]

        def falloff(distance, label):
            soft = g.node(
                "ShaderNodeMapRange",
                f"{label} Falloff",
                props={"interpolation_type": "SMOOTHSTEP", "clamp": True},
                inputs={"Value": distance, "From Min": inner, "From Max": gi["Radius"], "To Min": 1.0, "To Max": 0.0},
            )["Result"]
            inside = g.compare("LESS_EQUAL", distance, gi["Radius"], name=f"{label} ≤ Radius")[0]
            hard = g.switch("FLOAT", inside, 0.0, 1.0, name=f"{label} Hard Edge")[0]
            return g.switch("FLOAT", feathered, hard, soft, name=f"{label} Weight")[0]

        noise = g.node(
            "ShaderNodeTexNoise",
            "Noise Falloff",
            props={"noise_dimensions": "4D"},
            inputs={
                "Vector": g.vmath(
                    "SCALE",
                    rel,
                    scale=g.math(
                        "DIVIDE", 1.0, g.math("MAXIMUM", gi["Radius"], 1e-4, name="Radius (min)")[0], name="1/Radius"
                    )[0],
                    name="Position / Radius",
                )[0],
                "W": gi["Seed"],
                "Scale": 1.0,
                "Detail": 2.0,
            },
        )["Fac"]
        # one Menu Switch per menu input: None is -1, which no shape returns, and marks the falloff inactive
        raw = g.menu(
            "Falloff",
            {
                "None": -1.0,
                "Linear": falloff(d_linear, "Linear"),
                "Sphere": falloff(d_sphere, "Sphere"),
                "Box": falloff(d_box, "Box"),
                "Noise": noise,
            },
            type="FLOAT",
            select=gi["Falloff"],
        )[0]
        active = g.compare("GREATER_EQUAL", raw, 0.0, name="Active")[0]
        weight = g.switch("FLOAT", active, 1.0, raw, name="Weight")[0]
    g.set_output("Weight", weight)
    g.set_output("Active", active)
    return g.finish()
