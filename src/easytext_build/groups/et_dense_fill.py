"""Dense fill: the flat cap of the letters as an even grid of quads with a ring of small triangles at the outline.

Prototype of order 25 (docs/08 §3i, point c). Fill Curve gives one n-gon (or a fan of long triangles) per letter,
and nothing bends or displaces such a cap: every vertex sits on the outline (§3h, K04). This group takes the
filled and attributed cap of .ET Solid and rebuilds it with interior vertices:

  1. the outline of the cap (its boundary edges) as curves, subdivided so no segment is longer than a cell (or
     than Margin, the bevel's reach, when that is larger: shorter segments make the bevel strips cut each other);
  2. a grid of Cell Size over the cap's bounds; a cell stays when its four corners lie on the cap and farther
     than 0.75 cells plus Margin from the outline (then the outline cannot pass through it, and a bevel of
     Margin has room), and no two kept cells touch at
     a corner only (Mesh to Curve would split such a boundary there and the ring would not close);
  3. the ring between the outline and the kept cells, filled with Fill Curve (Triangles, Even-Odd) per letter;
  4. cells and ring joined, and only the vertices the ring shares with the cells welded: outline vertices stay as
     the cap has them, so letters or strokes that touch at one point keep a vertex each, as in the n-gon cap.

A cap without faces (no text) passes through unchanged.

The letter data (et_char_index, et_pivot, et_u, ...) is taken from the cap: for the ring by point index, as
.ET Solid does (Fill Curve keeps the order of its points), for the cells from the nearest face, which is
unambiguous inside a letter. Holes and touching letters come out as the n-gon cap has them.
"""

from ..core import GroupBuilder

NAME = ".ET Dense Fill"
PINCH_PASSES = 2  # dropping a cell at a pinch can leave a new pinch; two passes cover the grids seen
MARGIN = 0.75  # cells; a corner this far from the outline keeps the outline out of the cell (half diagonal is 0.71)
TRANSFER = (  # the point attributes .ET Solid stores on the cap, in the same order
    ("et_u", "FLOAT"),
    ("et_loop_len", "FLOAT"),
    ("et_bevel_limit", "FLOAT"),
    ("et_char_index", "INT"),
    ("et_letter_index", "INT"),
    ("et_word_index", "INT"),
    ("et_line_index", "INT"),
    ("et_pivot", "FLOAT_VECTOR"),
)


