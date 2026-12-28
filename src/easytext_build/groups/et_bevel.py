"""Bevel the front and back edge loops with Mesh Bevel; outputs the effective radius for the UVs.

The edge profile comes from .ET Profile: Round keeps Mesh Bevel's own arc (Shape = the Profile factor), every other
type feeds a profile curve into Mesh Bevel's Profile input and may round Segments up (step presets)."""

from ..core import GroupBuilder
from . import et_profile
from .et_solid import FACE_BACK, FACE_BEVEL, FACE_FRONT

NAME = ".ET Bevel"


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
                # The four end offsets default to 0.1 and override "Offset": set all of them to the radius.
                inputs={
                    "Mesh": mesh,
                    "Selection": edges,
                    "Offset": r_clamped,
                    "Segments": profile["Segments"],
                    "Shape": gi["Profile"],
                    "Profile": curve,
                    "Start Left Offset": r_clamped,
                    "Start Right Offset": r_clamped,
                    "End Left Offset": r_clamped,
                    "End Right Offset": r_clamped,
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

        ring = bevel_loop(gi["Mesh"], front_edges, profile["Profile"], "Front")
        ring = bevel_loop(ring, back_edges, profile["Profile Mirrored"], "Back")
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
    g.set_output("Profile", profile["Profile"])
    g.set_output("Segments", profile["Segments"])
    g.set_output("Profile Length", profile["Length"])
    return g.finish()
