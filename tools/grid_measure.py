"""Measure the grid fill on the built asset (orders 26 and 27): front faces, quads, longest edge in cells, share
of the cap's area in faces with an edge over 2.5 cells, and the text modifier's execution time (least of five).

    PYTHONPATH=src python tools/grid_measure.py        (after build; with the bpy wheel or Blender's Python)

The same numbers as `proto_check` prints for its three acceptance cases, plus the cases the order measured.
"""

import sys

import bpy

sys.path.insert(0, "src")
from easytext_build import paths, rigs  # noqa: E402
from easytext_build.groups import et_solid, registry  # noqa: E402

bpy.ops.wm.open_mainfile(filepath=str(paths.BLEND_FILE))
LONG = "Easy Text Geometry Node Tool v3 Grid"


def measure(settings, label):
    ob = bpy.data.objects.new("m", bpy.data.meshes.new("m"))
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("Text", "NODES")
    mod.node_group = bpy.data.node_groups[registry.MAIN]
    for name, value in settings.items():
        rigs.set_modifier_input(mod, name, value)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    times = []
    for _ in range(5):
        ob.update_tag()
        depsgraph.update()
        times.append(ob.evaluated_get(depsgraph).modifiers["Text"].execution_time * 1000.0)
    geo = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry alive while reading
    mesh = geo.mesh
    groups = [d.value for d in mesh.attributes["et_face_group"].data]
    lines = max(d.value for d in mesh.attributes["et_line_index"].data) + 1
    ys = [v.co.y for v in mesh.vertices]
    cell = (max(ys) - min(ys)) / lines / settings.get("Grid Cells", 48)
    front = [p for p, group in zip(mesh.polygons, groups, strict=True) if group == et_solid.FACE_FRONT]

    def longest(poly):
        return max((mesh.vertices[a].co - mesh.vertices[b].co).length for a, b in poly.edge_keys)

    quads = sum(1 for p in front if len(p.vertices) == 4)
    lmax = max(longest(p) for p in front)
    area = sum(p.area for p in front)
    long_area = sum(p.area for p in front if longest(p) > 2.5 * cell)
    print(
        f"[measure] {label}: cell {cell:.4f}, {len(mesh.polygons)} faces, front {len(front)}, quads {quads}, "
        f"longest {lmax / cell:.2f} cells, long-face area {100 * long_area / area:.1f} %, text {min(times):.0f} ms"
    )


measure({"Fill Mode": "Grid", "Bevel": False}, "Easy Text, 48, no bevel")
measure({"Fill Mode": "Grid", "Bevel": True, "Bevel Width": 0.01}, "Easy Text, 48, bevel 0.01")
measure({"Fill Mode": "Grid", "Bevel": True, "Bevel Width": 0.03}, "Easy Text, 48, bevel 0.03")
measure({"Text": LONG, "Fill Mode": "Grid", "Bevel": True, "Bevel Width": 0.01}, "30 letters, 48, bevel 0.01")
measure({"Fill Mode": "Grid", "Grid Cells": 96, "Bevel": True, "Bevel Width": 0.01}, "Easy Text, 96, bevel 0.01")
measure(
    {"Text": LONG, "Fill Mode": "Grid", "Grid Cells": 200, "Bevel": True, "Bevel Width": 0.01},
    "30 letters, 200 (capped), bevel 0.01",
)
measure({"Fill Mode": "N-gons", "Bevel": True}, "Easy Text, n-gons, bevel (reference)")
