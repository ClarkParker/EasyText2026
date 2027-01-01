"""Dense caps (order 26): the two flat caps of the solid, rebuilt as small quads behind the bevel.

Fill Mode Grid runs this stage between `.ET Bevel` and `.ET Text UV`. The bevel has inset the caps and left
them flat n-gons (one per letter) whose edge is the bevel's inner loop; this group takes each cap out of the
mesh, rebuilds it with `.ET Dense Fill` (cells of Cell Size up to 0.75 cells from the edge, a ring of small
triangles to the edge) and welds it back. The edge keeps its points: `.ET Solid` cut the outline to the cell
before the fill, so the ring meets the bevel strips at their own vertices and nothing is a T-junction. The
weld runs per letter, lifted by the letter's index as in `.ET Solid`, so two letters that touch at a point stay
apart. Only the front cap is filled: `.ET Bevel` insets both caps alike (the same width at every outline point,
the back loop with the mirrored profile), so the back cap is the front cap moved down by the depth and turned
over (order 27; one fill instead of two). A one-sided bevel, should there be one, would need the back cap's own
fill again. Every new face gets the cap's face group (1 front, 2 back) and the front material. In the other
fill modes the mesh passes through untouched."""

from .. import materials
from ..core import GroupBuilder
from . import et_dense_fill
from .et_solid import FACE_BACK, FACE_FRONT, LETTER_LIFT

NAME = ".ET Dense Caps"


def build():
    g = GroupBuilder(NAME, description="Fill Mode Grid: both caps as small quads behind the bevel (order 26).")
    g.input("Mesh", "geometry", description="The bevelled solid with et_face_group on its faces.")
    g.input("Grid", "bool", False, description="False: the mesh passes through unchanged.")
    g.input("Cell Size", "float", 0.02, min=0.000001, max=10.0, subtype="DISTANCE", description="Edge of a cell.")
    g.input("Front Material", "material", materials.ensure("ET Front"))
    g.output("Mesh", "geometry")

    with g.frame("Caps"):
        gi = g.inputs("Mesh", "Front Material", label="Caps")
        mat_front = g.fallback("MATERIAL", gi["Front Material"], materials.ensure("ET Front"), name="Front Material")
        face_group = g.named("et_face_group", "INT", name="Face Group")["Attribute"]
        is_front = g.compare("EQUAL", face_group, FACE_FRONT, data_type="INT", name="Is Front")[0]
        is_back = g.compare("EQUAL", face_group, FACE_BACK, data_type="INT", name="Is Back")[0]
        front_split = g.node(
            "GeometryNodeSeparateGeometry",
            "Front Cap",
            props={"domain": "FACE"},
            inputs={"Geometry": gi["Mesh"], "Selection": is_front},
        )
        back_split = g.node(
            "GeometryNodeSeparateGeometry",
            "Back Cap",
            props={"domain": "FACE"},
            inputs={"Geometry": front_split["Inverted"], "Selection": is_back},
        )
        rest = back_split["Inverted"]

    with g.frame("Front"):
        filled = g.group(
            et_dense_fill.NAME,
            "Dense Front",
            inputs={
                "Cap": front_split["Selection"],
                "Cell Size": g.inputs("Cell Size", label="Front")["Cell Size"],
                "Material": mat_front,
            },
        )["Mesh"]
        front = g.store(filled, "et_face_group", FACE_FRONT, domain="FACE", data_type="INT", name="Group Front")[0]

    with g.frame("Back"):
        # the back cap lies at the front cap's xy (both insets are the same), a depth lower and facing -Z
        def plane_z(cap, label):
            return g.node(
                "GeometryNodeAttributeStatistic",
                f"{label} Plane",
                props={"data_type": "FLOAT", "domain": "POINT"},
                inputs={"Geometry": cap, "Attribute": g.separate_xyz(position, name=f"{label} Z")["Z"]},
            )["Mean"]

        position = g.node("GeometryNodeInputPosition", "Position")[0]
        drop = g.math(
            "SUBTRACT",
            plane_z(back_split["Selection"], "Back"),
            plane_z(front_split["Selection"], "Front"),
            name="Drop",
        )[0]
        moved = g.node(
            "GeometryNodeTransform",
            "Front to Back Plane",
            inputs={"Geometry": front, "Translation": g.combine_xyz(0.0, 0.0, drop, name="Down")[0]},
        )[0]
        turned = g.node("GeometryNodeFlipFaces", "Back Down", inputs={"Mesh": moved})[0]
        back = g.store(turned, "et_face_group", FACE_BACK, domain="FACE", data_type="INT", name="Group Back")[0]

    with g.frame("Join"):
        gi = g.inputs("Mesh", "Grid", label="Join")
        joined = g.node("GeometryNodeJoinGeometry", "Walls + Caps", inputs={"Geometry": [rest, front, back]})[0]
        # the caps' edge points lie on the walls' (or the bevel's) points: weld them, letter by letter (.ET Solid)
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
        lifted = g.node("GeometryNodeSetPosition", "Lift Letters", inputs={"Geometry": joined, "Offset": lift})[0]
        welded = g.node("GeometryNodeMergeByDistance", "Weld Caps", inputs={"Geometry": lifted, "Distance": 0.00001})[0]
        welded = g.node(
            "GeometryNodeSetPosition",
            "Set Letters Back",
            inputs={"Geometry": welded, "Offset": g.vmath("SCALE", lift, scale=-1.0, name="Lift Back")[0]},
        )[0]
        g.set_output("Mesh", g.switch("GEOMETRY", gi["Grid"], gi["Mesh"], welded, name="Grid?")[0])
    return g.finish()
