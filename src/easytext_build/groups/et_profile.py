"""Edge profile presets: a profile curve in the unit square for the "Profile" input of Mesh Bevel.

Mesh Bevel (5.2) takes a curve from (0, 1) to (1, 0): the start lies on one face at the bevel offset, the end on the
other face, and the curve replaces the round arc. Measured on 5.2.0 (see docs/03-development.md): an empty geometry
keeps the Shape behaviour, Blender does not normalise the curve, and it is resampled evenly by length to
Segments + 1 points, so the corners of a step profile only stay sharp when Segments is a multiple of the step count;
this group rounds Segments up for the step presets.

One Menu Switch selects the curve (a menu socket accepts exactly one Menu Switch; a second one invalidates the
links), so every preset carries its facts as a point attribute `et_profile` = (length, segment multiple, flags) that
is read back after the switch. Round is a tagged quarter circle inside and an empty geometry at the output.

The named mouldings (Bullnose, Bead, Cavetto, Scotia, Roman Ogee, ...; order 21) are point lists in
`easytext_build.mouldings`, shared with `verify` and the unit tests: each comes in as one Index Switch that holds its
points (equal chords, so Mesh Bevel's sampling by point index is sampling by length) and a Points node that reads
them per index.
"""

import math

from .. import mouldings
from ..core import GroupBuilder

NAME = ".ET Profile"
PROFILE_TYPES = mouldings.PROFILE_TYPES  # menu order; the mouldings themselves are point lists in that module
TYPE_DESCRIPTION = (
    "Edge shape: Round (uses Profile), Chamfer, Cove, Ogee, the steps, the named mouldings (Bullnose, Bead, Cavetto, "
    "Scotia, Roman Ogee, ...) or a Custom curve object."
)
CURVE_DESCRIPTION = (
    "For Profile Type Custom: a curve object drawn in XY from the top-left to the bottom-right; scaled to fit."
)
ARC_RESOLUTION = 16  # points per quarter arc of a node-built preset (equal chords: index and length sampling agree)
CUSTOM_RESOLUTION = 64  # points of the normalised custom curve
QUARTER = math.pi / 2  # length of a quarter circle with radius 1 (round, cove) and of the ogee (two of radius 0.5)
FACTS_ATTR = "et_profile"  # (length in the unit square, segment multiple, flags: 1 = round, 2 = custom missing)
FLAG_ROUND, FLAG_MISSING = 1.0, 2.0


def _polyline(g: GroupBuilder, name: str, count: int, position):
    """A poly curve through `count` points whose positions come from the field `position` (per index)."""
    points = g.node("GeometryNodePoints", f"{name} Points", inputs={"Count": count, "Position": position})["Points"]
    order = g.node("GeometryNodeInputIndex", f"{name} Order")[0]
    return g.node("GeometryNodePointsToCurves", name, inputs={"Points": points, "Weight": order})["Curves"]


def _fixed_polyline(g: GroupBuilder, name: str, points):
    """A poly curve through the fixed `points` (x, y): one Index Switch holds them, a Points node of that count reads
    them per index (the mouldings of easytext_build.mouldings come in this way)."""
    index = g.node("GeometryNodeInputIndex", f"{name} Index")[0]
    position = g.index_switch("VECTOR", index, [(x, y, 0.0) for x, y in points], name=f"{name} Position")[0]
    return _polyline(g, name, len(points), position)


def _stairs(g: GroupBuilder, name: str, steps: int):
    """Stair profile with `steps` equal steps: (0,1) -> ... -> (1,0), 2 * steps + 1 points, corners on the grid."""
    h = 1.0 / steps
    index = g.node("GeometryNodeInputIndex", f"{name} Index")[0]
    half = g.math("MULTIPLY", index, 0.5, name=f"{name} k/2")[0]
    x = g.math("MULTIPLY", g.math("CEIL", half, name=f"{name} Ceil")[0], h, name=f"{name} X")[0]
    drop = g.math("MULTIPLY", g.math("FLOOR", half, name=f"{name} Floor")[0], h, name=f"{name} Drop")[0]
    y = g.math("SUBTRACT", 1.0, drop, name=f"{name} Y")[0]
    return _polyline(g, name, 2 * steps + 1, g.combine_xyz(x, y, 0.0, name=f"{name} Point")[0])


