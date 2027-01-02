"""Bevel the front and back edge loops with Mesh Bevel; outputs the effective radius for the UVs.

The edge profile comes from .ET Profile: Round keeps Mesh Bevel's own arc (Shape = the Profile factor), every other
type feeds a profile curve into Mesh Bevel's Profile input and may round Segments up (step presets).

The width is the radius, narrowed at each edge end to the limit of its vertex (et_bevel_limit, stored by
.ET Outline Clean), so the bevel does not fold over itself at sharp corners and in narrow strokes."""

from ..core import GroupBuilder
from . import et_profile
from .et_outline import BEVEL_LIMIT, NO_LIMIT
from .et_solid import FACE_BACK, FACE_BEVEL, FACE_FRONT

NAME = ".ET Bevel"
NARROWEST = 0.05  # a limited corner keeps this share of the radius, which keeps its ring vertices apart
NARROWEST_AT_MOST = 0.001  # and never more than this (the share at the default width): a floor above the limit folds


def corner_width(g, radius):
    """Field: the bevel width at a point. It is the radius, or the point's limit (et_bevel_limit, stored by
    .ET Outline Clean) where that is smaller, never below NARROWEST of the radius (NARROWEST_AT_MOST for a wide
    bevel). Mesh Bevel copies the limit to the vertices it creates, so .ET Text UV reads the same width on the
    finished bevel."""
    stored = g.named(BEVEL_LIMIT, "FLOAT", name="Bevel Limit")
    limit = g.switch("FLOAT", stored["Exists"], NO_LIMIT, stored["Attribute"], name="Limit or None")[0]
    narrowed = g.math("MINIMUM", radius, limit, name="At Most the Limit")[0]
    floor = g.math(
        "MINIMUM", g.math("MULTIPLY", radius, NARROWEST, name="Share")[0], NARROWEST_AT_MOST, name="Narrowest"
    )[0]
    return g.math("MAXIMUM", narrowed, floor, name="Corner Width")[0]


