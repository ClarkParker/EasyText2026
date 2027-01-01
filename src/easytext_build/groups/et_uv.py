"""UVMap: planar caps, sides and bevel as one continuous band (U = contour length, V = arc length).

V across a bevel is the arc length along the edge profile. With the round profile it is the circular arc, computed
from the depth coordinate; with a profile curve (.ET Profile) it is looked up in a table of profile points sampled
like Mesh Bevel samples them (16 per segment, so every bevel vertex hits a table point). Mesh Bevel places profile
point (x, y) at the inner point plus r * (x along the cap normal, y along the wall normal), measured on 5.2.0: the
profile starts on the wall at (0, 1) and ends on the cap at (1, 0), a vertex's distance to the cap is r (1 - x) and
to the wall r (1 - y). The table therefore stores (1 - x, 1 - y) with the arc length from the cap end, and a bevel
vertex is looked up by its distance to the cap plane and to the wall it came from, both in units of r. The wall
distance only breaks ties, scaled down by WALL_WEIGHT: it matters on the risers of the step profiles, where several
points share one cap distance, and it is not exact inside the patches Mesh Bevel builds at outline corners. .ET Bevel
runs the back cap loop with the mirrored profile, so one table serves both caps. The bevel zone includes its
boundary planes (z = w and z = Depth - w, with a small tolerance): a profile with a shoulder along the wall (a piece
at x = 0, as in Bullnose or Cavetto) puts whole rings on that plane, and they need the table lookup by wall distance,
not the wall's end value (order 21).

.ET Bevel narrows the bevel at sharp corners and in thin strokes: there r is the width of that vertex (corner_width
in et_bevel), read from the limit the bevel vertices carry. Positions are measured in units of that width, V stays in
units of the radius, and the wall between the two bevels is spread over the same V range everywhere: every ring
of the bevel is one V line along the whole contour, so the band stays a rectangle."""

import math

from ..core import GroupBuilder
from .et_bevel import corner_width
from .et_solid import FACE_BACK, FACE_FRONT, FACE_SIDE

NAME = ".ET Text UV"
TABLE_PER_SEGMENT = 16  # table points per bevel segment: Mesh Bevel's samples fall exactly on table points
WALL_WEIGHT = 0.05  # weight of the wall distance in the lookup; the cap distance decides, the wall breaks ties
ZONE_EPSILON = 0.002  # a vertex this share of w below the bevel's boundary plane is still in the bevel zone