def _arc(g: GroupBuilder, name: str, start, middle, end):
    return g.node(
        "GeometryNodeCurveArc",
        name,
        props={"mode": "POINTS"},
        inputs={"Resolution": ARC_RESOLUTION, "Start": start, "Middle": middle, "End": end},
    )["Curve"]


def _ogee(g: GroupBuilder):
    """S-curve: convex quarter arc (centre 0, 0.5) from (0,1) to (0.5,0.5), then a concave one (centre 1, 0.5) to (1,0).

    Tangent to the cap at the start, smooth in the middle, meets the side face at a right angle (cyma recta)."""
    n = ARC_RESOLUTION
    index = g.node("GeometryNodeInputIndex", "Ogee Index")[0]
    t = g.math("DIVIDE", index, float(n), name="Ogee t")[0]  # 0..2 over the two arcs
    first = g.compare("LESS_EQUAL", t, 1.0, name="Ogee First Arc")[0]
    a1 = g.math("MULTIPLY", t, QUARTER, name="Ogee Angle 1")[0]
    sin1 = g.math("SINE", a1, name="Ogee sin 1")[0]
    cos1 = g.math("COSINE", a1, name="Ogee cos 1")[0]
    x1 = g.math("MULTIPLY", sin1, 0.5, name="Ogee X1")[0]
    y1 = g.math("ADD", 0.5, g.math("MULTIPLY", cos1, 0.5, name="Ogee Y1 arc")[0], name="Ogee Y1")[0]
    a2 = g.math("MULTIPLY", g.math("SUBTRACT", t, 1.0, name="Ogee t - 1")[0], QUARTER, name="Ogee Angle 2")[0]
    sin2 = g.math("SINE", a2, name="Ogee sin 2")[0]
    cos2 = g.math("COSINE", a2, name="Ogee cos 2")[0]
    x2 = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", cos2, 0.5, name="Ogee X2 arc")[0], name="Ogee X2")[0]
    y2 = g.math("SUBTRACT", 0.5, g.math("MULTIPLY", sin2, 0.5, name="Ogee Y2 arc")[0], name="Ogee Y2")[0]
    point = g.switch(
        "VECTOR",
        first,
        g.combine_xyz(x2, y2, 0.0, name="Ogee Point 2")[0],
        g.combine_xyz(x1, y1, 0.0, name="Ogee Point 1")[0],
        name="Ogee Point",
    )[0]
    return _polyline(g, "Ogee", 2 * n + 1, point)


