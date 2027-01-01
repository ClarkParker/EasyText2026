"""Closed solid: fill, transfer attributes, back face + extrusion, face groups.

Fill Mode Grid (orders 25 and 26): the caps are rebuilt as small quads behind the bevel, by `.ET Dense Caps`.
This group prepares that: it works out the cell (the line height over Grid Cells, grown when the whole text
would need more than MAX_CELLS cells) and cuts the outline to it before the fill, so the side walls, the bevel
strips and the caps' edges all share those points and the dense caps meet the bevel without a T-junction.

The cut points keep clear of every convex corner by the bevel's reach there (Bevel Width times |tan(turn / 2)|,
the distance the corner's vertex moves along the outline when the bevel sets the cap's edge inwards): a cut point
inside that reach would end up behind the moved corner, the cap's edge would fold back over it, and the cap
would cover the letter's counters (seen on "E" at Bevel Width 0.03 with a cell of 0.019). A concave corner's
vertex moves around the corner instead and folds nothing, so no gap is kept there. Subdivide Curve cuts
uniformly, so the new points are moved afterwards into the free part of their segment; their et_u (wrap-aware)
and bevel limit are interpolated again at the new place, the letter data is constant along a segment anyway.
The outputs Cell and Grid tell the later stage what to do."""

from .. import materials
from ..core import GroupBuilder
from . import et_outline

NAME = ".ET Solid"
FILL_MODES = ("N-gons", "Triangles", "Grid")  # Grid: the dense caps of order 26 (docs/08 §3i), on the n-gon fill
# At most this many cells over the bounds of the whole text (its width times its height over the cell squared):
# the cell grows when Grid Cells would ask for more, which keeps the fill fast on a long line.
MAX_CELLS = 200000.0
GRID_CELLS_DESCRIPTION = (
    "Grid fill: cells over the height of a line. The cell grows when the whole text would need more than "
    "200 000 cells, so a long line stays fast."
)
FACE_SIDE, FACE_FRONT, FACE_BACK, FACE_BEVEL = 0, 1, 2, 3
# Letters that touch at one point (w and v of the built-in font) must stay separate solids (order 9): the fill
# runs per letter (Fill Curve's Group ID), and the weld that closes each solid runs per letter too, by lifting
# every letter by its index times this distance for the weld and setting it back after. Far above the weld
# distance (0.00001), far below any letter's height, and small enough that the float arithmetic is exact.
LETTER_LIFT = 0.001
REACH_MARGIN = 1.05  # the cut keeps this share more than the bevel's reach from a corner
BEVEL_WIDTH_DESCRIPTION = (
    "Grid fill: the bevel's width (0 when off); the outline's cut points keep clear of each corner by its reach."
)


