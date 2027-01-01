"""Outline cleanup: resolution, polyline, drop collinear and duplicate points, store outline parameters and
the widest bevel each point can take."""

from ..core import GroupBuilder

NAME = ".ET Outline Clean"
BEVEL_LIMIT = "et_bevel_limit"  # point attribute, read by .ET Bevel
NO_LIMIT = 1000.0
SHARE = 0.75  # of an edge the bevel may use up; the rest keeps the edge from collapsing to a point
HALF = 0.45  # of a stroke's thickness for the bevel of one side; a tenth stays flat in the middle
SHARP = 0.27  # tan(turn / 2) from which an inner corner counts as a notch: a turn of 30 degrees
MITER = "et_miter_run"  # on the helper wall only, never on the outline that leaves the group
CLEAR = 0.9  # of the widest inset that stays clear of the outline; the same tenth as HALF leaves
CLEAR_STEPS = 6  # rounds of the search for that inset; each round ends on the obstacle the last one found
TOUCH = 0.999  # an inset counts as blocked when the outline is nearer than this share of its width


def build():
    g = GroupBuilder(
        NAME, description="Glyph outlines as clean polylines with contour length (et_u) and loop length (et_loop_len)."
    )
    g.input("Curves", "geometry")
    g.input("Resolution", "int", 12, min=1, max=64, description="Points per curve segment.")
    g.input(
        "Simplify",
        "float",
        0.5,
        min=0.0,
        max=10.0,
        description="Remove points whose direction changes less than this angle (degrees). 0 = off.",
    )
    g.input(
        "Bevel",
        "bool",
        True,
        description="Work out the widest bevel of each point (et_bevel_limit). Off: no limit, no search.",
    )
    g.output("Curves", "geometry")

    with g.frame("Resolution"):
        gi = g.inputs("Curves", "Resolution")
        with_res = g.node(
            "GeometryNodeSetSplineResolution",
            "Set Resolution",
            inputs={"Geometry": gi["Curves"], "Resolution": gi["Resolution"]},
        )[0]
        poly = g.node("GeometryNodeResampleCurve", "To Polyline", inputs={"Curve": with_res, "Mode": "Evaluated"})[0]

    with g.frame("Orientation"):
        # Fill Curve in N-gons mode (5.2.0) drops the holes of a glyph whose outer contour runs clockwise with
        # counter-clockwise holes, the TrueType way (DejaVu, FreeSans: O, B, a, e, 8 come out as filled discs
        # with the hole's edges loose), while the built-in font's way, counter-clockwise outer contours, works.
        # A glyph with contours of both turns whose area sum is negative (holes turn against a clockwise
        # outer contour) is reversed as a whole (order 9): outer contours counter-clockwise, holes clockwise.
        # A glyph whose contours all turn the same way has no holes to lose and keeps its turn, so the
        # built-in font's euro sign (three clockwise outlines that cross) fills as before.
        index = g.node("GeometryNodeInputIndex", "Point Index")[0]
        position = g.node("GeometryNodeInputPosition", "Point Position")[0]
        next_pt = g.node("GeometryNodeOffsetPointInCurve", "Next in Loop", inputs={"Point Index": index, "Offset": 1})
        p_next = g.sample_index(poly, position, next_pt["Point Index"], data_type="FLOAT_VECTOR", name="Next Position")[
            0
        ]
        cross_z = g.separate_xyz(g.vmath("CROSS_PRODUCT", position, p_next, name="Cross")[0], name="Cross XYZ")["Z"]
        letter = g.named("et_char_index", "INT", name="Letter")["Attribute"]
        contour = g.node(
            "GeometryNodeFieldOnDomain",
            "Contour of Point",
            props={"data_type": "INT", "domain": "CURVE"},
            inputs={"Value": g.node("GeometryNodeInputIndex", "Contour Index")[0]},
        )[0]
        contour_area = g.node(
            "GeometryNodeAccumulateField",
            "Contour Signed Area",
            props={"data_type": "FLOAT", "domain": "POINT"},
            inputs={"Value": cross_z, "Group ID": contour},
        )["Total"]
        glyph_area = g.node(
            "GeometryNodeAccumulateField",
            "Glyph Signed Area",
            props={"data_type": "FLOAT", "domain": "POINT"},
            inputs={"Value": cross_z, "Group ID": letter},
        )["Total"]
        counter_area = g.node(
            "GeometryNodeAccumulateField",
            "Counter-Clockwise Area",
            props={"data_type": "FLOAT", "domain": "POINT"},
            inputs={"Value": g.math("MAXIMUM", contour_area, 0.0, name="Positive Part")[0], "Group ID": letter},
        )["Total"]
        clockwise = g.boolean(
            "AND",
            g.compare("LESS_THAN", glyph_area, 0.0, name="Clockwise Glyph")[0],
            g.compare("GREATER_THAN", counter_area, 0.0, name="Has Opposite Turn")[0],
            name="Clockwise with Holes",
        )[0]
        poly = g.node("GeometryNodeReverseCurve", "Counter-Clockwise", inputs={"Curve": poly, "Selection": clockwise})[
            0
        ]

    with g.frame("Simplify"):
        gi = g.inputs("Simplify")
        index = g.node("GeometryNodeInputIndex", "Index")[0]
        position = g.node("GeometryNodeInputPosition", "Position")[0]
        prev_pt = g.node(
            "GeometryNodeOffsetPointInCurve", "Previous Point", inputs={"Point Index": index, "Offset": -1}
        )
        next_pt = g.node("GeometryNodeOffsetPointInCurve", "Next Point", inputs={"Point Index": index, "Offset": 1})
        p_prev = g.sample_index(
            poly, position, prev_pt["Point Index"], data_type="FLOAT_VECTOR", name="Previous Position"
        )[0]
        p_next = g.sample_index(poly, position, next_pt["Point Index"], data_type="FLOAT_VECTOR", name="Next Position")[
            0
        ]
        d_in = g.vmath("SUBTRACT", position, p_prev, name="Direction In")[0]
        d_out = g.vmath("SUBTRACT", p_next, position, name="Direction Out")[0]
        dot = g.vmath(
            "DOT_PRODUCT",
            g.vmath("NORMALIZE", d_in, name="Normalize In")[0],
            g.vmath("NORMALIZE", d_out, name="Normalize Out")[0],
            name="Dot",
        )["Value"]
        dot_c = g.math("MINIMUM", g.math("MAXIMUM", dot, -1.0, name="Clamp Low")[0], 1.0, name="Clamp High")[0]
        angle_deg = g.math("DEGREES", g.math("ARCCOSINE", dot_c, name="Arccos")[0], name="Turn Angle")[0]
        is_straight = g.compare("LESS_THAN", angle_deg, gi["Simplify"], name="Is Straight")[0]
        is_dup = g.compare(
            "LESS_THAN", g.vmath("LENGTH", d_in, name="Edge Length")["Value"], 0.000001, name="Is Duplicate"
        )[0]
        valid = g.boolean("AND", prev_pt["Is Valid Offset"], next_pt["Is Valid Offset"], name="Has Neighbours")[0]
        remove = g.boolean(
            "AND", g.boolean("OR", is_straight, is_dup, name="Straight or Duplicate")[0], valid, name="Remove Point"
        )[0]
        clean = g.node(
            "GeometryNodeDeleteGeometry",
            "Delete Points",
            inputs={"Geometry": poly, "Selection": remove},
            props={"domain": "POINT"},
        )[0]

    with g.frame("Outline Parameters"):
        spline_param = g.node("GeometryNodeSplineParameter", "Spline Parameter")
        spline_len = g.node("GeometryNodeSplineLength", "Spline Length")
        outline = g.store(clean, "et_u", spline_param["Length"], name="Store et_u")[0]
        outline = g.store(outline, "et_loop_len", spline_len["Length"], name="Store et_loop_len")[0]

    with g.frame("Bevel Limit"):
        gi = g.inputs("Bevel")
        # a switch on a single value asks only for the side it passes on: without the bevel the search does not run
        limit = g.switch("FLOAT", gi["Bevel"], NO_LIMIT, bevel_limit(g, outline), name="Limit or None")[0]
        outline = g.store(outline, BEVEL_LIMIT, limit, name=f"Store {BEVEL_LIMIT}")[0]
    g.set_output("Curves", outline)
    return g.finish()