def build():
    g = GroupBuilder(NAME, description="Mesh Bevel on the face-group boundary edges; new faces become group 3 (bevel).")
    g.input("Mesh", "geometry")
    g.input("Bevel", "bool", False)
    g.input("Width", "float", 0.01, min=0.0, max=1.0, subtype="DISTANCE")
    g.input("Segments", "int", 3, min=1, max=16)
    g.input("Profile", "float", 0.5, min=0.0, max=1.0, subtype="FACTOR", description="Round profile: 0.5 = circular.")
    g.input("Profile Type", "menu", description=et_profile.TYPE_DESCRIPTION)
    g.input("Profile Curve", "object", description=et_profile.CURVE_DESCRIPTION)
    g.input("Depth", "float", 0.1, min=0.0, max=10.0, subtype="DISTANCE")
    g.output("Mesh", "geometry")
    g.output("Radius", "float", description="Effective bevel radius (0 when off).")
    g.output("Limited", "bool", description="True when the width was clamped to half the depth.")
    g.output("Profile", "geometry", description="The profile curve the bevel used (empty for Round), for the UVs.")
    g.output("Segments", "int", description="Segments actually used (rounded up for the step presets).")
    g.output("Profile Length", "float", description="Length of the profile in the unit square (round: pi/2).")
    g.menu_default("Profile Type", "Round")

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
        # One loop per cap: Mesh Bevel runs its profile along the loop direction, and the back loop runs opposite
        # to the front one, so each cap gets its own pass (the back one with the mirrored profile).
        face_group = g.named("et_face_group", "INT", name="Face Group")["Attribute"]
        is_front = g.compare("EQUAL", face_group, FACE_FRONT, data_type="INT", name="Is Front")[0]
        is_back = g.compare("EQUAL", face_group, FACE_BACK, data_type="INT", name="Is Back")[0]
        front_edges = g.node("GeometryNodeMeshFaceSetBoundaries", "Front Edges", inputs={"Face Set": is_front})[
            "Boundary Edges"
        ]
        back_edges = g.node("GeometryNodeMeshFaceSetBoundaries", "Back Edges", inputs={"Face Set": is_back})[
            "Boundary Edges"
        ]

    with g.frame("Corner Limit"):
        # Mesh Bevel has no clamp: at a sharp corner with short edges the bevel would fold over itself. Each
        # edge end gets the width of its vertex (see corner_width), so the bevel narrows towards such a corner
        # instead. Both passes read the fields on their own mesh; the limit stays on the mesh between them.
        width = corner_width(g, r_clamped)
        ends = g.node("GeometryNodeInputMeshEdgeVertices", "Edge Vertices")
        start, end = (
            g.node(
                "GeometryNodeFieldAtIndex",
                f"Width at {label}",
                props={"domain": "POINT", "data_type": "FLOAT"},
                inputs={"Value": width, "Index": ends[key]},
            )["Value"]
            for key, label in (("Vertex Index 1", "Start"), ("Vertex Index 2", "End"))
        )

    with g.frame("Profile"):
        gi = g.inputs("Profile Type", "Profile Curve", "Segments", label="Profile")
        profile = g.group(
            et_profile.NAME,
            inputs={
                "Profile Type": gi["Profile Type"],
                "Profile Curve": gi["Profile Curve"],
                "Segments": gi["Segments"],
            },
        )

    with g.frame("Mesh Bevel"):
        gi = g.inputs("Mesh", "Bevel", "Profile")

        def bevel_loop(mesh, edges, curve, label):
            bevel = g.node(
                "GeometryNodeMeshBevel",
                f"Mesh Bevel {label}",
                # The four end offsets default to 0.1 and override "Offset": all of them are set here, each
                # end of an edge to the limited width of its vertex.
                inputs={
                    "Mesh": mesh,
                    "Selection": edges,
                    "Offset": r_clamped,
                    "Segments": profile["Segments"],
                    "Shape": gi["Profile"],
                    "Profile": curve,
                    "Start Left Offset": start,
                    "Start Right Offset": start,
                    "End Left Offset": end,
                    "End Right Offset": end,
                },
            )
            new_faces = g.boolean("OR", bevel["Edge Face"], bevel["Vertex Face"], name=f"Bevel Faces {label}")[0]
            return g.store(
                bevel["Mesh"],
                "et_face_group",
                FACE_BEVEL,
                domain="FACE",
                data_type="INT",
                selection=new_faces,
                name=f"Group Bevel {label}",
            )[0]

        # Mesh Bevel works on one core, and a text is many bodies that do not touch. Each island of the mesh is
        # an element of a For Each zone, so the bodies are bevelled side by side on the worker threads
        # (docs/03 "Bevel, side by side"). An element is an instance: it is realized for the fields of this
        # group, which read the mesh itself.
        bodies = g.node(
            "GeometryNodeSplitToInstances",
            "Bodies",
            props={"domain": "FACE"},
            inputs={
                "Geometry": gi["Mesh"],
                "Group ID": g.node("GeometryNodeInputMeshIsland", "Island")["Island Index"],
            },
        )
        in_order = g.node(
            "GeometryNodeSortElements",
            "Bodies in Order",
            props={"domain": "INSTANCE"},
            inputs={"Geometry": bodies["Instances"], "Sort Weight": bodies["Group ID"]},
        )[0]
        zone_in, zone_out = g.for_each("Each Body", in_order, ("Mesh",))
        one = g.node("GeometryNodeRealizeInstances", "Body of this Round", inputs={"Geometry": zone_in["Element"]})[0]
        ring = bevel_loop(one, front_edges, profile["Profile"], "Front")
        ring = bevel_loop(ring, back_edges, profile["Profile Mirrored"], "Back")
        g.set_input(zone_out, "Mesh", ring)
        body = g.switch("GEOMETRY", gi["Bevel"], gi["Mesh"], zone_out["Mesh"], name="Use Bevel")[0]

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
    g.set_output("Profile", profile["Profile"])
    g.set_output("Segments", profile["Segments"])
    g.set_output("Profile Length", profile["Length"])
    return g.finish()
