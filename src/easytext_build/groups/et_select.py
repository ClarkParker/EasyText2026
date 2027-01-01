"""Selection: one weight per element of the text, for layers, levels, the animation and the effect stage.

Prototype of order 25 (docs/08 §3i). The group answers "which letters" once: it reads the letter data the mesh
carries (et_letter_index, et_word_index, et_line_index, et_pivot, et_face_group) and returns a weight 0..1 per
element, as a field the caller evaluates on its own geometry. Rule (every element, every Nth, a range with a
shape, random), falloff by distance from an object (the shapes of the engine), face side and an inverter are
multiplied into one number. The Range counts elements from the first (0) to the last (1) by their index, so the
count is read from the geometry with Attribute Statistic; everything else is a pure field.
"""

import math

from ..core import GroupBuilder, heading, subheading
from .et_solid import FACE_BACK, FACE_BEVEL, FACE_FRONT, FACE_SIDE

NAME = ".ET Select"
BASES = ("Letters", "Words", "Lines")
RULES = ("Every Element", "Every Nth", "Range", "Random")
SHAPES = ("Square", "Ramp Up", "Ramp Down", "Triangle", "Round", "Smooth")
FALLOFFS = ("None", "Linear", "Sphere", "Box", "Noise")
SIDES = ("All", "Caps", "Front", "Back", "Sides", "Bevel")
# The inputs a caller declares under its own names (the effect stage prefixes them with its slot) and passes on.
SELECT_INPUTS = (
    "Basis",
    "Rule",
    "N",
    "Shift",
    "Range Start",
    "Range End",
    "Shape",
    "Share",
    "Select Seed",
    "Falloff",
    "Origin",
    "Radius",
    "Feather",
    "Face Side",
    "Invert",
)
MENU_DEFAULTS = (
    ("Basis", "Letters"),
    ("Rule", "Every Element"),
    ("Shape", "Square"),
    ("Falloff", "None"),
    ("Face Side", "All"),
)


def declare_inputs(g: GroupBuilder, *, prefix: str = "", decorated: bool = False) -> None:
    """The selection inputs as one panel; `prefix` ("Effect 1 ") lets a caller carry several selections."""
    h = heading if decorated else (lambda name: name)
    sub = subheading if decorated else (lambda name: name)

    def inp(field: str, type: str, default=None, **kwargs) -> None:
        g.input(prefix + field, type, default, **kwargs)

    with g.panel(
        h("Selection"), description="Which elements of the text: rule × falloff × face side.", default_closed=True
    ):
        inp("Basis", "menu", description="What counts as one element: letters (no spaces), words or lines.")
        inp(
            "Rule",
            "menu",
            description="Every Element; Every Nth with N and Shift; Range with a Shape; Random with a Share.",
        )
        inp("N", "int", 2, min=1, max=1000, description="Every Nth: the step.")
        inp("Shift", "int", 0, min=-1000, max=1000, description="Every Nth: 0 starts with the first element.")
        with g.panel(sub("Range"), default_closed=True):
            inp("Range Start", "float", 0.0, min=-1.0, max=2.0, description="Range: first element 0, last 1.")
            inp("Range End", "float", 1.0, min=-1.0, max=2.0, description="Range: end, 0 to 1.")
            inp(
                "Shape",
                "menu",
                description="Weight across the range: Square, Ramp Up, Ramp Down, Triangle, Round, Smooth.",
            )
        inp("Share", "float", 0.5, min=0.0, max=1.0, description="Random: share of the elements.")
        inp("Select Seed", "int", 0, min=0, max=10000, description="Random: the seed; Noise falloff: its offset.")
        with g.panel(sub("Falloff"), default_closed=True):
            inp(
                "Falloff",
                "menu",
                description="Weight by distance of the element's pivot from Origin: None, Linear, Sphere, Box, Noise.",
            )
            inp("Origin", "object", description="Object for Linear (along its X), Sphere and Box.")
            inp("Radius", "float", 1.0, min=0.0, max=1000.0, description="Full weight inside, none outside.")
            inp("Feather", "float", 0.5, min=0.0, max=1000.0, description="Soft edge of the falloff; 0 is a hard edge.")
        inp("Face Side", "menu", description="Faces the selection reaches: All, Caps, Front, Back, Sides, Bevel.")
        inp("Invert", "bool", False, description="1 - weight.")


