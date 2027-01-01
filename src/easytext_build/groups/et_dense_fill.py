"""Dense fill: a flat cap as an even grid of quads with a ring of small triangles at its edge.

Order 25 made this the Grid fill of the flat cap before the extrusion (docs/08 §3i, point c); order 26 moved it
behind the bevel, onto the cap the bevel leaves, and into `.ET Dense Caps`. Fill Curve gives one n-gon (or a fan
of long triangles) per letter, and nothing bends or displaces such a cap: every vertex sits on the outline (§3h,
K04). This group takes one flat, attributed cap, facing +Z, whose boundary is already cut to the cell (the outline
was subdivided in `.ET Solid`, so the side walls and the bevel strips share those points), and rebuilds it with
interior vertices:

  1. the boundary of the cap as curves, as it is: a new point on it would be a T-junction with the bevel;
  2. a grid of Cell Size over the cap's bounds; a cell stays when nine sample points (corners, edge midpoints,
     centre) lie on the cap and farther than 0.5 cells from the boundary: every point of a cell is within 0.36
     cells of a sample, so the boundary cannot pass through such a cell; and no two kept cells touch at a corner
     only (Mesh to Curve would split such a boundary there and the ring would not close);
  3. the ring between the boundary and the kept cells, filled with Fill Curve (Triangles, Even-Odd) per letter;
     the grid vertices that pass the test but belong to no kept cell go in as one-point curves (Fill Curve keeps
     them as interior vertices, checked in 5.3.1), so a stroke too narrow for a cell still gets vertices inside,
     and the ring's triangles stay about a cell long instead of spanning the stroke;
  4. cells and ring joined (the ring lifted to the cap's plane: Fill Curve writes at z = 0), and only the vertices
     the ring shares with the cells welded: boundary vertices stay as the cap has them, so letters or strokes that
     touch at one point keep a vertex each, as in the n-gon cap.

A cap without faces (no text) passes through unchanged.

The letter data (et_char_index, et_pivot, et_u, ...) is taken from the cap: for the ring by point index, as
.ET Solid does (Fill Curve keeps the order of its points), for the cells from the nearest face, which is
unambiguous inside a letter. Holes and touching letters come out as the n-gon cap has them.
"""

from ..core import GroupBuilder

NAME = ".ET Dense Fill"
PINCH_PASSES = 2  # dropping a cell at a pinch can leave a new pinch; two passes cover the grids seen
MARGIN = (
    0.5  # cells; nine samples this far from the outline keep it out of the cell (the farthest cell point is 0.36 away)
)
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
    g = GroupBuilder(NAME, description="A flat cap as a grid of quads with a ring of small triangles at its edge.")
    g.input("Cap", "geometry", description="The flat cap with its point attributes, facing +Z, edge cut to the cell.")
    g.input("Cell Size", "float", 0.02, min=0.0001, max=10.0, subtype="DISTANCE", description="Edge of a grid cell.")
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
        gi = g.inputs("Cap", label="Outline")
        outline = boundary_curves(gi["Cap"], "Cap")
        outline_edges = g.node("GeometryNodeCurveToMesh", "Outline Edges", inputs={"Curve": outline})[0]

    with g.frame("Cells"):
        gi = g.inputs("Cap", "Cell Size", "Material", label="Cells")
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
        keep_out = g.math("MULTIPLY", cell, MARGIN, name="Keep Out")[0]
        clear = g.compare("GREATER_THAN", to_outline, keep_out, name="Clear of Outline")[0]
        inside = g.boolean("AND", on_cap, clear, name="Sample Inside")[0]
        inside_f = g.switch("FLOAT", inside, 0.0, 1.0, name="1 if Inside")[0]
        # Field on Domain POINT pins the test to the corners and EDGE to the edge midpoints (position adapted to
        # an edge is its midpoint); read in the face context each gives the mean over the face's corners or
        # edges, 1 only when all pass. The same test in the face context itself samples the face centre.
        at_corners = g.node(
            "GeometryNodeFieldOnDomain",
            "Inside (corners)",
            props={"data_type": "FLOAT", "domain": "POINT"},
            inputs={"Value": inside_f},
        )["Value"]
        at_edges = g.node(
            "GeometryNodeFieldOnDomain",
            "Inside (edge midpoints)",
            props={"data_type": "FLOAT", "domain": "EDGE"},
            inputs={"Value": inside_f},
        )["Value"]
        cell_ok = g.boolean(
            "AND",
            g.boolean(
                "AND",
                g.compare("GREATER_THAN", at_corners, 0.999, name="All Corners Inside")[0],
                g.compare("GREATER_THAN", at_edges, 0.999, name="All Midpoints Inside")[0],
                name="Corners and Midpoints",
            )[0],
            inside,
            name="Cell Inside",
        )[0]
        drop = g.boolean("NOT", cell_ok, name="Cell Touches Outline")[0]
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
        # grid vertices inside the cap but on no kept cell: supports for the ring (one-point curves)
        lone = g.node(
            "GeometryNodeMeshToPoints",
            "Grid Vertices Inside",
            props={"mode": "VERTICES"},
            inputs={"Mesh": grid, "Selection": inside},
        )["Points"]
        on_cell = g.compare(
            "LESS_THAN",
            g.node(
                "GeometryNodeProximity",
                "Distance to Cell Vertices",
                props={"target_element": "POINTS"},
                inputs={"Target": cells, "Sample Position": position},
            )["Distance"],
            1e-6,
            name="On a Kept Cell",
        )[0]
        lone = g.node(
            "GeometryNodeDeleteGeometry",
            "Drop Cell Vertices",
            props={"domain": "POINT", "mode": "ALL"},
            inputs={"Geometry": lone, "Selection": on_cell},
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
            lone = g.store(lone, attr, value, data_type=data_type, name=f"Lone {attr}")[0]
        lone_curves = g.node(
            "GeometryNodePointsToCurves", "Lone Points as Curves", inputs={"Points": lone, "Curve Group ID": index}
        )["Curves"]

    with g.frame("Ring"):
        gi = g.inputs("Material", label="Ring")
        inner = boundary_curves(cells, "Cells")
        curves = g.node(
            "GeometryNodeJoinGeometry", "Outline + Inner + Lone", inputs={"Geometry": [outline, inner, lone_curves]}
        )[0]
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
        # Fill Curve writes its mesh at z = 0 (node_geo_curve_fill.cc, v5.3.1): the ring is lifted to the cap's plane
        ring = g.node(
            "GeometryNodeSetPosition",
            "Ring to Cap Plane",
            inputs={
                "Geometry": ring,
                "Offset": g.combine_xyz(0.0, 0.0, g.separate_xyz(centre, name="Centre XYZ")["Z"], name="Cap Height")[0],
            },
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
