"""Closed solid: fill, transfer attributes, back face + extrusion, face groups."""

from .. import materials
from ..core import GroupBuilder

NAME = ".ET Solid"
FACE_SIDE, FACE_FRONT, FACE_BACK, FACE_BEVEL = 0, 1, 2, 3
# Letters that touch at one point (w and v of the built-in font) must stay separate solids (order 9): the fill
# runs per letter (Fill Curve's Group ID), and the weld that closes each solid runs per letter too, by lifting
# every letter by its index times this distance for the weld and setting it back after. Far above the weld
# distance (0.00001), far below any letter's height, and small enough that the float arithmetic is exact.
LETTER_LIFT = 0.001


def build():
    description = "Fill the outlines and extrude them into a closed mesh; et_face_group: 0 side, 1 front, 2 back."
    g = GroupBuilder(NAME, description=description)
    g.input("Curves", "geometry")
    g.input("Depth", "float", 0.1, min=0.0, max=10.0, subtype="DISTANCE")
    g.input("Fill Mode", "menu")
    g.input("Fill Rule", "menu")
    g.input("Front Material", "material", materials.ensure("ET Front"))
    g.output("Mesh", "geometry")
    g.menu_default("Fill Mode", "N-gons")
    g.menu_default("Fill Rule", "Even-Odd")

    with g.frame("Fill"):
        gi = g.inputs("Curves", "Fill Mode", "Fill Rule", "Front Material")
        # Filling is done separately for each Group ID (node_geo_curve_fill.cc, v5.2.0): two letters that share a
        # point of their outlines get their own vertices there instead of one pinch vertex.
        letter = g.named("et_char_index", "INT", name="Letter of Curve")["Attribute"]
        fill = g.node(
            "GeometryNodeFillCurve",
            "Fill",
            inputs={"Curve": gi["Curves"], "Group ID": letter, "Mode": gi["Fill Mode"], "Fill Rule": gi["Fill Rule"]},
        )["Mesh"]
        normal_z = g.separate_xyz(g.node("GeometryNodeInputNormal", "Normal")["Normal"], name="Normal XYZ")["Z"]
        faces_down = g.compare("LESS_THAN", normal_z, 0.0, name="Faces Down")[0]
        fill_up = g.node("GeometryNodeFlipFaces", "Face +Z", inputs={"Mesh": fill, "Selection": faces_down})[0]
        # Blender 5.2.0 does not copy interface material defaults into the modifier: fall back inside the tree.
        mat_front = g.fallback("MATERIAL", gi["Front Material"], materials.ensure("ET Front"), name="Front Material")
        fill_up = g.node(
            "GeometryNodeSetMaterial", "Set Front Material", inputs={"Geometry": fill_up, "Material": mat_front}
        )[0]

    with g.frame("Transfer Attributes"):
        gi = g.inputs("Curves")
        position = g.node("GeometryNodeInputPosition", "Position")[0]
        points = g.node(
            "GeometryNodeCurveToPoints", "Outline Points", inputs={"Curve": gi["Curves"]}, props={"mode": "EVALUATED"}
        )["Points"]
        # Fill Curve keeps the points in order: vertex i of the cap is point i of the outlines (checked in 5.2.0 on
        # three fonts; the crossing outlines of the euro sign append their intersections after the points). So
        # the attributes are read by index where the positions agree, which tells two letters apart that touch
        # at one point (the nearest point is either letter's there, order 9); the nearest point is the fallback.
        vertex = g.node("GeometryNodeInputIndex", "Vertex Index")[0]
        point_here = g.sample_index(points, position, vertex, data_type="FLOAT_VECTOR", name="Point at Index")[0]
        same_place = g.compare(
            "LESS_THAN",
            g.vmath("DISTANCE", position, point_here, name="Vertex to Point")["Value"],
            1e-6,
            name="Same Place?",
        )[0]
        nearest_index = g.node(
            "GeometryNodeSampleNearest",
            "Nearest Outline Point",
            inputs={"Geometry": points, "Sample Position": position},
            props={"domain": "POINT"},
        )["Index"]
        nearest = g.switch("INT", same_place, nearest_index, vertex, name="Outline Point of Vertex")[0]
        cap = fill_up
        for attr, data_type in (
            ("et_u", "FLOAT"),
            ("et_loop_len", "FLOAT"),
            ("et_bevel_limit", "FLOAT"),
            ("et_char_index", "INT"),
            ("et_letter_index", "INT"),
            ("et_word_index", "INT"),
            ("et_line_index", "INT"),
            ("et_pivot", "FLOAT_VECTOR"),
        ):
            value = g.sample_index(
                points,
                g.named(attr, data_type, name=f"{attr} (points)")["Attribute"],
                nearest,
                data_type=data_type,
                name=f"Fetch {attr}",
            )[0]
            cap = g.store(cap, attr, value, data_type=data_type, name=f"Store {attr}")[0]

    with g.frame("Back Face + Extrude"):
        gi = g.inputs("Depth")
        back = g.store(cap, "et_face_group", FACE_BACK, domain="FACE", data_type="INT", name="Group Back")[0]
        back_flipped = g.node("GeometryNodeFlipFaces", "Flip Back", inputs={"Mesh": back})[0]
        extrude = g.node(
            "GeometryNodeExtrudeMesh",
            "Extrude",
            inputs={"Mesh": back, "Offset Scale": gi["Depth"], "Individual": False},
            props={"mode": "FACES"},
        )
        front = g.store(
            extrude["Mesh"],
            "et_face_group",
            FACE_FRONT,
            domain="FACE",
            data_type="INT",
            selection=extrude["Top"],
            name="Group Front",
        )[0]
        sides = g.store(
            front,
            "et_face_group",
            FACE_SIDE,
            domain="FACE",
            data_type="INT",
            selection=extrude["Side"],
            name="Group Side",
        )[0]
        solid = g.node("GeometryNodeJoinGeometry", "Join Solid", inputs={"Geometry": [sides, back_flipped]})[0]
        # The weld joins the back face to the sides of the same letter only: every letter is lifted by its index
        # times LETTER_LIFT for the weld, so coincident points of two letters stay apart, and set back after.
        lift = g.combine_xyz(
            0.0,
            0.0,
            g.math(
                "MULTIPLY",
                g.named("et_char_index", "INT", name="Letter of Point")["Attribute"],
                LETTER_LIFT,
                name="Letter Lift",
            )[0],
            name="Lift",
        )[0]
        lifted = g.node("GeometryNodeSetPosition", "Lift Letters", inputs={"Geometry": solid, "Offset": lift})[0]
        welded = g.node("GeometryNodeMergeByDistance", "Close Solid", inputs={"Geometry": lifted, "Distance": 0.00001})[
            0
        ]
        solid = g.node(
            "GeometryNodeSetPosition",
            "Set Letters Back",
            inputs={"Geometry": welded, "Offset": g.vmath("SCALE", lift, scale=-1.0, name="Lift Back")[0]},
        )[0]
    g.set_output("Mesh", solid)
    return g.finish()
