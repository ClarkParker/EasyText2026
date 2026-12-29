"""Plate: a rounded base plate behind the text (the "Beveled Plate" of v2.1, rebuilt).

Rounded rectangle sized from the text (or by hand) with thickness, a bevelled top rim and an optional relief:
the plate top rises around the letters (Geometry Proximity on a subdivided top, bounded cost; a band without
inner vertices along the rim leaves the rim bevel its room). The plate carries face group 4 and character
index -1, so the animation leaves it alone; it has its own planar UVMap and material."""

from .. import materials
from ..core import GroupBuilder, heading, subheading

NAME = ".ET Plate"
FACE_PLATE = 4
PLATE_INPUTS = (
    "Plate",
    "Fit to Text",
    "Margin X",
    "Margin Y",
    "Plate Width",
    "Plate Height",
    "Corner Radius",
    "Thickness",
    "Edge Bevel",
    "Gap",
    "Relief",
    "Relief Height",
    "Relief Width",
    "Relief Detail",
    "Plate Material",
)


def declare_inputs(g: GroupBuilder, *, decorated: bool) -> None:
    """The plate inputs as a panel; shared by this group (decorated) and ET Text Mesh / Mesh Generation."""
    h = heading if decorated else (lambda name: name)
    sub = subheading if decorated else (lambda name: name)
    with g.panel(h("Plate"), description="A rounded base plate behind the text.", default_closed=True):
        g.input("Plate", "bool", False, panel_toggle=True)
        g.input("Fit to Text", "bool", True, description="Size the plate from the text bounds plus the margins.")
        g.input("Margin X", "float", 0.5, min=0.0, max=100.0, subtype="DISTANCE", description="Left and right.")
        g.input("Margin Y", "float", 0.3, min=0.0, max=100.0, subtype="DISTANCE", description="Top and bottom.")
        g.input("Plate Width", "float", 6.0, min=0.01, max=1000.0, subtype="DISTANCE", description="When not fitted.")
        g.input("Plate Height", "float", 3.0, min=0.01, max=1000.0, subtype="DISTANCE", description="When not fitted.")
        g.input("Corner Radius", "float", 0.3, min=0.0, max=100.0, subtype="DISTANCE")
        g.input("Thickness", "float", 0.2, min=0.001, max=100.0, subtype="DISTANCE")
        g.input(
            "Edge Bevel",
            "float",
            0.05,
            min=0.0,
            max=10.0,
            subtype="DISTANCE",
            description="Top rim; 0 = off. Stays below the thickness and the radius of rounded corners.",
        )
        g.input(
            "Gap",
            "float",
            0.0,
            min=-10.0,
            max=10.0,
            subtype="DISTANCE",
            description="Space between plate and text back; negative sinks the text into the plate.",
        )
        with g.panel(sub("Relief"), description="The plate top rises around the letters.", default_closed=True):
            g.input("Relief", "bool", False, panel_toggle=True)
            g.input("Relief Height", "float", 0.05, min=0.0, max=10.0, subtype="DISTANCE")
            g.input("Relief Width", "float", 0.3, min=0.001, max=100.0, subtype="DISTANCE", description="Reach.")
            g.input(
                "Relief Detail", "int", 3, min=1, max=6, description="Each level doubles the grid of the plate top."
            )
        g.input("Plate Material", "material", materials.ensure("ET Plate"))