def build():
    description = "Fill the outlines and extrude them into a closed mesh; et_face_group: 0 side, 1 front, 2 back."
    g = GroupBuilder(NAME, description=description)
    g.input("Curves", "geometry")
    g.input("Depth", "float", 0.1, min=0.0, max=10.0, subtype="DISTANCE")
    g.input("Fill Mode", "menu")
    g.input("Fill Rule", "menu")
    g.input("Front Material", "material", materials.ensure("ET Front"))
    g.input("Grid Cells", "int", 48, min=2, max=200, description=GRID_CELLS_DESCRIPTION)
    g.input("Bevel Width", "float", 0.0, min=0.0, max=1.0, subtype="DISTANCE", description=BEVEL_WIDTH_DESCRIPTION)
    g.output("Mesh", "geometry")
    g.output("Cell", "float", description="Grid fill: the edge of a cell (the line height over Grid Cells, capped).")
    g.output("Grid", "bool", description="True when Fill Mode is Grid: .ET Dense Caps then rebuilds the caps.")
    g.menu_default("Fill Mode", "N-gons")
    g.menu_default("Fill Rule", "Even-Odd")

    position = g.node("GeometryNodeInputPosition", "Position")[0]
    index = g.node("GeometryNodeInputIndex", "Index")[0]

    with g.frame("Mode"):
        gi = g.inputs("Fill Mode", label="Mode")
        # The three fill modes are this group's own menu (the Grid mode is not Fill Curve's): one Menu Switch
        # defines the items (two on one socket would clash), an Index Switch picks the Fill Curve node of the
        # mode and evaluates only that branch.
        mode = g.menu("Fill Mode", {name: i for i, name in enumerate(FILL_MODES)}, type="INT", select=gi["Fill Mode"])[
            0
        ]
        is_grid = g.compare("EQUAL", mode, FILL_MODES.index("Grid"), data_type="INT", name="Grid Fill?")[0]

    with g.frame("Cell"):
        gi = g.inputs("Curves", "Grid Cells", label="Cell")
        # Bound Box on curves adds the point radius (1 on a font's outlines: v5.3.1, node_geo_bound_box.cc) to every
        # side, so the extent is read from the positions themselves
        extent = g.node(
            "GeometryNodeAttributeStatistic",
            "Outline Extent",
            inputs={"Geometry": gi["Curves"], "Attribute": position},
            props={"data_type": "FLOAT_VECTOR", "domain": "POINT"},
        )["Range"]
        size = g.separate_xyz(extent, name="Size XYZ")
        lines = g.math(
            "ADD",
            g.node(
                "GeometryNodeAttributeStatistic",
                "Last Line",
                inputs={
                    "Geometry": gi["Curves"],
                    "Attribute": g.named("et_line_index", "INT", name="Line of Point")["Attribute"],
                },
                props={"data_type": "FLOAT", "domain": "POINT"},
            )["Max"],
            1.0,
            name="Lines",
        )[0]
        wanted = g.math(
            "DIVIDE",
            size["Y"],
            g.math("MULTIPLY", lines, gi["Grid Cells"], name="Cells over the Height")[0],
            name="Cell Wanted",
        )[0]
        # the cap: width × height / cell² ≤ MAX_CELLS, so cell ≥ sqrt(width × height / MAX_CELLS)
        smallest = g.math(
            "SQRT",
            g.math(
                "DIVIDE", g.math("MULTIPLY", size["X"], size["Y"], name="Text Area")[0], MAX_CELLS, name="Area / Max"
            )[0],
            name="Smallest Cell",
        )[0]
        cell = g.math("MAXIMUM", g.math("MAXIMUM", wanted, smallest, name="Capped")[0], 0.000001, name="Cell Size")[0]

    with g.frame("Cut to the Cell"):
        gi = g.inputs("Curves", "Bevel Width", label="Cut")
        # Grid: no outline segment longer than a cell, so the walls and the bevel strips get a quad per cell and
        # the ring of the dense caps meets them at shared points; the other modes keep the clean outline.
        # Per original point: the bevel's reach along the outline (see the module docstring).
        stored_limit = g.named(et_outline.BEVEL_LIMIT, "FLOAT", name="Bevel Limit")
        limit = g.switch(
            "FLOAT", stored_limit["Exists"], et_outline.NO_LIMIT, stored_limit["Attribute"], name="Limit or None"
        )[0]
        tan_half, convex = et_outline.corner_turn(g)
        reach = g.math(
            "MULTIPLY",
            g.math(
                "MULTIPLY",
                g.math("MINIMUM", gi["Bevel Width"], limit, name="Width at Corner")[0],
                g.switch("FLOAT", convex, 0.0, tan_half, name="Reach Factor")[0],
                name="Reach",
            )[0],
            REACH_MARGIN,
            name="Reach + Margin",
        )[0]
        next_index = g.node("GeometryNodeOffsetPointInCurve", "Next Point", inputs={"Point Index": index, "Offset": 1})[
            "Point Index"
        ]

        def at_index(value, where, data_type, name):
            return g.node(
                "GeometryNodeFieldAtIndex",
                name,
                props={"data_type": data_type, "domain": "POINT"},
                inputs={"Value": value, "Index": where},
            )["Value"]

        segment = g.vmath(
            "DISTANCE", position, at_index(position, next_index, "FLOAT_VECTOR", "Next Position"), name="Segment Length"
        )["Value"]
        free = g.math(
            "MAXIMUM",
            g.math(
                "SUBTRACT",
                g.math("SUBTRACT", segment, reach, name="Segment - Reach")[0],
                at_index(reach, next_index, "FLOAT", "Reach at Next"),
                name="Free Length",
            )[0],
            0.0,
            name="Free ≥ 0",
        )[0]
        cuts = g.node(
            "FunctionNodeFloatToInt",
            "Cuts",
            props={"rounding_mode": "CEILING"},
            inputs={
                "Float": g.math(
                    "MAXIMUM",
                    g.math("SUBTRACT", g.math("DIVIDE", free, cell, name="Free per Cell")[0], 1.0, name="- 1")[0],
                    0.0,
                    name="≥ 0",
                )[0]
            },
        )["Integer"]
        cuts = g.switch("INT", is_grid, 0, cuts, name="Cuts if Grid")[0]
        # What a new point needs to find its segment again is stored on the original points as floats: its index
        # in the curve (linear along a segment, so the interpolated value gives a new point's parameter), the
        # curve's first index and point count (constant along the curve, so they survive unchanged), and the
        # reach.
        curve_of = g.node("GeometryNodeCurveOfPoint", "Curve of Point")
        count = g.node("GeometryNodePointsOfCurve", "Points of Curve", inputs={"Curve Index": curve_of["Curve Index"]})[
            "Total"
        ]
        first = g.int_math("SUBTRACT", index, curve_of["Index in Curve"], name="First Index")[0]
        stash = gi["Curves"]
        for attr, value in (
            ("et_cut_seg", curve_of["Index in Curve"]),
            ("et_cut_first", first),
            ("et_cut_count", count),
            ("et_cut_reach", reach),
        ):
            stash = g.store(stash, attr, value, data_type="FLOAT", name=f"Stash {attr}")[0]
        cut = g.node("GeometryNodeSubdivideCurve", "Cut Outline", inputs={"Curve": stash, "Cuts": cuts})[0]

        # On the cut outline: which points are new, in which segment, and where along it. Along a regular
        # segment the index rises from a to a + 1; along the closing one (last point to first) it falls from
        # count - 1 to 0, so the next point's value tells the two apart.
        seg = g.named("et_cut_seg", "FLOAT", name="Seg")["Attribute"]
        first_f = g.named("et_cut_first", "FLOAT", name="First")["Attribute"]
        count_f = g.named("et_cut_count", "FLOAT", name="Count")["Attribute"]
        frac = g.math("SUBTRACT", seg, g.math("FLOOR", seg, name="Floor Seg")[0], name="Seg Fraction")[0]
        last_f = g.math("SUBTRACT", count_f, 1.0, name="Last in Curve")[0]
        after = g.node(
            "GeometryNodeOffsetPointInCurve", "Point After (cut)", inputs={"Point Index": index, "Offset": 1}
        )
        seg_after = g.node(
            "GeometryNodeFieldAtIndex",
            "Seg After",
            props={"data_type": "FLOAT", "domain": "POINT"},
            inputs={"Value": seg, "Index": after["Point Index"]},
        )["Value"]
        wraps = g.compare("LESS_THAN", seg_after, seg, name="Closing Segment")[0]

        def near(value, target, name):
            return g.compare("LESS_THAN", g.math("ABSOLUTE", g.math("SUBTRACT", value, target)[0])[0], 1e-4, name=name)[
                0
            ]

        is_integer = g.compare(
            "LESS_THAN",
            g.math("ABSOLUTE", g.math("SUBTRACT", seg, g.math("ROUND", seg, name="Round Seg")[0])[0])[0],
            1e-4,
            name="Seg Is Integer",
        )[0]
        # an original point: a whole index where the index rises, or the last point where it falls
        original = g.switch("BOOLEAN", wraps, is_integer, near(seg, last_f, "Is Last Point"), name="Original Point")[0]
        is_new = g.boolean("NOT", original, name="New Point")[0]
        t = g.switch(
            "FLOAT",
            wraps,
            frac,
            g.math(
                "SUBTRACT",
                1.0,
                g.math("DIVIDE", seg, g.math("MAXIMUM", last_f, 1.0, name="Last ≥ 1")[0], name="Seg / Last")[0],
                name="t (closing)",
            )[0],
            name="t",
        )[0]
        a_local = g.switch("FLOAT", wraps, g.math("FLOOR", seg, name="Seg Floor")[0], last_f, name="Start (local)")[0]
        b_local = g.switch("FLOAT", wraps, g.math("ADD", a_local, 1.0, name="Start + 1")[0], 0.0, name="End (local)")[0]
        a = g.node(
            "FunctionNodeFloatToInt",
            "Start Index",
            props={"rounding_mode": "ROUND"},
            inputs={"Float": g.math("ADD", first_f, a_local, name="First + Start")[0]},
        )["Integer"]
        b = g.node(
            "FunctionNodeFloatToInt",
            "End Index",
            props={"rounding_mode": "ROUND"},
            inputs={"Float": g.math("ADD", first_f, b_local, name="First + End")[0]},
        )["Integer"]

        def original_value(value, where, data_type, name):
            return g.sample_index(stash, value, where, data_type=data_type, name=name)[0]

        p_a = original_value(position, a, "FLOAT_VECTOR", "Start Position")
        p_b = original_value(position, b, "FLOAT_VECTOR", "End Position")
        reach_field = g.named("et_cut_reach", "FLOAT", name="Reach (stash)")["Attribute"]
        reach_a = original_value(reach_field, a, "FLOAT", "Reach at Start")
        reach_b = original_value(reach_field, b, "FLOAT", "Reach at End")
        along = g.vmath("SUBTRACT", p_b, p_a, name="Segment Vector")
        length = g.math("MAXIMUM", along["Value"], 1e-9, name="Segment Length (cut)")[0]
        free_here = g.math(
            "MAXIMUM",
            g.math("SUBTRACT", g.math("SUBTRACT", length, reach_a)[0], reach_b, name="Free Here")[0],
            0.0,
            name="Free Here ≥ 0",
        )[0]
        s = g.math(
            "DIVIDE",
            g.math("ADD", reach_a, g.math("MULTIPLY", t, free_here, name="t × Free")[0], name="Along")[0],
            length,
            name="Segment Parameter",
        )[0]
        moved = g.vmath("ADD", p_a, g.vmath("SCALE", along[0], scale=s, name="Along Vector")[0], name="Moved Position")[
            0
        ]
        cut = g.node(
            "GeometryNodeSetPosition",
            "Move Cut Points",
            inputs={"Geometry": cut, "Selection": is_new, "Position": moved},
        )[0]
        # et_u again at the new place, across the loop's closing segment too (there the end's et_u is 0)
        u_field = g.named("et_u", "FLOAT", name="et_u (stash)")["Attribute"]
        u_a = original_value(u_field, a, "FLOAT", "et_u at Start")
        u_b = original_value(u_field, b, "FLOAT", "et_u at End")
        loop_len = g.named("et_loop_len", "FLOAT", name="Loop Length (cut)")["Attribute"]
        u_b = g.switch(
            "FLOAT",
            g.compare("LESS_THAN", u_b, u_a, name="End Before Start"),
            u_b,
            g.math("ADD", u_b, loop_len, name="End + Loop")[0],
            name="et_u at End (unwrapped)",
        )[0]
        u_new = g.math("ADD", u_a, g.math("MULTIPLY", s, g.math("SUBTRACT", u_b, u_a)[0])[0], name="et_u Moved")[0]
        cut = g.store(cut, "et_u", u_new, data_type="FLOAT", selection=is_new, name="Store et_u (moved)")[0]
        limit_field = g.named(et_outline.BEVEL_LIMIT, "FLOAT", name="Limit (stash)")["Attribute"]
        limit_a = original_value(limit_field, a, "FLOAT", "Limit at Start")
        limit_b = original_value(limit_field, b, "FLOAT", "Limit at End")
        limit_new = g.math(
            "ADD", limit_a, g.math("MULTIPLY", s, g.math("SUBTRACT", limit_b, limit_a)[0])[0], name="Limit Moved"
        )[0]
        cut = g.store(
            cut, et_outline.BEVEL_LIMIT, limit_new, data_type="FLOAT", selection=is_new, name="Store Limit (moved)"
        )[0]
        curves = g.node(
            "GeometryNodeRemoveAttribute",
            "Drop Cut Helpers",
            inputs={"Geometry": cut, "Pattern Mode": "Wildcard", "Name": "et_cut_*"},
        )[0]

    with g.frame("Fill"):
        gi = g.inputs("Fill Rule", "Front Material", label="Fill")
        # Filling is done separately for each Group ID (node_geo_curve_fill.cc, v5.2.0): two letters that share a
        # point of their outlines get their own vertices there instead of one pinch vertex.
        letter = g.named("et_char_index", "INT", name="Letter of Curve")["Attribute"]
        fills = {}
        for mode_name in ("N-gons", "Triangles"):
            fills[mode_name] = g.node(
                "GeometryNodeFillCurve",
                f"Fill {mode_name}",
                inputs={"Curve": curves, "Group ID": letter, "Mode": mode_name, "Fill Rule": gi["Fill Rule"]},
            )["Mesh"]
        # Grid: the cap goes to the bevel as triangles. Mesh Bevel's cost grows with the square of a bevelled
        # face's corner count (v5.3.1, measured: a 500-gon cap 133 ms, a 1000-gon 511 ms, a 2000-gon 2 s), and
        # the cut outline makes a letter's cap a 100..300-gon; .ET Dense Caps rebuilds the cap after the bevel
        # anyway, so nothing of this triangulation reaches the output.
        fill = g.index_switch(
            "GEOMETRY", mode, [fills["N-gons"], fills["Triangles"], fills["Triangles"]], name="Fill by Mode"
        )[0]
        normal_z = g.separate_xyz(g.node("GeometryNodeInputNormal", "Normal")["Normal"], name="Normal XYZ")["Z"]
        faces_down = g.compare("LESS_THAN", normal_z, 0.0, name="Faces Down")[0]
        fill_up = g.node("GeometryNodeFlipFaces", "Face +Z", inputs={"Mesh": fill, "Selection": faces_down})[0]
        # Blender 5.2.0 does not copy interface material defaults into the modifier: fall back inside the tree.
        mat_front = g.fallback("MATERIAL", gi["Front Material"], materials.ensure("ET Front"), name="Front Material")
        fill_up = g.node(
            "GeometryNodeSetMaterial", "Set Front Material", inputs={"Geometry": fill_up, "Material": mat_front}
        )[0]

    with g.frame("Transfer Attributes"):
        points = g.node(
            "GeometryNodeCurveToPoints", "Outline Points", inputs={"Curve": curves}, props={"mode": "EVALUATED"}
        )["Points"]
        # Fill Curve keeps the points in order: vertex i of the cap is point i of the outlines (checked in 5.2.0 on
        # three fonts; the crossing outlines of the euro sign append their intersections after the points). So
        # the attributes are read by index where the positions agree, which tells two letters apart that touch
        # at one point (the nearest point is either letter's there, order 9); the nearest point is the fallback.
        vertex = index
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
    g.set_output("Cell", cell)
    g.set_output("Grid", is_grid)
    return g.finish()
