"""Bevel the front and back edge loops with Mesh Bevel; outputs the effective radius for the UVs."""

from ..core import GroupBuilder
from .et_outline import BEVEL_LIMIT, NO_LIMIT
from .et_solid import FACE_BEVEL

NAME = ".ET Bevel"


def build():
    g = GroupBuilder(NAME, description="Mesh Bevel on the face-group boundary edges; new faces become group 3 (bevel).")
    g.input("Mesh", "geometry")
    g.input("Bevel", "bool", False)
    g.input("Width", "float", 0.01, min=0.0, max=1.0, subtype="DISTANCE")
    g.input("Segments", "int", 3, min=1, max=16)
    g.input("Profile", "float", 0.5, min=0.0, max=1.0, subtype="FACTOR")
    g.input("Depth", "float", 0.1, min=0.0, max=10.0, subtype="DISTANCE")
    g.output("Mesh", "geometry")
    g.output("Radius", "float", description="Effective bevel radius (0 when off).")
    g.output("Limited", "bool", description="True when the width was clamped to half the depth.")

    with g.frame("Radius"):
        gi = g.inputs("Bevel", "Width", "Depth")
        r_max = g.math(
            "SUBTRACT", g.math("MULTIPLY", gi["Depth"], 0.5, name="Half Depth")[0], 0.0001, name="Max Radius"
        )[0]
        r_clamped = g.math(
            "MAXIMUM", g.math("MINIMUM", gi["Width"], r_max, name="Clamp Max")[0], 0.0, name="Clamp Min"
        )[0]
        radius = g.switch("FLOAT", gi["Bevel"], 0.0, r_clamped, name="Radius")[0]
        too_wide = g.compare("GREATER_THAN", gi["Width"], r_max, name="Too Wide")[0]
        limited = g.boolean("AND", gi["Bevel"], too_wide, name="Limited")[0]

    with g.frame("Edges"):
        face_group = g.named("et_face_group", "INT", name="Face Group")["Attribute"]
        boundary = g.node("GeometryNodeMeshFaceSetBoundaries", "Cap Edges", inputs={"Face Set": face_group})[
            "Boundary Edges"
        ]

    with g.frame("Corner Limit"):
        # Mesh Bevel has no clamp: at a sharp corner with short edges the bevel would fold over itself. Each
        # edge end gets the radius or, if smaller, the limit of its vertex (et_bevel_limit from the outline), so
        # the bevel narrows towards such a corner instead. Never below a twentieth, which keeps vertices apart.
        stored = g.named(BEVEL_LIMIT, "FLOAT", name="Bevel Limit")
        limit = g.switch("FLOAT", stored["Exists"], NO_LIMIT, stored["Attribute"], name="Limit or None")[0]
        ends = g.node("GeometryNodeInputMeshEdgeVertices", "Edge Vertices")
        floor = g.math("MULTIPLY", r_clamped, 0.05, name="Narrowest")[0]
        offsets = []
        for key, label in (("Vertex Index 1", "Start"), ("Vertex Index 2", "End")):
            at_end = g.node(
                "GeometryNodeFieldAtIndex",
                f"Limit at {label}",
                props={"domain": "POINT", "data_type": "FLOAT"},
                inputs={"Value": limit, "Index": ends[key]},
            )["Value"]
            narrowed = g.math("MINIMUM", r_clamped, at_end, name=f"{label} at Most")[0]
            offsets.append(g.math("MAXIMUM", narrowed, floor, name=f"{label} Offset")[0])
        start, end = offsets

    with g.frame("Mesh Bevel"):
        gi = g.inputs("Mesh", "Bevel", "Segments", "Profile")
        bevel = g.node(
            "GeometryNodeMeshBevel",
            "Mesh Bevel",
            # The four end offsets default to 0.1 and override "Offset": all of them are set here.
            inputs={
                "Mesh": gi["Mesh"],
                "Selection": boundary,
                "Offset": r_clamped,
                "Segments": gi["Segments"],
                "Shape": gi["Profile"],
                "Start Left Offset": start,
                "Start Right Offset": start,
                "End Left Offset": end,
                "End Right Offset": end,
            },
        )
        new_faces = g.boolean("OR", bevel["Edge Face"], bevel["Vertex Face"], name="Bevel Faces")[0]
        ring = g.store(
            bevel["Mesh"],
            "et_face_group",
            FACE_BEVEL,
            domain="FACE",
            data_type="INT",
            selection=new_faces,
            name="Group Bevel",
        )[0]
        body = g.switch("GEOMETRY", gi["Bevel"], gi["Mesh"], ring, name="Use Bevel")[0]

    with g.frame("Warning"):
        shown = g.node(
            "GeometryNodeWarning",
            "Warn Bevel",
            inputs={"Show": limited, "Message": "Bevel width limited to half the depth."},
            props={"warning_type": "INFO"},
        )["Show"]
        body = g.switch("GEOMETRY", shown, body, body, name="Mesh")[0]
    g.set_output("Mesh", body)
    g.set_output("Radius", radius)
    g.set_output("Limited", limited)
    return g.finish()