def build():
    g = GroupBuilder(
        NAME,
        description="Rounded base plate behind the text with bevelled rim, optional relief, own UVs and material.",
    )
    g.input("Mesh", "geometry", description="The finished text mesh.")
    declare_inputs(g, decorated=True)
    g.output("Mesh", "geometry", description="Text and plate joined.")

    # ------------------------------------------------------------------ size and centre
    with g.frame("Size"):
        gi = g.inputs("Mesh", "Fit to Text", "Margin X", "Margin Y", "Plate Width", "Plate Height", label="Size")
        bbox = g.node("GeometryNodeBoundBox", "Text Bounds", inputs={"Geometry": gi["Mesh"]})
        bmin = g.separate_xyz(bbox["Min"], name="Bounds Min")
        bmax = g.separate_xyz(bbox["Max"], name="Bounds Max")
        fit_w = g.math(
            "ADD",
            g.math("SUBTRACT", bmax["X"], bmin["X"], name="Text Width")[0],
            g.math("MULTIPLY", gi["Margin X"], 2.0, name="2 × Margin X")[0],
            name="Fitted Width",
        )[0]
        fit_h = g.math(
            "ADD",
            g.math("SUBTRACT", bmax["Y"], bmin["Y"], name="Text Height")[0],
            g.math("MULTIPLY", gi["Margin Y"], 2.0, name="2 × Margin Y")[0],
            name="Fitted Height",
        )[0]
        width = g.switch("FLOAT", gi["Fit to Text"], gi["Plate Width"], fit_w, name="Width")[0]
        height = g.switch("FLOAT", gi["Fit to Text"], gi["Plate Height"], fit_h, name="Height")[0]
        cx = g.switch(
            "FLOAT",
            gi["Fit to Text"],
            0.0,
            g.math("MULTIPLY", g.math("ADD", bmin["X"], bmax["X"], name="Min + Max X")[0], 0.5, name="Centre X fit")[0],
            name="Centre X",
        )[0]
        cy = g.switch(
            "FLOAT",
            gi["Fit to Text"],
            0.0,
            g.math("MULTIPLY", g.math("ADD", bmin["Y"], bmax["Y"], name="Min + Max Y")[0], 0.5, name="Centre Y fit")[0],
            name="Centre Y",
        )[0]

    # ------------------------------------------------------------------ rounded outline -> top face
    with g.frame("Outline"):
        gi = g.inputs("Corner Radius", "Gap", label="Outline")
        rect = g.node(
            "GeometryNodeCurvePrimitiveQuadrilateral",
            "Rectangle",
            props={"mode": "RECTANGLE"},
            inputs={"Width": width, "Height": height},
        )["Curve"]
        half_min = g.math(
            "SUBTRACT",
            g.math("MULTIPLY", g.math("MINIMUM", width, height, name="Smaller Side")[0], 0.5, name="Half Side")[0],
            0.001,
            name="Max Radius",
        )[0]
        radius = g.math("MINIMUM", gi["Corner Radius"], half_min, name="Radius")[0]
        rounded = g.node(
            "GeometryNodeFilletCurve",
            "Round Corners",
            inputs={"Curve": rect, "Radius": radius, "Limit Radius": True, "Mode": "Poly", "Count": 8},
        )["Curve"]
        # below a thousandth the corner counts as sharp: no arc, and the rim bevel keeps its full width
        is_round = g.compare("GREATER_THAN", radius, 0.001, name="Corners Round")[0]
        rounded = g.switch("GEOMETRY", is_round, rect, rounded, name="Plate Outline")[0]
        cap = g.node("GeometryNodeFillCurve", "Fill Plate", inputs={"Curve": rounded, "Mode": "N-gons"})["Mesh"]
        # A radius at its maximum leaves 0.002 of straight side between two arcs, too short for the rim bevel:
        # weld those two points, and the end is one clean half circle.
        is_pill = g.compare("GREATER_THAN", gi["Corner Radius"], half_min, name="Radius at Maximum")[0]
        cap = g.node(
            "GeometryNodeMergeByDistance",
            "Close Pill Ends",
            inputs={"Geometry": cap, "Selection": is_pill, "Distance": 0.0025},
        )[0]
        normal_z = g.separate_xyz(g.node("GeometryNodeInputNormal", "Normal")[0], name="Normal XYZ")["Z"]
        faces_down = g.compare("LESS_THAN", normal_z, 0.0, name="Faces Down")[0]
        cap = g.node("GeometryNodeFlipFaces", "Face +Z", inputs={"Mesh": cap, "Selection": faces_down})[0]
        top_z = g.math("MULTIPLY", gi["Gap"], -1.0, name="Top Z")[0]
        centre = g.combine_xyz(cx, cy, top_z, name="Plate Centre")[0]
        top = g.node("GeometryNodeTransform", "Place Plate", inputs={"Geometry": cap, "Translation": centre})[0]

    # ------------------------------------------------------------------ relief around the letters
    with g.frame("Relief Top"):
        # The rim bevel needs room: a vertex of the top closer to the rim than the bevel is wide folds it. So
        # the relief is an even grid that stops short of the rim, and a band of triangles without inner
        # vertices closes the gap. The band's two sides are the rim and the grid's border, point for point.
        gi = g.inputs("Edge Bevel", "Thickness", "Relief Detail", "Plate Material", label="Relief Top")
        # The material goes on each part before any Join Geometry: a joined mesh without material slots gets an
        # empty slot (realize_instances.cc, v5.2.0), and Set Material then appends its material behind it.
        mat = g.fallback("MATERIAL", gi["Plate Material"], materials.ensure("ET Plate"), name="Plate Material")
        rim_width = g.math(
            "MINIMUM", gi["Edge Bevel"], g.math("MULTIPLY", gi["Thickness"], 0.45, name="Max Rim")[0], name="Rim"
        )[0]
        # a rounded corner takes a bevel narrower than its radius; a sharp corner takes any
        corner_room = g.switch(
            "FLOAT", is_round, 1000.0, g.math("MULTIPLY", radius, 0.75, name="Corner Room")[0], name="Room or None"
        )[0]
        rim_width = g.math("MINIMUM", rim_width, corner_room, name="Rim in Corners")[0]
        smaller = g.math("MINIMUM", width, height, name="Smaller Side")[0]
        # Band width: twice the rim bevel. A plate too small for that gets a narrower band, and its rim bevel
        # gives way.
        wanted = g.math(
            "MAXIMUM",
            g.math("MULTIPLY", rim_width, 2.0, name="2 × Rim")[0],
            g.math("MULTIPLY", smaller, 0.02, name="Least Band")[0],
            name="Wanted Band",
        )[0]
        band = g.math("MINIMUM", wanted, g.math("MULTIPLY", smaller, 0.25, name="Most Band")[0], name="Band")[0]
        rim_relief = g.math(
            "MINIMUM", rim_width, g.math("DIVIDE", band, 2.0, name="Half Band")[0], name="Rim with Relief"
        )[0]

        inset = g.math("MULTIPLY", band, 2.0, name="2 × Band")[0]
        inner_w = g.math("SUBTRACT", width, inset, name="Inner Width")[0]
        inner_h = g.math("SUBTRACT", height, inset, name="Inner Height")[0]
        # Relief Detail doubles the cells per level: 4 * 2^detail across the smaller side, square cells
        cells = g.math(
            "MULTIPLY",
            g.math("ROUND", g.math("POWER", 2.0, gi["Relief Detail"], name="2^Detail")[0])[0],
            4.0,
            name="Cells",
        )[0]
        cell = g.math("DIVIDE", g.math("MINIMUM", inner_w, inner_h, name="Inner Smaller")[0], cells, name="Cell Size")[
            0
        ]

        def vertices(length, name):
            count = g.math("CEIL", g.math("DIVIDE", length, cell, name=f"{name} / Cell")[0], name=f"Cells {name}")[0]
            return g.math(
                "ADD", g.math("MINIMUM", count, 1500.0, name=f"Cells {name} Capped")[0], 1.0, name=f"Vertices {name}"
            )[0]

        # Not the Mesh Grid primitive: every mesh primitive comes with an empty material slot
        # (node_geo_mesh_primitive_grid.cc, v5.2.0), which Set Material keeps and the plate would carry into the
        # object's slot list. A line swept along a line by Curve to Mesh is the same grid of quads without a slot.
        half_w = g.math("MULTIPLY", inner_w, 0.5, name="Half Inner Width")[0]
        half_h = g.math("MULTIPLY", inner_h, 0.5, name="Half Inner Height")[0]
        spine = g.node(
            "GeometryNodeCurvePrimitiveLine",
            "Grid Spine",
            inputs={
                "Start": g.combine_xyz(0.0, g.math("MULTIPLY", half_h, -1.0, name="-Half Inner Height")[0], 0.0)[0],
                "End": g.combine_xyz(0.0, half_h, 0.0, name="Spine End")[0],
            },
        )["Curve"]
        spine = g.node(
            "GeometryNodeResampleCurve", "Grid Rows", inputs={"Curve": spine, "Count": vertices(inner_h, "Y")}
        )["Curve"]
        rung = g.node(
            "GeometryNodeCurvePrimitiveLine",
            "Grid Rung",
            inputs={
                "Start": g.combine_xyz(g.math("MULTIPLY", half_w, -1.0, name="-Half Inner Width")[0], 0.0, 0.0)[0],
                "End": g.combine_xyz(half_w, 0.0, 0.0, name="Rung End")[0],
            },
        )["Curve"]
        rung = g.node(
            "GeometryNodeResampleCurve", "Grid Columns", inputs={"Curve": rung, "Count": vertices(inner_w, "X")}
        )["Curve"]
        grid = g.node("GeometryNodeCurveToMesh", "Relief Grid", inputs={"Curve": spine, "Profile Curve": rung})["Mesh"]
        # Rounded corners cut into the grid's rectangle: drop every cell with a corner nearer to the rim than
        # the band is wide. What stays has a stepped border; the band takes that up.
        # Signed distance to the rounded rectangle, below zero inside it (the grid's corners lie outside a
        # plate with large radius, so an unsigned distance would keep them).
        half = g.combine_xyz(
            g.math("MULTIPLY", width, 0.5, name="Half Width")[0],
            g.math("MULTIPLY", height, 0.5, name="Half Height")[0],
            0.0,
        )[0]
        core = g.vmath("SUBTRACT", half, g.combine_xyz(radius, radius, 0.0, name="Radius XY")[0], name="Core")[0]
        grid_position = g.node("GeometryNodeInputPosition", "Grid Position")[0]
        past_core = g.vmath("SUBTRACT", g.vmath("ABSOLUTE", grid_position, name="Mirrored")[0], core, name="Past Core")[
            0
        ]
        beyond = g.vmath("LENGTH", g.vmath("MAXIMUM", past_core, (0.0, 0.0, 0.0), name="Outside Part")[0])["Value"]
        past = g.separate_xyz(past_core, name="Past Core XYZ")
        within = g.math(
            "MINIMUM", g.math("MAXIMUM", past["X"], past["Y"], name="Nearer Side")[0], 0.0, name="Inside Part"
        )[0]
        to_rim = g.math("SUBTRACT", g.math("ADD", beyond, within, name="To Core")[0], radius, name="Signed Distance")[0]
        too_near = g.compare(
            "GREATER_THAN",
            to_rim,
            g.math("MULTIPLY", band, -0.999, name="Band, a Hair Less")[0],
            name="Too Near the Rim",
        )[0]
        # decided per point, then taken to the faces: above zero means at least one corner is too near
        near_share = g.node(
            "GeometryNodeFieldOnDomain",
            "Near Corners",
            props={"domain": "POINT", "data_type": "FLOAT"},
            inputs={"Value": g.switch("FLOAT", too_near, 0.0, 1.0, name="Near as Number")[0]},
        )["Value"]
        grid = g.node(
            "GeometryNodeDeleteGeometry",
            "Cut Corners",
            props={"domain": "FACE"},
            inputs={"Geometry": grid, "Selection": g.compare("GREATER_THAN", near_share, 0.0, name="Cell Too Near")[0]},
        )[0]
        on_border = g.compare(
            "EQUAL",
            g.node("GeometryNodeInputMeshEdgeNeighbors", "Edge Neighbors")["Face Count"],
            1,
            data_type="INT",
            name="Border Edge",
        )[0]
        grid_border = g.node("GeometryNodeMeshToCurve", "Grid Border", inputs={"Mesh": grid, "Selection": on_border})[
            "Curve"
        ]
        rim_loop = g.node("GeometryNodeMeshToCurve", "Rim Loop", inputs={"Mesh": cap, "Selection": on_border})["Curve"]
        # points along the straight sides too, a cell apart: the band's triangles stay short, and a relief
        # that reaches the rim does not crease it
        point = g.node("GeometryNodeInputIndex", "Rim Point")[0]
        after = g.node("GeometryNodeOffsetPointInCurve", "Next Rim Point", inputs={"Point Index": point, "Offset": 1})
        here = g.node("GeometryNodeInputPosition", "Rim Position")[0]
        there = g.node(
            "GeometryNodeFieldAtIndex",
            "Next Rim Position",
            props={"domain": "POINT", "data_type": "FLOAT_VECTOR"},
            inputs={"Value": here, "Index": after["Point Index"]},
        )["Value"]
        side_length = g.vmath("DISTANCE", here, there, name="Side Length")["Value"]
        cuts = g.math(
            "MAXIMUM",
            g.math("SUBTRACT", g.math("CEIL", g.math("DIVIDE", side_length, cell, name="Side / Cell")[0])[0], 1.0)[0],
            0.0,
            name="Cuts",
        )[0]
        rim_loop = g.node("GeometryNodeSubdivideCurve", "Rim Points", inputs={"Curve": rim_loop, "Cuts": cuts})["Curve"]
        band_mesh = g.node(
            "GeometryNodeFillCurve",
            "Fill Band",
            inputs={
                "Curve": g.node(
                    "GeometryNodeJoinGeometry", "Rim + Grid Border", inputs={"Geometry": [rim_loop, grid_border]}
                )[0],
                "Mode": "Triangles",
                "Fill Rule": "Even-Odd",
            },
        )["Mesh"]
        grid = g.node("GeometryNodeSetMaterial", "Grid Material", inputs={"Geometry": grid, "Material": mat})[0]
        band_mesh = g.node("GeometryNodeSetMaterial", "Band Material", inputs={"Geometry": band_mesh, "Material": mat})[
            0
        ]
        fine = g.node("GeometryNodeJoinGeometry", "Grid + Band", inputs={"Geometry": [grid, band_mesh]})[0]
        fine = g.node("GeometryNodeMergeByDistance", "Weld Band", inputs={"Geometry": fine, "Distance": 0.00001})[0]
        fine = g.node("GeometryNodeFlipFaces", "Relief Face +Z", inputs={"Mesh": fine, "Selection": faces_down})[0]
        fine = g.node("GeometryNodeTransform", "Place Relief Top", inputs={"Geometry": fine, "Translation": centre})[0]

    with g.frame("Relief"):
        gi = g.inputs("Mesh", "Relief", "Relief Height", "Relief Width", label="Relief")
        distance = g.node(
            "GeometryNodeProximity",
            "Distance to Text",
            props={"target_element": "FACES"},
            inputs={"Geometry": gi["Mesh"]},
        )["Distance"]
        bump = g.node(
            "ShaderNodeMapRange",
            "Bump",
            props={"interpolation_type": "SMOOTHSTEP"},
            inputs={
                "Value": distance,
                "From Min": 0.0,
                "From Max": gi["Relief Width"],
                "To Min": gi["Relief Height"],
                "To Max": 0.0,
            },
        )["Result"]
        # The rim itself stays flat, so the relief runs out across the band and the rim bevel has a level edge.
        # Decided per edge and only then taken to the points: a point is on the rim if one of its edges is.
        rim_share = g.node(
            "GeometryNodeFieldOnDomain",
            "Border Edges",
            props={"domain": "EDGE", "data_type": "FLOAT"},
            inputs={"Value": g.switch("FLOAT", on_border, 0.0, 1.0, name="Border as Number")[0]},
        )["Value"]
        off_rim = g.compare("LESS_EQUAL", rim_share, 0.0, name="Not on Rim")[0]
        raised = g.node(
            "GeometryNodeSetPosition",
            "Raise Top",
            inputs={
                "Geometry": fine,
                "Selection": off_rim,
                "Offset": g.combine_xyz(0.0, 0.0, bump, name="Bump Offset")[0],
            },
        )[0]
        top = g.switch("GEOMETRY", gi["Relief"], top, raised, name="Relief?")[0]

    # ------------------------------------------------------------------ body: bottom copy, sides, groups
    with g.frame("Body"):
        gi = g.inputs("Thickness", label="Body")
        # The plain cap gets the material here, before the join with the extruded sides (same reason as above);
        # the relief parts already carry it, so this finds their slot instead of adding one.
        top = g.node("GeometryNodeSetMaterial", "Set Plate Material", inputs={"Geometry": top, "Material": mat})[0]
        top = g.store(top, "plate_part", 1, domain="FACE", data_type="INT", name="Top Faces")[0]
        bottom = g.node("GeometryNodeFlipFaces", "Flip Bottom", inputs={"Mesh": top})[0]
        # The copy carries the relief, so its points go back to the top plane before the extrusion (order 7): the
        # underside is flat at -Gap - Thickness. The rim points sit on that plane already, so the sides stay closed.
        bottom_xy = g.separate_xyz(g.node("GeometryNodeInputPosition", "Bottom Position")[0], name="Bottom XYZ")
        bottom = g.node(
            "GeometryNodeSetPosition",
            "Flatten Bottom",
            inputs={
                "Geometry": bottom,
                "Position": g.combine_xyz(bottom_xy["X"], bottom_xy["Y"], top_z, name="On Top Plane")[0],
            },
        )[0]
        bottom = g.store(bottom, "plate_part", 0, domain="FACE", data_type="INT", name="Bottom Faces")[0]
        extruded = g.node(
            "GeometryNodeExtrudeMesh",
            "Extrude Down",
            props={"mode": "FACES"},
            inputs={
                "Mesh": bottom,
                "Offset": g.combine_xyz(0.0, 0.0, g.math("MULTIPLY", gi["Thickness"], -1.0, name="-Thickness")[0])[0],
                "Offset Scale": 1.0,
                "Individual": False,
            },
        )
        body = g.node("GeometryNodeJoinGeometry", "Join Plate", inputs={"Geometry": [top, extruded["Mesh"]]})[0]
        body = g.node("GeometryNodeMergeByDistance", "Close Plate", inputs={"Geometry": body, "Distance": 0.00001})[0]
        body = g.store(body, "et_face_group", FACE_PLATE, domain="FACE", data_type="INT", name="Group Plate")[0]
        body = g.store(body, "et_char_index", -1, domain="POINT", data_type="INT", name="No Character")[0]

    # ------------------------------------------------------------------ bevelled top rim
    with g.frame("Rim"):
        gi = g.inputs("Edge Bevel", "Relief", label="Rim")
        part = g.named("plate_part", "INT", name="Plate Part")["Attribute"]
        rim = g.node("GeometryNodeMeshFaceSetBoundaries", "Rim Edges", inputs={"Face Set": part})["Boundary Edges"]
        r = g.switch("FLOAT", gi["Relief"], rim_width, rim_relief, name="Rim Width")[0]
        bevelled = g.node(
            "GeometryNodeMeshBevel",
            "Bevel Rim",
            inputs={
                "Mesh": body,
                "Selection": rim,
                "Offset": r,
                "Segments": 3,
                "Shape": 0.5,
                "Start Left Offset": r,
                "Start Right Offset": r,
                "End Left Offset": r,
                "End Right Offset": r,
            },
        )["Mesh"]
        use_bevel = g.compare("GREATER_THAN", gi["Edge Bevel"], 0.0, name="Bevel?")[0]
        body = g.switch("GEOMETRY", use_bevel, body, bevelled, name="Rim Bevel")[0]
        body = g.node(
            "GeometryNodeRemoveAttribute",
            "Drop plate_part",
            inputs={"Geometry": body, "Pattern Mode": "Exact", "Name": "plate_part"},
        )[0]

    # ------------------------------------------------------------------ UVs and material
    with g.frame("UV + Shading"):
        pos = g.separate_xyz(g.node("GeometryNodeInputPosition", "Position")[0], name="Position XYZ")
        left = g.math("SUBTRACT", cx, g.math("MULTIPLY", width, 0.5, name="Half Width")[0], name="Left")[0]
        low = g.math("SUBTRACT", cy, g.math("MULTIPLY", height, 0.5, name="Half Height")[0], name="Bottom")[0]
        u = g.math("DIVIDE", g.math("SUBTRACT", pos["X"], left, name="X - Left")[0], width, name="Plate U")[0]
        v = g.math("DIVIDE", g.math("SUBTRACT", pos["Y"], low, name="Y - Bottom")[0], height, name="Plate V")[0]
        body = g.store(
            body,
            "UVMap",
            g.combine_xyz(u, v, 0.0, name="Plate UV")[0],
            domain="CORNER",
            data_type="FLOAT2",
            name="Store UVMap",
        )[0]
        body = g.node(
            "GeometryNodeSetShadeSmooth",
            "Smooth Plate",
            inputs={"Geometry": body, "Shade Smooth": True},
            props={"domain": "FACE"},
        )[0]
        # unit 3: the flat top meets the rim bevel at a sharp edge, so that the top's corner normals are its face
        # normal and the bevel's tilt does not shade across it. Faces at or above the top plane (top, band, relief)
        # are one face set, everything below (bevel, sides, bottom) the other; the set boundary is the rim edge.
        above = g.compare(
            "GREATER_THAN", pos["Z"], g.math("SUBTRACT", top_z, 0.00001, name="Top Z - ε")[0], name="Above Top?"
        )[0]
        top_set = g.switch("INT", above, 0, 1, name="Top Set")[0]
        rim_edge = g.node("GeometryNodeMeshFaceSetBoundaries", "Top Boundary", inputs={"Face Set": top_set})[
            "Boundary Edges"
        ]
        body = g.node(
            "GeometryNodeSetShadeSmooth",
            "Sharp Rim",
            inputs={"Geometry": body, "Selection": rim_edge, "Shade Smooth": False},
            props={"domain": "EDGE"},
        )[0]

    # ------------------------------------------------------------------ join with the text
    with g.frame("Join"):
        gi = g.inputs("Mesh", "Plate", label="Join")
        joined = g.node("GeometryNodeJoinGeometry", "Text + Plate", inputs={"Geometry": [gi["Mesh"], body]})[0]
        result = g.switch("GEOMETRY", gi["Plate"], gi["Mesh"], joined, name="Plate?")[0]
    g.set_output("Mesh", result)
    return g.finish()