def corner_turn(g: GroupBuilder, label: str = "Turn"):
    """Two fields on curve points: |tan(turn / 2)| at the point (0 on a straight run; the quantity bevel_limit works
    with) and whether the corner is convex for the letter. An outline moved inwards by w moves a convex corner's
    vertex along both its edges by w times the first value, so a point of the outline closer to the corner than
    that ends up behind the moved vertex and the moved outline folds back over it; at a concave corner the moved
    vertex sits around the corner instead and nothing folds. .ET Solid keeps its cut points (Fill Mode Grid) out
    of that reach. Convexity comes from the turn's sign against the glyph's signed area, as in bevel_limit, so
    it holds for both winding conventions and for holes."""
    index = g.node("GeometryNodeInputIndex", f"{label} Index")[0]
    position = g.node("GeometryNodeInputPosition", f"{label} Position")[0]
    prev_pt = g.node("GeometryNodeOffsetPointInCurve", f"{label} Before", inputs={"Point Index": index, "Offset": -1})
    next_pt = g.node("GeometryNodeOffsetPointInCurve", f"{label} After", inputs={"Point Index": index, "Offset": 1})

    def at(where, name):
        return g.node(
            "GeometryNodeFieldAtIndex",
            name,
            props={"domain": "POINT", "data_type": "FLOAT_VECTOR"},
            inputs={"Value": position, "Index": where},
        )["Value"]

    d_in = g.vmath("SUBTRACT", position, at(prev_pt["Point Index"], f"{label} Position Before"), name=f"{label} In")[0]
    d_out = g.vmath("SUBTRACT", at(next_pt["Point Index"], f"{label} Position After"), position, name=f"{label} Out")[0]
    len_in = g.vmath("LENGTH", d_in, name=f"{label} |In|")["Value"]
    len_out = g.vmath("LENGTH", d_out, name=f"{label} |Out|")["Value"]
    cross = g.separate_xyz(g.vmath("CROSS_PRODUCT", d_in, d_out, name=f"{label} Cross")[0], name=f"{label} Cross XYZ")
    dot = g.vmath("DOT_PRODUCT", d_in, d_out, name=f"{label} Dot")["Value"]
    denominator = g.math(
        "MAXIMUM",
        g.math("ADD", g.math("MULTIPLY", len_in, len_out, name=f"{label} |In| |Out|")[0], dot)[0],
        1e-9,
        name=f"{label} 1 + cos",
    )[0]
    tan_half = g.math(
        "DIVIDE", g.math("ABSOLUTE", cross["Z"], name=f"{label} |Cross|")[0], denominator, name=f"{label} tan(turn / 2)"
    )[0]
    area_term = g.separate_xyz(
        g.vmath(
            "CROSS_PRODUCT", position, at(next_pt["Point Index"], f"{label} Next (area)"), name=f"{label} Area Term"
        )[0],
        name=f"{label} Area XYZ",
    )["Z"]
    area = g.node(
        "GeometryNodeAccumulateField",
        f"{label} Glyph Area",
        props={"data_type": "FLOAT", "domain": "POINT"},
        inputs={
            "Value": area_term,
            "Group ID": g.named("et_char_index", "INT", name=f"{label} Character")["Attribute"],
        },
    )["Total"]
    convex = g.compare(
        "GREATER_THAN",
        g.math("MULTIPLY", cross["Z"], area, name=f"{label} Turn × Area")[0],
        0.0,
        name=f"{label} Convex",
    )[0]
    return tan_half, convex


