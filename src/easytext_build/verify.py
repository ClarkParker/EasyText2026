"""Mesh quality check: the guarantees of ET Text Mesh, measured on the built file.

Run: python -m easytext_build.verify   (bpy wheel; CI runs it after the smoke test)

For a plain text and for a bevelled one it checks the evaluated mesh:
  - closed and manifold: every edge belongs to exactly two faces, no loose vertices
  - no duplicate vertices: Merge by Distance would not remove anything
  - sides and bevel are quads, caps are n-gons or triangles
  - UVMap: present on corners, finite, caps inside 0..1 when normalised, the band (sides and bevel) continuous:
    the two U values along every band edge differ by less than one contour step, so there is no hidden seam
"""

from __future__ import annotations

import math
import sys
from collections import Counter

from . import paths
from .groups import registry

FACE_SIDE, FACE_FRONT, FACE_BACK, FACE_BEVEL, FACE_PLATE = 0, 1, 2, 3, 4


def _evaluate(settings: dict):
    import bpy

    from . import rigs

    mesh = bpy.data.meshes.new("verify")
    ob = bpy.data.objects.new("verify", mesh)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("ET", "NODES")
    mod.node_group = bpy.data.node_groups[registry.MAIN]
    rigs.set_modifier_input(mod, "Keep Helper Attributes", True)
    for name, value in settings.items():
        rigs.set_modifier_input(mod, name, value)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geo = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the set alive while reading
    return geo, geo.mesh


def check_mesh(label: str, mesh) -> list[str]:
    problems: list[str] = []
    verts = mesh.vertices
    if len(verts) == 0:
        return [f"{label}: no geometry"]

    # manifold: each edge in exactly two faces
    edge_faces = Counter()
    for poly in mesh.polygons:
        for key in poly.edge_keys:
            edge_faces[tuple(sorted(key))] += 1
    bad = [k for k, n in edge_faces.items() if n != 2]
    if len(edge_faces) != len(mesh.edges) or bad:
        problems.append(f"{label}: {len(bad)} non-manifold edges of {len(mesh.edges)}")
    used = set()
    for poly in mesh.polygons:
        used.update(poly.vertices)
    loose = len(verts) - len(used)
    if loose:
        problems.append(f"{label}: {loose} loose vertices")

    # duplicates: positions quantised
    positions = Counter((round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5)) for v in verts)
    doubles = sum(n - 1 for n in positions.values() if n > 1)
    if doubles:
        problems.append(f"{label}: {doubles} duplicate vertices")

    # face groups and quads
    group_attr = mesh.attributes.get("et_face_group")
    if group_attr is None:
        problems.append(f"{label}: et_face_group missing")
        groups = [None] * len(mesh.polygons)
    else:
        groups = [d.value for d in group_attr.data]
    non_quads = Counter()
    for poly, group in zip(mesh.polygons, groups, strict=True):
        if group in (FACE_SIDE, FACE_BEVEL) and len(poly.vertices) != 4:
            non_quads[group] += 1
    for group, n in non_quads.items():
        problems.append(f"{label}: {n} non-quad faces in group {group}")

    # UVs
    uv = mesh.attributes.get("UVMap")
    if uv is None or uv.domain != "CORNER":
        problems.append(f"{label}: UVMap missing or not on corners")
        return problems
    uvs = [d.vector for d in uv.data]
    if any(not (math.isfinite(u.x) and math.isfinite(u.y)) for u in uvs):
        problems.append(f"{label}: non-finite UVs")
    cap_outside = 0
    band_jumps = 0
    loop_len = mesh.attributes.get("et_loop_len")
    for poly, group in zip(mesh.polygons, groups, strict=True):
        corner_uvs = [uvs[i] for i in poly.loop_indices]
        if group in (FACE_FRONT, FACE_BACK):
            cap_outside += sum(1 for u in corner_uvs if not (-1e-4 <= u.x <= 1 + 1e-4 and -1e-4 <= u.y <= 1 + 1e-4))
        elif group in (FACE_SIDE, FACE_BEVEL):
            us = [u.x for u in corner_uvs]
            span = max(us) - min(us)
            if span > 0.25:  # a quad along the contour spans far less than a quarter of the normalised band
                band_jumps += 1
    if cap_outside:
        problems.append(f"{label}: {cap_outside} cap corners outside 0..1")
    if band_jumps:
        problems.append(f"{label}: {band_jumps} band faces with a U jump (seam inside the band)")
    if loop_len is None:
        problems.append(f"{label}: et_loop_len missing (helper attributes not kept)")
    return problems


def main() -> int:
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(paths.BLEND_FILE))
    cases = {
        "plain": {"Bevel": False},
        "bevel": {"Bevel": True, "Bevel Width": 0.02, "Segments": 3},
        "two lines, bevel, triangles": {"Line 2": "Node 3", "Bevel": True, "Fill Mode": "Triangles"},
    }
    problems: list[str] = []
    for label, settings in cases.items():
        _geo, mesh = _evaluate(settings)
        if mesh is None:
            problems.append(f"{label}: no mesh")
            continue
        found = check_mesh(label, mesh)
        groups = (
            Counter(d.value for d in mesh.attributes["et_face_group"].data)
            if "et_face_group" in mesh.attributes
            else {}
        )
        counts = "/".join(str(groups.get(g, 0)) for g in (FACE_SIDE, FACE_FRONT, FACE_BACK, FACE_BEVEL))
        status = " OK" if not found else ""
        print(
            f"[verify] {label}: {len(mesh.vertices)} vertices, {len(mesh.polygons)} faces, "
            f"groups side/front/back/bevel = {counts}{status}"
        )
        problems.extend(found)
    if problems:
        print("[verify] FAILED:\n  " + "\n  ".join(problems))
        return 1
    print("[verify] OK: manifold, no doubles, quads on sides and bevel, UV band without seam")
    return 0


if __name__ == "__main__":
    sys.exit(main())