def build():
    g = GroupBuilder(NAME, description="Writes the UV map 'UVMap' on face corners.")
    g.input("Mesh", "geometry")
    g.input("UV", "bool", True, description="Off: the mesh passes through unchanged.")
    g.input("Depth", "float", 0.1, min=0.0, max=10.0, subtype="DISTANCE")
    g.input("Radius", "float", 0.0, min=0.0, max=1.0, subtype="DISTANCE", description="Effective bevel radius.")
    g.input("Reference", "geometry", description="The solid before the bevel; its walls locate the bevel vertices.")
    g.input("Profile", "geometry", description="Profile curve of the bevel in the unit square; empty = round arc.")
    g.input(
        "Profile Length",
        "float",
        math.pi / 2,
        min=0.0,
        max=100.0,
        description="Length of the profile in the unit square.",
    )
    g.input("Segments", "int", 3, min=1, max=128, description="Bevel segments actually used.")
    g.input("Normalize to Text", "bool", True)
    g.input("Scale", "float", 1.0, min=0.0001, max=1000.0)
    g.output("Mesh", "geometry")

    with g.frame("Scale"):
        gi = g.inputs("Mesh", "Normalize to Text", "Scale")
        bbox = g.node("GeometryNodeBoundBox", "Text Bounds", inputs={"Geometry": gi["Mesh"]})
        bmin = g.separate_xyz(bbox["Min"], name="Bounds Min")
        bmax = g.separate_xyz(bbox["Max"], name="Bounds Max")
        extent = g.math(
            "MAXIMUM",
            g.math("SUBTRACT", bmax["X"], bmin["X"], name="Width")[0],
            g.math("SUBTRACT", bmax["Y"], bmin["Y"], name="Height")[0],
            name="Extent",
        )[0]
        norm_scale = g.math(
            "DIVIDE", 1.0, g.math("MAXIMUM", extent, 0.000001, name="Extent Safe")[0], name="1 / Extent"
        )[0]
        uv_factor = g.math(
            "MULTIPLY",
            g.switch("FLOAT", gi["Normalize to Text"], 1.0, norm_scale, name="Normalize")[0],
            gi["Scale"],
            name="UV Factor",
        )[0]

    with g.frame("Caps"):
        position = g.node("GeometryNodeInputPosition", "Position")[0]
        pos_xyz = g.separate_xyz(position, name="Position XYZ")
        cap_uv = g.combine_xyz(
            g.math("MULTIPLY", g.math("SUBTRACT", pos_xyz["X"], bmin["X"], name="X - Min")[0], uv_factor, name="Cap U")[
                0
            ],
            g.math("MULTIPLY", g.math("SUBTRACT", pos_xyz["Y"], bmin["Y"], name="Y - Min")[0], uv_factor, name="Cap V")[
                0
            ],
            0.0,
            name="Cap UV",
        )[0]

    with g.frame("Profile Table"):
        gi = g.inputs("Profile", "Profile Length", "Segments", label="Profile")
        length = gi["Profile Length"]
        table_count = g.math(
            "ADD",
            g.math("MULTIPLY", gi["Segments"], TABLE_PER_SEGMENT, name="16 x Segments")[0],
            1.0,
            name="Table Count",
        )[0]
        dense = g.node(
            "GeometryNodeResampleCurve", "Dense Profile", inputs={"Curve": gi["Profile"], "Count": table_count}
        )["Curve"]
        # the profile starts on the wall and ends on the cap: arc length from the cap end = L - s
        s_from_wall = g.node("GeometryNodeSplineParameter", "Arc Length")["Length"]
        dense = g.store(dense, "et_s", g.math("SUBTRACT", length, s_from_wall, name="L - s")[0], name="Store et_s")[0]
        points = g.node(
            "GeometryNodeCurveToPoints", "Profile Points", props={"mode": "EVALUATED"}, inputs={"Curve": dense}
        )["Points"]
        s_attr = g.named("et_s", name="et_s")["Attribute"]
        cap_n = g.math("SUBTRACT", 1.0, pos_xyz["X"], name="1 - x")[0]
        wall_n = g.math(
            "MULTIPLY", g.math("SUBTRACT", 1.0, pos_xyz["Y"], name="1 - y")[0], WALL_WEIGHT, name="Wall Weighted"
        )[0]
        table = g.node(
            "GeometryNodeSetPosition",
            "Profile Table",
            inputs={"Geometry": points, "Position": g.combine_xyz(cap_n, wall_n, 0.0, name="Table Position")[0]},
        )[0]
        profile_points = g.node(
            "GeometryNodeAttributeDomainSize",
            "Profile Size",
            props={"component": "CURVE"},
            inputs={"Geometry": gi["Profile"]},
        )["Point Count"]
        has_profile = g.compare("GREATER_THAN", profile_points, 0, data_type="INT", name="Has Profile")[0]

    with g.frame("Band V"):
        gi = g.inputs("Depth", "Radius", "Reference", label="Band V")
        z = pos_xyz["Z"]
        r, depth = gi["Radius"], gi["Depth"]
        w = corner_width(g, r)  # the bevel width at this vertex: r, less at a limited corner
        w_safe = g.math("MAXIMUM", w, 0.000001, name="Width Safe")[0]
        quarter = g.math("MULTIPLY", r, length, name="Profile Arc")[0]  # r * pi/2 for the round profile
        # the side faces are one quad strip between the two bevel rings, so no side-only vertex lies near a plane
        w_zone = g.math("MULTIPLY", w, 1.0 + ZONE_EPSILON, name="w + eps")[0]
        in_back = g.compare("LESS_EQUAL", z, w_zone, name="In Back Bevel")[0]
        front_start = g.math("SUBTRACT", depth, w, name="Depth - w")[0]
        in_front = g.compare(
            "GREATER_EQUAL", z, g.math("SUBTRACT", depth, w_zone, name="Depth - w - eps")[0], name="In Front Bevel"
        )[0]
        side_len = g.math("SUBTRACT", depth, g.math("MULTIPLY", r, 2.0, name="2r")[0], name="Depth - 2r")[0]
        # profile curve: arc length from the cap end, looked up by (distance to the cap, distance to the wall) / w
        ref_group = g.named("et_face_group", "INT", name="Reference Face Group")["Attribute"]
        walls = g.node(
            "GeometryNodeSeparateGeometry",
            "Reference Walls",
            props={"domain": "FACE"},
            inputs={
                "Geometry": gi["Reference"],
                "Selection": g.compare("EQUAL", ref_group, FACE_SIDE, data_type="INT", name="Is Wall")[0],
            },
        )["Selection"]
        # distance to the wall plane, not to the finite wall face: at concave outline corners the nearest point is
        # the corner edge, so the plain distance would be too long; projecting onto the wall normal gives r (1 - y)
        nearest_wall = g.node(
            "GeometryNodeProximity",
            "Nearest Wall Point",
            props={"target_element": "FACES"},
            inputs={"Geometry": walls, "Sample Position": position},
        )["Position"]
        wall_normal = g.node(
            "GeometryNodeSampleNearestSurface",
            "Wall Normal",
            props={"data_type": "FLOAT_VECTOR"},
            inputs={
                "Mesh": walls,
                "Value": g.node("GeometryNodeInputNormal", "Wall Normals")["Normal"],
                "Sample Position": position,
            },
        )["Value"]
        to_wall = g.vmath("SUBTRACT", position, nearest_wall, name="To Wall")[0]
        wall_dist = g.math(
            "ABSOLUTE",
            g.vmath("DOT_PRODUCT", to_wall, wall_normal, name="Plane Distance")["Value"],
            name="Wall Distance",
        )[0]
        wn = g.math(
            "MULTIPLY", g.math("DIVIDE", wall_dist, w_safe, name="Wall / w")[0], WALL_WEIGHT, name="Wall Lookup"
        )[0]
        zn_front = g.math("DIVIDE", g.math("SUBTRACT", depth, z, name="Depth - z")[0], w_safe, name="Front Cap / w")[0]
        zn_back = g.math("DIVIDE", z, w_safe, name="Back Cap / w")[0]
        zn = g.switch("FLOAT", in_front, zn_back, zn_front, name="Cap / w")[0]
        nearest = g.node(
            "GeometryNodeSampleNearest",
            "Nearest Profile Point",
            inputs={"Geometry": table, "Sample Position": g.combine_xyz(zn, wn, 0.0, name="Lookup")[0]},
        )["Index"]
        s_cap = g.sample_index(table, s_attr, nearest, name="Arc from Cap")[0]
        v_back_profile = g.math("MULTIPLY", r, s_cap, name="V Back Profile")[0]
        v_front_profile = g.math(
            "ADD",
            g.math("ADD", quarter, side_len, name="Arc + Side")[0],
            g.math("MULTIPLY", r, g.math("SUBTRACT", length, s_cap, name="L - Arc")[0], name="Front Arc Profile")[0],
            name="V Front Profile",
        )[0]
        # round profile: circular arc from the depth coordinate alone
        back_ratio = g.math("DIVIDE", g.math("SUBTRACT", w, z, name="w - z")[0], w_safe, name="Back Ratio")[0]
        back_clamped = g.math("MINIMUM", g.math("MAXIMUM", back_ratio, 0.0, name="Back ≥ 0")[0], 1.0, name="Back ≤ 1")[
            0
        ]
        back_t = g.math("ARCSINE", back_clamped, name="Back Angle")[0]
        v_back = g.math(
            "MULTIPLY", r, g.math("SUBTRACT", math.pi / 2, back_t, name="90° - Back")[0], name="V Back Bevel"
        )[0]
        # the wall between the bevels is Depth - 2w long here and takes the V range Depth - 2r like everywhere
        wall_len = g.math(
            "MAXIMUM",
            g.math("SUBTRACT", depth, g.math("MULTIPLY", w, 2.0, name="2w")[0], name="Depth - 2w")[0],
            0.000001,
            name="Wall Length",
        )[0]
        along_wall = g.math("DIVIDE", g.math("SUBTRACT", z, w, name="z - w")[0], wall_len, name="Along Wall")[0]
        v_side = g.math("ADD", quarter, g.math("MULTIPLY", along_wall, side_len, name="Wall V")[0], name="V Side")[0]
        front_ratio = g.math(
            "DIVIDE", g.math("SUBTRACT", z, front_start, name="z - (Depth - w)")[0], w_safe, name="Front Ratio"
        )[0]
        front_clamped = g.math(
            "MINIMUM", g.math("MAXIMUM", front_ratio, 0.0, name="Front ≥ 0")[0], 1.0, name="Front ≤ 1"
        )[0]
        front_t = g.math("ARCSINE", front_clamped, name="Front Angle")[0]
        v_front = g.math(
            "ADD",
            g.math("ADD", quarter, side_len, name="Quarter + Side")[0],
            g.math("MULTIPLY", r, front_t, name="Front Arc")[0],
            name="V Front Bevel",
        )[0]
        v_back = g.switch("FLOAT", has_profile, v_back, v_back_profile, name="V Back")[0]
        v_front = g.switch("FLOAT", has_profile, v_front, v_front_profile, name="V Front")[0]
        v = g.switch(
            "FLOAT",
            in_front,
            g.switch("FLOAT", in_back, v_side, v_back, name="Back or Side")[0],
            v_front,
            name="Band V",
        )[0]

    with g.frame("Band U (Seam)"):
        gi = g.inputs("Mesh")
        u = g.named("et_u", name="U")["Attribute"]
        loop_len = g.named("et_loop_len", name="Loop Length")["Attribute"]
        index = g.node("GeometryNodeInputIndex", "Corner Index")[0]
        corner_face = g.node("GeometryNodeFaceOfCorner", "Face of Corner", inputs={"Corner Index": index})["Face Index"]
        corner_us = []
        for k in range(4):
            ck = g.node(
                "GeometryNodeCornersOfFace", f"Corner {k}", inputs={"Face Index": corner_face, "Sort Index": k}
            )["Corner Index"]
            corner_us.append(g.sample_index(gi["Mesh"], u, ck, domain="CORNER", name=f"U of Corner {k}")[0])
        u_min, u_max = corner_us[0], corner_us[0]
        for i, cu in enumerate(corner_us[1:], start=1):
            u_min = g.math("MINIMUM", u_min, cu, name=f"Min {i}")[0]
            u_max = g.math("MAXIMUM", u_max, cu, name=f"Max {i}")[0]
        half = g.math("MULTIPLY", loop_len, 0.5, name="Half Loop")[0]
        wraps = g.compare(
            "GREATER_THAN", g.math("SUBTRACT", u_max, u_min, name="Face U Span")[0], half, name="Face Wraps"
        )[0]
        low_side = g.compare("LESS_THAN", u, half, name="Low Side")[0]
        shift = g.boolean("AND", wraps, low_side, name="Shift Corner")[0]
        u_fixed = g.switch("FLOAT", shift, u, g.math("ADD", u, loop_len, name="U + Loop")[0], name="U Unwrapped")[0]

    with g.frame("Store UV"):
        gi = g.inputs("Mesh")
        band_uv = g.combine_xyz(
            g.math("MULTIPLY", u_fixed, uv_factor, name="Band U Scaled")[0],
            g.math("MULTIPLY", v, uv_factor, name="Band V Scaled")[0],
            0.0,
            name="Band UV",
        )[0]
        face_group = g.named("et_face_group", "INT", name="Face Group")["Attribute"]
        is_front = g.compare("EQUAL", face_group, FACE_FRONT, data_type="INT", name="Is Front")[0]
        is_back = g.compare("EQUAL", face_group, FACE_BACK, data_type="INT", name="Is Back")[0]
        is_cap = g.boolean("OR", is_front, is_back, name="Is Cap")[0]
        uv = g.switch("VECTOR", is_cap, band_uv, cap_uv, name="UV")[0]
        with_uv = g.store(gi["Mesh"], "UVMap", uv, domain="CORNER", data_type="FLOAT2", name="Store UVMap")[0]

    with g.frame("Bypass"):
        gi = g.inputs("UV", "Mesh", label="Bypass")
        result = g.switch("GEOMETRY", gi["UV"], gi["Mesh"], with_uv, name="Use UV")[0]
    g.set_output("Mesh", result)
    return g.finish()