def build():
    g = GroupBuilder(
        NAME,
        description="Bevel edge profile as a curve in the unit square for Mesh Bevel's Profile input; empty = round.",
    )
    g.input("Profile Type", "menu", description=TYPE_DESCRIPTION)
    g.input("Profile Curve", "object", description=CURVE_DESCRIPTION)
    g.input("Segments", "int", 3, min=1, max=16, description="Requested bevel segments.")
    g.output("Profile", "geometry", description="Profile curve for Mesh Bevel; empty for Round.")
    g.output(
        "Profile Mirrored",
        "geometry",
        description="The same profile mirrored across the diagonal, for the loop that Mesh Bevel runs the other way.",
    )
    g.output("Segments", "int", description="Segments, rounded up for the step presets so the corners stay sharp.")
    g.output("Length", "float", description="Length of the profile in the unit square (Round: quarter circle).")
    g.menu_default("Profile Type", "Round")

    def tagged(curve, name: str, length, multiple: float = 1.0, flags: float = 0.0):
        facts = g.combine_xyz(length, multiple, flags, name=f"{name} Facts")[0]
        return g.store(curve, FACTS_ATTR, facts, data_type="FLOAT_VECTOR", name=f"Tag {name}")[0]

    # ------------------------------------------------------------------ preset curves, all from (0,1) to (1,0)
    with g.frame("Presets"):
        c = math.cos(math.pi / 4)
        start, end = (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)
        # Round is only a carrier for its facts: the output becomes empty and Mesh Bevel keeps its Shape arc.
        round_arc = tagged(_arc(g, "Round", start, (c, c, 0.0), end), "Round", QUARTER, flags=FLAG_ROUND)
        chamfer = g.node("GeometryNodeCurvePrimitiveLine", "Chamfer", inputs={"Start": start, "End": end})["Curve"]
        chamfer = tagged(chamfer, "Chamfer", math.sqrt(2.0))
        cove = tagged(_arc(g, "Cove", start, (1.0 - c, 1.0 - c, 0.0), end), "Cove", QUARTER)  # centre (1,1)
        ogee = tagged(_ogee(g), "Ogee", QUARTER)
        step = tagged(_stairs(g, "Step", 2), "Step", 2.0, multiple=4.0)
        double_step = tagged(_stairs(g, "Double Step", 4), "Double Step", 2.0, multiple=8.0)

    # ------------------------------------------------------------------ the named mouldings, fixed point lists
    with g.frame("Mouldings"):
        shaped = {
            name: tagged(_fixed_polyline(g, name, points), name, mouldings.length(points), multiple)
            for name, (points, multiple) in mouldings.MOULDINGS.items()
        }

    # ------------------------------------------------------------------ custom curve object -> unit square
    with g.frame("Custom"):
        gi = g.inputs("Profile Curve")
        info = g.node(
            "GeometryNodeObjectInfo",
            "Profile Object",
            props={"transform_space": "ORIGINAL"},
            inputs={"Object": gi["Profile Curve"]},
        )
        parts = g.node("GeometryNodeSeparateComponents", "Components", inputs={"Geometry": info["Geometry"]})
        from_mesh = g.node("GeometryNodeMeshToCurve", "Edges to Curve", inputs={"Mesh": parts["Mesh"]})["Curve"]
        curve = g.node("GeometryNodeJoinGeometry", "Custom Curve", inputs={"Geometry": [parts["Curve"], from_mesh]})[0]
        resampled = g.node(
            "GeometryNodeResampleCurve", "Resample Custom", inputs={"Curve": curve, "Count": CUSTOM_RESOLUTION}
        )["Curve"]
        # Bound Box pads a curve by its point radius (1.0 on curve objects, measured on 5.2.0): drop it first.
        resampled = g.node("GeometryNodeSetCurveRadius", "Drop Radius", inputs={"Curve": resampled, "Radius": 0.0})[
            "Curve"
        ]
        bbox = g.node("GeometryNodeBoundBox", "Custom Bounds", inputs={"Geometry": resampled})
        bmin = g.separate_xyz(bbox["Min"], name="Custom Min")
        bmax = g.separate_xyz(bbox["Max"], name="Custom Max")

        def inverse_extent(axis: str):
            extent = g.math("SUBTRACT", bmax[axis], bmin[axis], name=f"Custom Extent {axis}")[0]
            safe = g.math("MAXIMUM", extent, 0.000001, name=f"Extent {axis} Safe")[0]
            return g.math("DIVIDE", 1.0, safe, name=f"1 / Extent {axis}")[0]

        moved = g.node(
            "GeometryNodeTransform",
            "To Origin",
            inputs={"Geometry": resampled, "Translation": g.vmath("SCALE", bbox["Min"], scale=-1.0, name="-Min")[0]},
        )[0]
        unit = g.node(
            "GeometryNodeTransform",
            "To Unit Square",
            inputs={
                "Geometry": moved,
                "Scale": g.combine_xyz(inverse_extent("X"), inverse_extent("Y"), 0.0, name="Unit Scale")[0],
            },
        )[0]
        # Direction does not matter: Mesh Bevel takes the end nearest (0, 1) as the start (measured on 5.2.0).
        oriented = unit
        custom_length = g.node("GeometryNodeCurveLength", "Custom Length", inputs={"Curve": oriented})["Length"]
        custom = tagged(oriented, "Custom", custom_length)
        # Without an object the custom branch hands over the round carrier with the "missing" flag set.
        no_object = g.node(
            "FunctionNodeCompare",
            "No Profile Curve",
            props={"data_type": "OBJECT", "operation": "EQUAL"},
            inputs={"A": gi["Profile Curve"]},
        )[0]
        missing_arc = tagged(
            _arc(g, "Missing", start, (c, c, 0.0), end), "Missing", QUARTER, flags=FLAG_ROUND + FLAG_MISSING
        )
        custom = g.switch("GEOMETRY", no_object, custom, missing_arc, name="Custom or Missing")[0]

    # ------------------------------------------------------------------ selection and the facts it carries
    with g.frame("Select"):
        gi = g.inputs("Profile Type", "Segments", label="Select")
        curves = {
            "Round": round_arc,
            "Chamfer": chamfer,
            "Cove": cove,
            "Ogee": ogee,
            "Step": step,
            "Double Step": double_step,
            **shaped,
            "Custom": custom,
        }
        assert set(curves) == set(PROFILE_TYPES), set(curves) ^ set(PROFILE_TYPES)
        selected = g.menu(
            "Profile Type",
            {name: curves[name] for name in PROFILE_TYPES},
            type="GEOMETRY",
            select=gi["Profile Type"],
        )[0]
        facts = g.separate_xyz(
            g.node(
                "GeometryNodeAttributeStatistic",
                "Profile Facts",
                props={"data_type": "FLOAT_VECTOR", "domain": "POINT"},
                inputs={
                    "Geometry": selected,
                    "Attribute": g.named(FACTS_ATTR, "FLOAT_VECTOR", name="Facts")["Attribute"],
                },
            )["Max"],
            name="Facts XYZ",
        )
        length, multiple, flags = facts["X"], facts["Y"], facts["Z"]
        multiple = g.math("MAXIMUM", multiple, 1.0, name="Multiple (min 1)")[0]
        quotient = g.math("DIVIDE", gi["Segments"], multiple, name="Segments / Multiple")[0]
        adjusted = g.math("MULTIPLY", g.math("CEIL", quotient, name="Ceil")[0], multiple, name="Adjusted Segments")[0]
        is_round = g.compare("GREATER_EQUAL", g.math("MODULO", flags, 2.0, name="Round Flag")[0], 1.0, name="Is Round")[
            0
        ]
        missing = g.compare("GREATER_EQUAL", flags, FLAG_MISSING, name="Custom Missing")[0]
        empty = g.node("GeometryNodeJoinGeometry", "Empty")[0]
        profile = g.switch("GEOMETRY", is_round, selected, empty, name="Profile or Empty")[0]

    with g.frame("Mirror"):
        # Mesh Bevel runs the profile from one face to the other in the direction of its edge loop; the back cap
        # loop runs opposite to the front one, so an asymmetric profile would flip there. (x, y) -> (y, x) plus a
        # reversal keeps the start at (0, 1) and gives the back loop the same look as the front.
        pos = g.separate_xyz(g.node("GeometryNodeInputPosition", "Profile Position")[0], name="Profile XYZ")
        swapped = g.node(
            "GeometryNodeSetPosition",
            "Swap Axes",
            inputs={"Geometry": selected, "Position": g.combine_xyz(pos["Y"], pos["X"], 0.0, name="Swapped")[0]},
        )[0]
        mirrored = g.node("GeometryNodeReverseCurve", "Mirrored Profile", inputs={"Curve": swapped})["Curve"]
        mirrored = g.switch("GEOMETRY", is_round, mirrored, empty, name="Mirrored or Empty")[0]

    with g.frame("Warning"):
        shown = g.node(
            "GeometryNodeWarning",
            "Warn Profile",
            inputs={"Show": missing, "Message": "Profile Type Custom needs a Profile Curve object; using Round."},
            props={"warning_type": "INFO"},
        )["Show"]
        profile = g.switch("GEOMETRY", shown, profile, profile, name="Profile")[0]
    g.set_output("Profile", profile)
    g.set_output("Profile Mirrored", mirrored)
    g.set_output("Segments", adjusted)
    g.set_output("Length", length)
    return g.finish()
