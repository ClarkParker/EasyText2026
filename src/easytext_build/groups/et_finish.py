"""Materials and shading. The et_* helper attributes stay on the mesh; .ET Animation removes them at the end."""

import math

from .. import materials
from ..core import GroupBuilder
from .et_solid import FACE_BEVEL, FACE_SIDE

NAME = ".ET Finish"
# An edge at Smooth Angle is smooth, with one degree to spare. A round bevel of three segments turns by the
# default 30 degrees from strip to strip, and without the spare degree rounding decided edge by edge: of the
# 82,907 edges of a credits block 21,413 lay within 0.01 degrees of the limit and about half of them came out
# sharp (5.3.1). The strips of a bevel are a few millimetres wide, so rounding moves their angle by up to some
# tenths of a degree: edges of 30.09 and 30.11 degrees were the same edge in two builds.
LIMIT_TOLERANCE = math.radians(1.0)


def build():
    g = GroupBuilder(NAME, description="Side and bevel material, smooth shading by angle.")
    g.input("Mesh", "geometry")
    g.input("Side Material", "material", materials.ensure("ET Side"))
    g.input("Bevel Material", "material", materials.ensure("ET Bevel"))
    g.input("Smooth Angle", "float", 30.0, min=0.0, max=180.0)
    g.output("Mesh", "geometry")

    with g.frame("Materials"):
        gi = g.inputs("Mesh", "Side Material", "Bevel Material")
        mat_side = g.fallback("MATERIAL", gi["Side Material"], materials.ensure("ET Side"), name="Side Material")
        mat_bevel = g.fallback("MATERIAL", gi["Bevel Material"], materials.ensure("ET Bevel"), name="Bevel Material")
        face_group = g.named("et_face_group", "INT", name="Face Group")["Attribute"]
        is_side = g.compare("EQUAL", face_group, FACE_SIDE, data_type="INT", name="Is Side")[0]
        is_bevel = g.compare("EQUAL", face_group, FACE_BEVEL, data_type="INT", name="Is Bevel")[0]
        mesh = g.node(
            "GeometryNodeSetMaterial",
            "Set Side Material",
            inputs={"Geometry": gi["Mesh"], "Selection": is_side, "Material": mat_side},
        )[0]
        mesh = g.node(
            "GeometryNodeSetMaterial",
            "Set Bevel Material",
            inputs={"Geometry": mesh, "Selection": is_bevel, "Material": mat_bevel},
        )[0]

    with g.frame("Shading"):
        gi = g.inputs("Smooth Angle")
        mesh = g.node(
            "GeometryNodeSetShadeSmooth",
            "Smooth Faces",
            inputs={"Geometry": mesh, "Shade Smooth": True},
            props={"domain": "FACE"},
        )[0]
        edge_angle = g.node("GeometryNodeInputMeshEdgeAngle", "Edge Angle")["Unsigned Angle"]
        threshold = g.math("RADIANS", gi["Smooth Angle"], name="Angle (rad)")[0]
        limit = g.math("ADD", threshold, LIMIT_TOLERANCE, name="Angle + Tolerance")[0]
        is_sharp = g.compare("GREATER_THAN", edge_angle, limit, name="Is Sharp")[0]
        mesh = g.node(
            "GeometryNodeSetShadeSmooth",
            "Sharp Edges",
            inputs={"Geometry": mesh, "Shade Smooth": g.boolean("NOT", is_sharp, name="Not Sharp")[0]},
            props={"domain": "EDGE"},
        )[0]
    g.set_output("Mesh", mesh)
    return g.finish()
