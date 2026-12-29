"""Probe: which way glyph contours run and what Fill Curve makes of them, in this Blender build.

Raw nodes only (String to Curves, Realize Instances, Curve to Mesh, Fill Curve), no Easy Text group. Made to
compare two builds of the same Blender version: the cloud session's bpy module and the Blender on the owner's PC
gave different answers on the holes of TrueType glyphs (channel order 9).

Usage:
    blender -b --factory-startup --python tools/fill_probe.py -- <out.json> [font files...]
    python tools/fill_probe.py -- <out.json> [font files...]     (bpy module)

Always probed: the built-in font and DejaVuSansMono.woff2 from this Blender's datafiles.
"""

import hashlib
import json
import pathlib
import sys

import bmesh
import bpy

args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
RESULT = pathlib.Path(args[0]) if args else None
CHARS = "OBae8"


def tree_for(kind, font, char):
    tree = bpy.data.node_groups.new(f"probe {kind}", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes, links = tree.nodes, tree.links
    text = nodes.new("GeometryNodeStringToCurves")
    text.inputs["String"].default_value = char
    if "Font" in text.inputs:
        text.inputs["Font"].default_value = font
    else:
        text.font = font
    realize = nodes.new("GeometryNodeRealizeInstances")
    links.new(text.outputs[0], realize.inputs[0])
    if kind == "outline":
        last = nodes.new("GeometryNodeCurveToMesh")
    else:
        last = nodes.new("GeometryNodeFillCurve")
        if "Mode" in last.inputs:
            last.inputs["Mode"].default_value = "N-gons" if kind == "ngons" else "Triangles"
        else:
            last.mode = "NGONS" if kind == "ngons" else "TRIANGLES"
    links.new(realize.outputs[0], last.inputs[0])
    links.new(last.outputs[0], nodes.new("NodeGroupOutput").inputs[0])
    return tree


def evaluate(tree):
    ob = bpy.data.objects.new("probe", bpy.data.meshes.new("probe"))
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("probe", "NODES").node_group = tree
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(depsgraph), depsgraph=depsgraph)
    bpy.data.objects.remove(ob)
    return mesh


def contours(mesh):
    """Signed area of every contour, largest first; positive is counter-clockwise seen from +Z."""
    parent = list(range(len(mesh.vertices)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    edges = set()
    for edge in mesh.edges:
        a, b = edge.vertices
        edges.add((min(a, b), max(a, b)))
        parent[find(a)] = find(b)
    islands = {}
    for index in range(len(mesh.vertices)):
        islands.setdefault(find(index), []).append(index)
    areas, in_order = [], True
    for members in islands.values():
        # Curve to Mesh without a profile writes the points of a spline in their order.
        in_order &= all((a, b) in edges for a, b in zip(members, members[1:], strict=False))
        points = [mesh.vertices[i].co for i in members]
        area = 0.5 * sum(a.x * b.y - b.x * a.y for a, b in zip(points, points[1:] + points[:1], strict=True))
        areas.append(round(area, 5))
    return sorted(areas, key=abs, reverse=True), in_order


def fill_facts(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    facts = {
        "faces": len(bm.faces),
        "area": round(sum(face.calc_area() for face in bm.faces), 5),
        "loose_edges": sum(1 for edge in bm.edges if not edge.link_faces),
    }
    bm.free()
    return facts


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


fonts = {"built-in": (bpy.data.curves.new("probe font", "FONT").font, None)}
folder = bpy.utils.system_resource("DATAFILES", path="fonts")
shipped = pathlib.Path(folder) / "DejaVuSansMono.woff2" if folder else None
for path in [shipped] + [pathlib.Path(a) for a in args[1:]]:
    if path and path.exists():
        fonts[path.name] = (bpy.data.fonts.load(str(path)), sha256(path))

app = bpy.app
out = {
    "blender": app.version_string,
    "platform": app.build_platform.decode(),
    "branch": app.build_branch.decode(),
    "hash": app.build_hash.decode(),
    "date": app.build_date.decode(),
    "module": bool(app.module) if hasattr(app, "module") else None,
    "fonts": {},
}
print("[fill] build:", {k: v for k, v in out.items() if k != "fonts"})
for name, (font, digest) in fonts.items():
    print(f"[fill] font {name}, sha256 {digest}")
    rows = out["fonts"].setdefault(name, {"sha256": digest, "chars": {}})["chars"]
    for char in CHARS:
        areas, in_order = contours(evaluate(tree_for("outline", font, char)))
        ngons = fill_facts(evaluate(tree_for("ngons", font, char)))
        triangles = fill_facts(evaluate(tree_for("triangles", font, char)))
        outer = [a for a in areas if (a > 0) == (areas[0] > 0)]
        with_holes = round(abs(sum(areas)), 5)
        holes_covered = round(sum(abs(a) for a in outer), 5)
        verdict = "?"
        if len(outer) < len(areas):
            if abs(ngons["area"] - with_holes) < 0.01 * holes_covered:
                verdict = "holes kept"
            elif abs(ngons["area"] - holes_covered) < 0.01 * holes_covered:
                verdict = "holes lost"
        rows[char] = {
            "contours": areas,
            "in_order": in_order,
            "outer": "counter-clockwise" if areas[0] > 0 else "clockwise",
            "area_with_holes": with_holes,
            "area_holes_covered": holes_covered,
            "ngons": ngons,
            "triangles": triangles,
            "ngons_verdict": verdict,
        }
        print(
            f"[fill]   {char!r}: outer contour {rows[char]['outer']}, {len(areas) - len(outer)} hole(s); "
            f"N-gons {ngons['faces']} face(s), area {ngons['area']}, {ngons['loose_edges']} loose edge(s): "
            f"{verdict}; Triangles area {triangles['area']}; expected with holes {with_holes}"
        )
if RESULT:
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    RESULT.write_text(json.dumps(out, indent=1), encoding="utf-8")
print("[fill] done")