def bevel_limit(g: GroupBuilder, outline):
    """Per point of `outline`: the widest bevel that does not fold the outline over itself at this point.

    Moving an outline inwards by w shortens an edge by w * tan(turn / 2) at each end that is a convex corner of
    the letter; the edge is used up at w = length / (tan at one end + tan at the other). A point takes the smaller
    value of its two edges. On a convex arc this comes out as the arc's radius. Inner (concave) corners never
    shorten an edge and set no limit. Which side is inside comes from the sign of the glyph's outline area, so
    it holds for both winding conventions of font files and for holes.

    The second limit is the stroke itself: a bevel wider than about half the stroke meets the bevel coming from
    the other side."""
    index = g.node("GeometryNodeInputIndex", "Point Index")[0]
    position = g.node("GeometryNodeInputPosition", "Point Position")[0]
    prev_pt = g.node("GeometryNodeOffsetPointInCurve", "Point Before", inputs={"Point Index": index, "Offset": -1})
    next_pt = g.node("GeometryNodeOffsetPointInCurve", "Point After", inputs={"Point Index": index, "Offset": 1})

    def at(value, where, data_type, name):
        return g.node(
            "GeometryNodeFieldAtIndex",
            name,
            props={"domain": "POINT", "data_type": data_type},
            inputs={"Value": value, "Index": where},
        )["Value"]

    p_prev = at(position, prev_pt["Point Index"], "FLOAT_VECTOR", "Position Before")
    p_next = at(position, next_pt["Point Index"], "FLOAT_VECTOR", "Position After")
    d_in = g.vmath("SUBTRACT", position, p_prev, name="Edge In")[0]
    d_out = g.vmath("SUBTRACT", p_next, position, name="Edge Out")[0]
    len_in = g.vmath("LENGTH", d_in, name="Length In")["Value"]
    len_out = g.vmath("LENGTH", d_out, name="Length Out")["Value"]
    turn = g.separate_xyz(g.vmath("CROSS_PRODUCT", d_in, d_out, name="Turn")[0], name="Turn XYZ")["Z"]
    dot = g.vmath("DOT_PRODUCT", d_in, d_out, name="Edge Dot")["Value"]
    # tan(turn angle / 2) = |cross| / (|a| |b| + a·b), without trigonometry
    denominator = g.math(
        "MAXIMUM",
        g.math("ADD", g.math("MULTIPLY", len_in, len_out, name="|In| |Out|")[0], dot)[0],
        1e-9,
        name="1 + cos",
    )[0]
    tan_half = g.math("DIVIDE", g.math("ABSOLUTE", turn, name="|Turn|")[0], denominator, name="tan(turn / 2)")[0]

    # inside or outside: outer contours enclose more area than their holes, so the sum has the outer sign
    area_term = g.separate_xyz(g.vmath("CROSS_PRODUCT", position, p_next, name="Area Term")[0], name="Area XYZ")["Z"]
    char = g.named("et_char_index", "INT", name="Character")["Attribute"]
    area = g.node(
        "GeometryNodeAccumulateField",
        "Glyph Area",
        props={"data_type": "FLOAT", "domain": "POINT"},
        inputs={"Value": area_term, "Group ID": char},
    )["Total"]
    convex = g.compare("GREATER_THAN", g.math("MULTIPLY", turn, area, name="Turn × Area")[0], 0.0, name="Convex")[0]
    shorten = g.switch("FLOAT", convex, 0.0, tan_half, name="Shortening")[0]
    shorten_next = at(shorten, next_pt["Point Index"], "FLOAT", "Shortening After")
    both = g.math("MAXIMUM", g.math("ADD", shorten, shorten_next, name="Both Ends")[0], 1e-6, name="Not Zero")[0]
    # at exactly this width the edge has no length left, which bevels badly: keep a share of it
    usable = g.math("MULTIPLY", len_out, SHARE, name="Usable Length")[0]
    width_out = g.math("MINIMUM", g.math("DIVIDE", usable, both, name="Edge Out Limit")[0], NO_LIMIT, name="Cap")[0]
    width_in = at(width_out, prev_pt["Point Index"], "FLOAT", "Edge In Limit")
    limit = g.math("MINIMUM", width_in, width_out, name="Point Limit")[0]

    # ---- the rest measures distances with rays against the outline raised to a wall
    # At an inner corner the bevel's inner edge runs out along both edge lines by width * tan(turn / 2): the
    # sharper the notch, the further. The wall carries that factor, so a ray knows what it has hit.
    miter = g.switch("FLOAT", convex, tan_half, 0.0, name="Miter Run")[0]
    edges = g.node(
        "GeometryNodeCurveToMesh",
        "Outline Edges",
        inputs={"Curve": g.store(outline, MITER, miter, name=f"Store {MITER}")[0]},
    )[0]
    wall = g.node(
        "GeometryNodeExtrudeMesh",
        "Outline Wall",
        props={"mode": "EDGES"},
        inputs={
            "Mesh": g.node(
                "GeometryNodeTransform", "Wall Foot", inputs={"Geometry": edges, "Translation": (0.0, 0.0, -1.0)}
            )[0],
            # linked on purpose: an unlinked Offset means "along the normal", and loose edges have none
            "Offset": g.combine_xyz(0.0, 0.0, 3.0, name="Wall Height")[0],
            "Offset Scale": 1.0,
        },
    )["Mesh"]
    wall_miter = g.named(MITER, "FLOAT", name="Wall Miter Run")["Attribute"]

    def ray(name, start, direction):
        """Distance to the wall from `start` along `direction`, and the wall's miter run there."""
        node = g.node(
            "GeometryNodeRaycast",
            name,
            inputs={
                "Target Geometry": wall,
                "Attribute": wall_miter,
                "Source Position": start,
                "Ray Direction": direction,
                "Ray Length": NO_LIMIT,
            },
        )
        distance = g.switch("FLOAT", node["Is Hit"], NO_LIMIT, node["Hit Distance"], name=f"{name} or None")[0]
        return distance, node["Attribute"]

    def stepped(direction, name, factor=1.0):
        """The point moved a little along `direction`: rays start there, not on the point's own two edges."""
        vector = g.vmath("SCALE", direction, scale=g.math("MULTIPLY", step, factor, name=f"{name} Step")[0])
        return g.vmath("ADD", position, vector[0], name=name)[0]

    side = g.math("SIGN", area, name="Inside Is Left")[0]
    unit_in = g.vmath("NORMALIZE", d_in, name="In Unit")[0]
    unit_out = g.vmath("NORMALIZE", d_out, name="Out Unit")[0]

    def inward(unit, name):
        xyz = g.separate_xyz(unit, name=f"{name} XYZ")
        left = g.combine_xyz(
            g.math("MULTIPLY", xyz["Y"], -1.0, name=f"{name} -Y")[0], xyz["X"], 0.0, name=f"{name} Left"
        )
        return g.vmath("SCALE", left[0], scale=side, name=f"{name} Inward")[0]

    normal_in = inward(unit_in, "In")
    normal_out = inward(unit_out, "Out")
    step = g.math("MULTIPLY", g.math("MINIMUM", len_in, len_out, name="Shorter Edge")[0], 0.05, name="Step")[0]
    between = g.vmath("NORMALIZE", g.vmath("ADD", normal_in, normal_out, name="Normals Sum")[0], name="Between")[0]
    inside = stepped(between, "Just Inside")

    # Thin strokes: the bevels of both sides meet in the middle. Across the stroke, along the inward normal of
    # each of the point's two edges.
    across_in, _ = ray("Across In", inside, normal_in)
    across_out, _ = ray("Across Out", inside, normal_out)
    thickness = g.math("MINIMUM", across_in, across_out, name="Stroke Thickness")[0]
    limit = g.math("MINIMUM", limit, g.math("MULTIPLY", thickness, HALF, name="Half Stroke")[0], name="Stroke Limit")[0]

    # Sharp inner corners (a K's arms at the stem, the bar of an e): the inner edge of the bevel runs far.
    # Straight ahead it travels width / sin(notch / 2) and meets the bevel of the far side, which comes width.
    run = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", tan_half, tan_half, name="tan²")[0], 1.0)[0], name="Run")[0]
    ahead, _ = ray("Ahead", inside, between)
    ahead_limit = g.math(
        "DIVIDE",
        g.math("MULTIPLY", ahead, 2.0 * HALF, name="Ahead Usable")[0],
        g.math("ADD", run, 1.0)[0],
        name="Ahead Limit",
    )[0]
    # Along each of its two edge lines it travels width * tan(turn / 2), towards whatever sits further along
    # that line: often the next notch, running towards it. Rays start beside the line, on the letter's side.
    tangent = g.vmath("NORMALIZE", g.vmath("ADD", unit_in, unit_out, name="Units Sum")[0], name="Tangent")[0]
    line_limits = []
    for name, start, direction in (
        ("Along In", stepped(tangent, "Beside In"), unit_in),
        ("Along Out", stepped(tangent, "Beside Out", -1.0), g.vmath("SCALE", unit_out, scale=-1.0, name="Out Back")[0]),
    ):
        gap, their_run = ray(name, start, direction)
        speed = g.math("ADD", g.math("ADD", tan_half, their_run, name=f"{name} Runs")[0], 1.0, name=f"{name} Speed")[0]
        line_limits.append(
            g.math("DIVIDE", g.math("MULTIPLY", gap, SHARE, name=f"{name} Usable")[0], speed, name=f"{name} Limit")[0]
        )
    notch_limit = g.math(
        "MINIMUM",
        ahead_limit,
        g.math("MINIMUM", line_limits[0], line_limits[1], name="Lines Limit")[0],
        name="Notch Limit",
    )[0]
    sharp = g.boolean(
        "AND",
        g.boolean("NOT", convex, name="Inner Corner")[0],
        g.compare("GREATER_THAN", tan_half, SHARP, name="Sharp")[0],
        name="Sharp Inner Corner",
    )[0]
    limit = g.math(
        "MINIMUM", limit, g.switch("FLOAT", sharp, NO_LIMIT, notch_limit, name="Notch or None")[0], name="Limit"
    )[0]

    # ---- clearance: the rays above look along a few fixed directions and miss what lies between them (the
    # outer corner of an E, where both rays run along a stroke; a bowl that meets a stem). The inner edge of a
    # bevel of width w sits at the point moved inwards by w (at a corner: w * run along the bisector). It is
    # sound as long as that place still belongs to its own point: nothing of the outline is nearer to it than
    # the point's own edges are, which is w, and at an inner corner the corner itself, w * run away. Two insets
    # that each stay with their own point cannot cross, also not two notches that run towards each other (the
    # middle of an x). The widest such w is searched from above: a place that is blocked gives the width at
    # which it just touches what blocks it.
    def clearance(name, origin, direction, travel, own, spread, start):
        """`travel`: how far the place moves per width; `own`: how far its own outline is from it, per width;
        `spread`: travel² - own²."""
        width = start
        for round_no in range(1, CLEAR_STEPS + 1):
            label = f"{name} {round_no}"
            reach = g.math("MULTIPLY", width, travel, name=f"{label} Reach")[0]
            place = g.vmath(
                "ADD", origin, g.vmath("SCALE", direction, scale=reach, name=f"{label} Step")[0], name=f"{label} Place"
            )[0]
            near = g.node(
                "GeometryNodeProximity",
                f"{label} Nearest",
                props={"target_element": "EDGES"},
                inputs={"Geometry": edges, "Group ID": char, "Sample Position": place, "Sample Group ID": char},
            )
            to_hit = g.vmath("SUBTRACT", near["Position"], origin, name=f"{label} To Hit")[0]
            ahead = g.vmath("DOT_PRODUCT", to_hit, direction, name=f"{label} Ahead")["Value"]
            dist_sq = g.vmath("DOT_PRODUCT", to_hit, to_hit, name=f"{label} Distance²")["Value"]
            run_ahead = g.math("MULTIPLY", travel, ahead, name=f"{label} Run Ahead")[0]
            # |hit - origin - direction * w * travel| = w * own, solved for the smaller w
            under_root = g.math(
                "SUBTRACT",
                g.math("MULTIPLY", run_ahead, run_ahead, name=f"{label} Run²")[0],
                g.math("MULTIPLY", spread, dist_sq, name=f"{label} Spread d²")[0],
                name=f"{label} Under Root",
            )[0]
            root = g.math("SQRT", g.math("MAXIMUM", under_root, 0.0, name=f"{label} Not Negative")[0])[0]
            touch = g.math(
                "DIVIDE",
                dist_sq,
                g.math("MAXIMUM", g.math("ADD", run_ahead, root)[0], 1e-9, name=f"{label} Divisor")[0],
                name=f"{label} Touch Width",
            )[0]
            blocked = g.compare(
                "LESS_THAN",
                near["Distance"],
                g.math("MULTIPLY", g.math("MULTIPLY", width, own, name=f"{label} Own")[0], TOUCH)[0],
                name=f"{label} Blocked",
            )[0]
            solvable = g.boolean(
                "AND",
                g.compare("GREATER_THAN", ahead, 1e-7, name=f"{label} Is Ahead")[0],
                g.compare("GREATER_EQUAL", under_root, 0.0, name=f"{label} Has Root")[0],
                name=f"{label} Solvable",
            )[0]
            use = g.boolean("AND", g.boolean("AND", near["Is Valid"], blocked)[0], solvable, name=f"{label} Narrow")[0]
            width = g.switch("FLOAT", use, width, g.math("MINIMUM", width, touch)[0], name=f"{label} Width")[0]
        return width

    # no disc inside a glyph is larger than the glyph: an upper end for the search (area is twice the area)
    widest = g.math("MULTIPLY", g.math("SQRT", g.math("ABSOLUTE", area, name="|Area|")[0])[0], 0.4, name="Widest Disc")[
        0
    ]

    def search_from(value, name):
        """Start of a search: what the limits above allow, in clearance terms, at most the widest disc."""
        return g.math("MINIMUM", g.math("DIVIDE", value, CLEAR)[0], widest, name=name)[0]

    tan_sq = g.math("MULTIPLY", tan_half, tan_half, name="tan² Corner")[0]
    at_point = clearance(
        "Point",
        position,
        between,
        run,
        g.switch("FLOAT", convex, run, 1.0, name="Own Distance")[0],
        g.switch("FLOAT", convex, 0.0, tan_sq, name="Spread")[0],
        search_from(limit, "Point Start"),
    )
    # A long straight edge has points only at its ends, and the stroke may be thinner between them (the stem of
    # an M below its shoulder): the middle of each edge is measured too, for both of its ends.
    limit_next = at(limit, next_pt["Point Index"], "FLOAT", "Limit After")
    middle = g.vmath("SCALE", g.vmath("ADD", position, p_next, name="Edge Ends")[0], scale=0.5, name="Edge Middle")[0]
    mid_out = clearance(
        "Middle",
        middle,
        normal_out,
        1.0,
        1.0,
        0.0,
        search_from(g.math("MAXIMUM", limit, limit_next, name="Wider End")[0], "Middle Start"),
    )
    mid_in = at(mid_out, prev_pt["Point Index"], "FLOAT", "Middle Before")
    clear = g.math("MINIMUM", at_point, g.math("MINIMUM", mid_out, mid_in, name="Middles")[0], name="Clearance")[0]
    limit = g.math("MINIMUM", limit, g.math("MULTIPLY", clear, CLEAR, name="Clear Share")[0], name="Clear Limit")[0]

    closed = g.boolean("AND", prev_pt["Is Valid Offset"], next_pt["Is Valid Offset"], name="Has Both Edges")[0]
    return g.switch("FLOAT", closed, NO_LIMIT, limit, name="Bevel Limit")[0]