def build():
    g = GroupBuilder(
        NAME,
        description="Weight 0..1 per element of the text: rule × falloff × face side, shared by every consumer.",
    )
    g.input("Geometry", "geometry", description="The text mesh; the field is evaluated on it by the caller.")
    declare_inputs(g)
    g.output("Weight", "float", description="0..1 per element; a field for the geometry given.")
    g.output("Selected", "bool", description="Weight above 0.")
    for field, value in MENU_DEFAULTS:
        g.menu_default(field, value)

    with g.frame("Elements"):
        gi = g.inputs("Geometry", "Basis", label="Elements")
        letter = g.named("et_letter_index", "INT", name="Letter Index")["Attribute"]
        word = g.named("et_word_index", "INT", name="Word Index")["Attribute"]
        line = g.named("et_line_index", "INT", name="Line Index")["Attribute"]
        idx = g.menu("Basis", {"Letters": letter, "Words": word, "Lines": line}, type="INT", select=gi["Basis"])[0]
        char = g.named("et_char_index", "INT", name="Character Index")["Attribute"]
        is_letter = g.compare("GREATER_EQUAL", char, 0, data_type="INT", name="Is Letter")[0]  # the plate is -1
        last = g.node(
            "GeometryNodeAttributeStatistic",
            "Last Index",
            inputs={"Geometry": gi["Geometry"], "Selection": is_letter, "Attribute": idx},
            props={"data_type": "FLOAT", "domain": "FACE"},
        )["Max"]
        span = g.math("MAXIMUM", last, 1.0, name="Index Span")[0]
        u = g.math("DIVIDE", idx, span, name="Position 0..1")[0]

    with g.frame("Rule"):
        gi = g.inputs("Rule", "N", "Shift", "Range Start", "Range End", "Shape", "Share", "Select Seed", label="Rule")
        shifted = g.int_math("SUBTRACT", idx, gi["Shift"], name="Index - Shift")[0]
        remainder = g.int_math("FLOORED_MODULO", shifted, gi["N"], name="mod N")[0]
        nth = g.compare("EQUAL", remainder, 0, data_type="INT", name="Nth")[0]
        s, e = gi["Range Start"], gi["Range End"]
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
        random = g.node(
            "FunctionNodeRandomValue",
            "Random",
            props={"data_type": "BOOLEAN"},
            inputs={"Probability": gi["Share"], "ID": idx, "Seed": gi["Select Seed"]},
        )["Value"]
        rule = g.menu(
            "Rule",
            {"Every Element": 1.0, "Every Nth": nth, "Range": shape, "Random": random},
            type="FLOAT",
            select=gi["Rule"],
        )[0]

    with g.frame("Falloff"):
        gi = g.inputs("Falloff", "Origin", "Radius", "Feather", "Select Seed", label="Falloff")
        pivot = g.named("et_pivot", "FLOAT_VECTOR", name="Pivot")["Attribute"]
        info = g.node(
            "GeometryNodeObjectInfo",
            "Origin Info",
            props={"transform_space": "RELATIVE"},
            inputs={"Object": gi["Origin"]},
        )
        rel = g.vmath("SUBTRACT", pivot, info["Location"], name="Pivot - Origin")[0]
        axis = g.node(
            "FunctionNodeTransformDirection",
            "Origin X Axis",
            inputs={"Direction": (1.0, 0.0, 0.0), "Transform": info["Transform"]},
        )["Direction"]
        d_sphere = g.vmath("LENGTH", rel, name="Distance")["Value"]
        d_linear = g.vmath("DOT_PRODUCT", rel, g.vmath("NORMALIZE", axis, name="Axis")[0], name="Along Axis")["Value"]
        xyz = g.separate_xyz(g.vmath("ABSOLUTE", rel, name="|Pivot - Origin|")[0], name="Box Axes")
        d_box = g.math("MAXIMUM", g.math("MAXIMUM", xyz["X"], xyz["Y"], name="Max XY")[0], xyz["Z"], name="Box")[0]
        inner = g.math("SUBTRACT", gi["Radius"], gi["Feather"], name="Radius - Feather")[0]
        feathered = g.compare("GREATER_THAN", gi["Feather"], 0.0, name="Feathered?")[0]

        def falloff(distance, label):
            soft = g.node(
                "ShaderNodeMapRange",
                f"{label} Falloff",
                props={"interpolation_type": "SMOOTHSTEP", "clamp": True},
                inputs={"Value": distance, "From Min": inner, "From Max": gi["Radius"], "To Min": 1.0, "To Max": 0.0},
            )["Result"]
            hard = g.switch(
                "FLOAT", g.compare("LESS_EQUAL", distance, gi["Radius"], name=f"{label} ≤ Radius")[0], 0.0, 1.0
            )[0]
            return g.switch("FLOAT", feathered, hard, soft, name=f"{label} Weight")[0]

        noise = g.node(
            "ShaderNodeTexNoise",
            "Noise Falloff",
            props={"noise_dimensions": "4D"},
            inputs={
                "Vector": g.vmath(
                    "SCALE",
                    rel,
                    scale=g.math("DIVIDE", 1.0, g.math("MAXIMUM", gi["Radius"], 1e-4, name="Radius (min)")[0])[0],
                    name="Pivot / Radius",
                )[0],
                "W": gi["Select Seed"],
                "Scale": 1.0,
                "Detail": 2.0,
            },
        )["Fac"]
        fw = g.menu(
            "Falloff",
            {
                "None": 1.0,
                "Linear": falloff(d_linear, "Linear"),
                "Sphere": falloff(d_sphere, "Sphere"),
                "Box": falloff(d_box, "Box"),
                "Noise": noise,
            },
            type="FLOAT",
            select=gi["Falloff"],
        )[0]

    with g.frame("Face Side"):
        gi = g.inputs("Face Side", "Invert", label="Face Side")
        group = g.named("et_face_group", "INT", name="Face Group")["Attribute"]

        def side(*groups):
            picked = None
            for code in groups:
                test = g.compare("EQUAL", group, code, data_type="INT", name=f"Group {code}")[0]
                picked = test if picked is None else g.boolean("OR", picked, test, name="Either Cap")[0]
            return picked

        on_side = g.menu(
            "Face Side",
            {
                "All": True,
                "Caps": side(FACE_FRONT, FACE_BACK),
                "Front": side(FACE_FRONT),
                "Back": side(FACE_BACK),
                "Sides": side(FACE_SIDE),
                "Bevel": side(FACE_BEVEL),
            },
            type="BOOLEAN",
            select=gi["Face Side"],
        )[0]
        weight = g.math("MULTIPLY", g.math("MULTIPLY", rule, fw, name="Rule × Falloff")[0], on_side, name="× Side")[0]
        weight = g.switch(
            "FLOAT", gi["Invert"], weight, g.math("SUBTRACT", 1.0, weight, name="1 - Weight")[0], name="Invert?"
        )[0]
        weight = g.math("MULTIPLY", weight, is_letter, name="Letters Only")[0]  # the plate and levels stay out
    g.set_output("Weight", weight)
    g.set_output("Selected", g.compare("GREATER_THAN", weight, 0.0, name="Selected")[0])
    return g.finish()