def build():
    g = GroupBuilder(NAME, description="The flat cap as a grid of quads with a ring of small triangles at the outline.")
    g.input("Cap", "geometry", description="The filled cap with its point attributes, flat in XY.")
    g.input("Cell Size", "float", 0.02, min=0.0001, max=10.0, subtype="DISTANCE", description="Edge of a grid cell.")
    g.input(
        "Margin",
        "float",
        0.0,
        min=0.0,
        max=10.0,
        subtype="DISTANCE",
        description="Extra distance the cells keep from the outline (the bevel's reach), on top of 0.75 cells.",
    )
    g.input(
        "Material",
        "material",
        description="Material of the cap, set on cells and ring (a bare grid has an empty slot, a join adds one).",
    )
    g.output("Mesh", "geometry")

    def boundary_curves(mesh, label):
        faces = g.node("GeometryNodeInputMeshEdgeNeighbors", f"{label} Edge Faces")["Face Count"]
        boundary = g.compare("EQUAL", faces, 1, data_type="INT", name=f"{label} Boundary Edge")[0]
        return g.node("GeometryNodeMeshToCurve", f"{label} Outline", inputs={"Mesh": mesh, "Selection": boundary})[0]

    position = g.node("GeometryNodeInputPosition", "Position")[0]
    index = g.node("GeometryNodeInputIndex", "Index")[0]

    with g.frame("Outline"):
        gi = g.inputs("Cap", "Cell Size", "Margin", label="Outline")
        cell = gi["Cell Size"]
        # segments no shorter than the bevel's reach (Margin): bevel strips of shorter neighbouring edges cut each other
        segment_max = g.math("MAXIMUM", cell, gi["Margin"], name="Segment Length Max")[0]
        outline = boundary_curves(gi["Cap"], "Cap")
        next_index = g.node("GeometryNodeOffsetPointInCurve", "Next Point", inputs={"Point Index": index, "Offset": 1})[
            "Point Index"
        ]
        next_position = g.node(
            "GeometryNodeFieldAtIndex",
            "Next Position",
            props={"data_type": "FLOAT_VECTOR", "domain": "POINT"},
            inputs={"Value": position, "Index": next_index},
        )["Value"]
        segment = g.vmath("DISTANCE", position, next_position, name="Segment Length")["Value"]
        cuts = g.node(
            "FunctionNodeFloatToInt",
            "Cuts",
            props={"rounding_mode": "CEILING"},
            inputs={
                "Float": g.math(
                    "MAXIMUM",
                    g.math(
                        "SUBTRACT", g.math("DIVIDE", segment, segment_max, name="Segments per Max")[0], 1.0, name="- 1"
                    )[0],
                    0.0,
                    name="≥ 0",
                )[0]
            },
        )["Integer"]
        fine_outline = g.node(
            "GeometryNodeSubdivideCurve", "Subdivide Outline", inputs={"Curve": outline, "Cuts": cuts}
        )[0]
        outline_edges = g.node("GeometryNodeCurveToMesh", "Outline Edges", inputs={"Curve": outline})[0]

    with g.frame("Cells"):
        gi = g.inputs("Cap", "Cell Size", "Margin", "Material", label="Cells")
        cell = gi["Cell Size"]
        bounds = g.node("GeometryNodeBoundBox", "Cap Bounds", inputs={"Geometry": gi["Cap"]})
        size = g.separate_xyz(g.vmath("SUBTRACT", bounds["Max"], bounds["Min"], name="Cap Size")[0], name="Size XYZ")
        centre = g.vmath(
            "SCALE", g.vmath("ADD", bounds["Min"], bounds["Max"], name="Min + Max")[0], scale=0.5, name="Centre"
        )[0]

        def vertices(extent, label):
            count = g.node(
                "FunctionNodeFloatToInt",
                f"Cells {label}",
                props={"rounding_mode": "CEILING"},
                inputs={"Float": g.math("DIVIDE", extent, cell, name=f"{label} / Cell")[0]},
            )["Integer"]
            count = g.int_math("ADD", count, 1, name=f"Vertices {label}")[0]
            length = g.math("MULTIPLY", g.int_math("SUBTRACT", count, 1, name=f"Cells {label} (int)")[0], cell)[0]
            return count, length

        nx, size_x = vertices(size["X"], "X")
        ny, size_y = vertices(size["Y"], "Y")
        grid = g.node(
            "GeometryNodeMeshGrid",
            "Grid",
            inputs={"Size X": size_x, "Size Y": size_y, "Vertices X": nx, "Vertices Y": ny},
        )["Mesh"]
        grid = g.node("GeometryNodeTransform", "Grid to Cap", inputs={"Geometry": grid, "Translation": centre})[0]
        # Mesh Grid comes with one empty material slot (bpy 5.3.1): Replace Material with Old unset swaps that
        # slot for the cap's material, where Set Material would add a second slot and leave the empty one
        grid = g.node(
            "GeometryNodeReplaceMaterial", "Cells Material", inputs={"Geometry": grid, "New": gi["Material"]}
        )[0]
        on_cap = g.compare(
            "LESS_THAN",
            g.node(
                "GeometryNodeProximity",
                "Distance to Cap",
                props={"target_element": "FACES"},
                inputs={"Target": gi["Cap"], "Sample Position": position},
            )["Distance"],
            1e-5,
            name="On Cap",
        )[0]
        to_outline = g.node(
            "GeometryNodeProximity",
            "Distance to Outline",
            props={"target_element": "EDGES"},
            inputs={"Target": outline_edges, "Sample Position": position},
        )["Distance"]
        keep_out = g.math(
            "ADD", g.math("MULTIPLY", cell, MARGIN, name="Cell Margin")[0], gi["Margin"], name="Keep Out"
        )[0]
        clear = g.compare("GREATER_THAN", to_outline, keep_out, name="Clear of Outline")[0]
        corner_ok = g.switch(
            "FLOAT", g.boolean("AND", on_cap, clear, name="Corner Inside")[0], 0.0, 1.0, name="1 if Inside"
        )[0]
        # Field on Domain POINT pins the test to the corners (in a face context a point field is adapted to the
        # face first, so position would become the face centre); the face selection then reads the mean over the
        # corners, 1 only when every corner is inside
        corner_ok = g.node(
            "GeometryNodeFieldOnDomain",
            "Corner Inside (points)",
            props={"data_type": "FLOAT", "domain": "POINT"},
            inputs={"Value": corner_ok},
        )["Value"]
        drop = g.compare("LESS_THAN", corner_ok, 0.999, name="Cell Touches Outline")[0]
        cells = g.node(
            "GeometryNodeDeleteGeometry",
            "Keep Inner Cells",
            props={"domain": "FACE", "mode": "ALL"},
            inputs={"Geometry": grid, "Selection": drop},
        )[0]
        # a vertex with four edges but two faces joins two cells at a corner only: drop both cells
        for i in range(1, PINCH_PASSES + 1):
            neighbours = g.node("GeometryNodeInputMeshVertexNeighbors", f"Vertex Neighbours {i}")
            pinch = g.boolean(
                "AND",
                g.compare("EQUAL", neighbours["Vertex Count"], 4, data_type="INT", name=f"4 Edges {i}")[0],
                g.compare("EQUAL", neighbours["Face Count"], 2, data_type="INT", name=f"2 Faces {i}")[0],
                name=f"Pinch Vertex {i}",
            )[0]
            at_pinch = g.node(
                "GeometryNodeFieldOnDomain",
                f"Pinch (points) {i}",
                props={"data_type": "FLOAT", "domain": "POINT"},
                inputs={"Value": g.switch("FLOAT", pinch, 0.0, 1.0, name=f"1 at Pinch {i}")[0]},
            )["Value"]
            cells = g.node(
                "GeometryNodeDeleteGeometry",
                f"Drop Pinched Cells {i}",
                props={"domain": "FACE", "mode": "ALL"},
                inputs={
                    "Geometry": cells,
                    "Selection": g.compare("GREATER_THAN", at_pinch, 0.001, name=f"Pinched {i}")[0],
                },
            )[0]
        for attr, data_type in TRANSFER:
            value = g.node(
                "GeometryNodeSampleNearestSurface",
                f"Nearest {attr}",
                props={"data_type": data_type},
                inputs={
                    "Mesh": gi["Cap"],
                    "Value": g.named(attr, data_type, name=f"{attr} (cap)")["Attribute"],
                    "Sample Position": position,
                },
            )["Value"]
            cells = g.store(cells, attr, value, data_type=data_type, name=f"Cells {attr}")[0]

    with g.frame("Ring"):
        gi = g.inputs("Material", label="Ring")
        inner = boundary_curves(cells, "Cells")
        curves = g.node("GeometryNodeJoinGeometry", "Outline + Inner", inputs={"Geometry": [fine_outline, inner]})[0]
        letter = g.named("et_char_index", "INT", name="Letter of Curve")["Attribute"]
        # Fill Curve writes its mesh letter by letter (Group ID), so the curves go in letter by letter too, the
        # outline before the cell boundaries; then vertex i of the ring is point i of the curves, and the
        # attributes follow by index (the nearest-point fallback is ambiguous where two letters touch)
        curve_count = g.node(
            "GeometryNodeAttributeDomainSize", "Curve Count", props={"component": "CURVE"}, inputs={"Geometry": curves}
        )["Spline Count"]
        order = g.math(
            "ADD",
            letter,
            g.math("DIVIDE", index, g.math("ADD", curve_count, 1.0, name="Curves + 1")[0], name="Index Share")[0],
            name="Letter + Index Share",
        )[0]
        curves = g.node(
            "GeometryNodeSortElements",
            "Curves by Letter",
            props={"domain": "CURVE"},
            inputs={"Geometry": curves, "Sort Weight": order},
        )[0]
        ring = g.node(
            "GeometryNodeFillCurve",
            "Fill Ring",
            inputs={"Curve": curves, "Group ID": letter, "Mode": "Triangles", "Fill Rule": "Even-Odd"},
        )["Mesh"]
        ring = g.node(
            "GeometryNodeSetMaterial", "Ring Material", inputs={"Geometry": ring, "Material": gi["Material"]}
        )[0]
        points = g.node(
            "GeometryNodeCurveToPoints", "Ring Points", inputs={"Curve": curves}, props={"mode": "EVALUATED"}
        )["Points"]
        point_here = g.sample_index(points, position, index, data_type="FLOAT_VECTOR", name="Point at Index")[0]
        same_place = g.compare(
            "LESS_THAN",
            g.vmath("DISTANCE", position, point_here, name="Vertex to Point")["Value"],
            1e-6,
            name="Same Place?",
        )[0]
        nearest_index = g.node(
            "GeometryNodeSampleNearest",
            "Nearest Ring Point",
            inputs={"Geometry": points, "Sample Position": position},
            props={"domain": "POINT"},
        )["Index"]
        source = g.switch("INT", same_place, nearest_index, index, name="Point of Vertex")[0]
        for attr, data_type in TRANSFER:
            value = g.sample_index(
                points,
                g.named(attr, data_type, name=f"{attr} (points)")["Attribute"],
                source,
                data_type=data_type,
                name=f"Ring {attr}",
            )[0]
            ring = g.store(ring, attr, value, data_type=data_type, name=f"Ring {attr} Store")[0]

    with g.frame("Join"):
        gi = g.inputs("Cap", label="Join")
        dense = g.node("GeometryNodeJoinGeometry", "Cells + Ring", inputs={"Geometry": [cells, ring]})[0]
        # weld only where the ring meets the cells (the cells' own vertices and the ring vertices on them); the
        # outline vertices keep the cap's topology, a contour that touches itself included
        at_cells = g.compare(
            "LESS_THAN",
            g.node(
                "GeometryNodeProximity",
                "Distance to Cells",
                props={"target_element": "POINTS"},
                inputs={"Target": cells, "Sample Position": position},
            )["Distance"],
            1e-6,
            name="On a Cell Vertex",
        )[0]
        dense = g.node(
            "GeometryNodeMergeByDistance",
            "Weld Ring",
            inputs={"Geometry": dense, "Selection": at_cells, "Distance": 1e-5},
        )[0]
        normal_z = g.separate_xyz(g.node("GeometryNodeInputNormal", "Normal")["Normal"], name="Normal XYZ")["Z"]
        faces_down = g.compare("LESS_THAN", normal_z, 0.0, name="Faces Down")[0]
        dense = g.node("GeometryNodeFlipFaces", "Face +Z", inputs={"Mesh": dense, "Selection": faces_down})[0]
        has_faces = g.compare(
            "GREATER_THAN",
            g.node(
                "GeometryNodeAttributeDomainSize",
                "Cap Size",
                props={"component": "MESH"},
                inputs={"Geometry": gi["Cap"]},
            )["Face Count"],
            0,
            data_type="INT",
            name="Cap Has Faces",
        )[0]
        dense = g.switch("GEOMETRY", has_faces, gi["Cap"], dense, name="Any Cap?")[0]
    g.set_output("Mesh", dense)
    return g.finish()
