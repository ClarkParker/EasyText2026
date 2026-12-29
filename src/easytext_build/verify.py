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
from .groups.et_bevel import NARROWEST
from .groups.et_outline import BEVEL_LIMIT

FACE_SIDE, FACE_FRONT, FACE_BACK, FACE_BEVEL, FACE_PLATE = 0, 1, 2, 3, 4
DEPTH, RADIUS, SEGMENTS = 0.1, 0.02, 4  # bevel settings of the profile cases (Depth is the group default)

LEVEL_TOLERANCE = 2e-3  # a bevel vertex this close (in units of r) to a sample's cap distance sits on that ring
WALL_TOLERANCE = 0.02  # a ring vertex this far (in units of r) from its sample's wall distance was pulled off the
# profile by Mesh Bevel's clamped offset at a sharp convex outline corner; its band V is counted, not checked
V_TOLERANCE = 2e-4  # band V in mesh units (the Ogee is a 33-point polyline in the group, the true arc here)


def _arc(centre, radius, start, end, count=64):
    return [
        (centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a))
        for a in (start + (end - start) * i / count for i in range(count + 1))
    ]


# the profiles of .ET Profile in profile coordinates: from the wall end (0, 1) to the cap end (1, 0)
PROFILES = {
    "Round": _arc((0.0, 0.0), 1.0, math.pi / 2, 0.0),
    "Chamfer": [(0.0, 1.0), (1.0, 0.0)],
    "Ogee": _arc((0.0, 0.5), 0.5, math.pi / 2, 0.0) + _arc((1.0, 0.5), 0.5, math.pi, 3 * math.pi / 2)[1:],
    "Step": [(0.0, 1.0), (0.5, 1.0), (0.5, 0.5), (1.0, 0.5), (1.0, 0.0)],
}


def _samples(points, segments):
    """Mesh Bevel's samples of a profile, segments + 1 points evenly by length, as (distance to the cap, distance
    to the wall, arc length from the cap end) in units of r; the profile starts on the wall and ends on the cap."""
    arcs = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arcs.append(arcs[-1] + math.dist(a, b))
    length = arcs[-1]
    samples = []
    for k in range(segments + 1):
        s = length * k / segments
        i = max(0, min(len(points) - 2, next(j for j in range(len(arcs)) if arcs[j] >= s - 1e-12) - 1))
        span = arcs[i + 1] - arcs[i]
        t = 0.0 if span == 0.0 else (s - arcs[i]) / span
        x = points[i][0] + t * (points[i + 1][0] - points[i][0])
        y = points[i][1] + t * (points[i + 1][1] - points[i][1])
        samples.append((1.0 - x, 1.0 - y, length - s))
    return length, samples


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


def wall_tree(mesh):
    """BVH of the walls (face group side) of the un-bevelled solid: a bevel vertex's distance to it is r (1 - y)."""
    from mathutils.bvhtree import BVHTree

    groups = [d.value for d in mesh.attributes["et_face_group"].data]
    walls = [list(poly.vertices) for poly, group in zip(mesh.polygons, groups, strict=True) if group == FACE_SIDE]
    return BVHTree.FromPolygons([v.co.copy() for v in mesh.vertices], walls)


def check_profile(label: str, mesh, profile: str, walls) -> list[str]:
    """The bevel follows the profile: its ring vertices sit at the cap distances of Mesh Bevel's profile samples
    (a chamfer gives evenly spaced levels, a straight 45 degree cut), and the band V across the bevel is the arc
    length along the profile, so the UV band stays continuous and undistorted for every profile type. A vertex is
    located by its distance to the cap plane and, between samples at the same cap distance, by its distance to the
    wall plane of the un-bevelled solid, as .ET Text UV does. Both are measured in units of the bevel width at
    that vertex: the radius, or less where .ET Bevel narrowed the bevel at a sharp corner (et_bevel_limit); V is
    in units of the radius everywhere. Vertices between the levels (the patches Mesh Bevel builds at outline
    corners) and ring vertices pulled towards the walls by the clamped offset at sharp convex corners get an
    approximate V; they are counted, not checked."""
    problems: list[str] = []
    length, samples = _samples(PROFILES[profile], SEGMENTS)
    groups = [d.value for d in mesh.attributes["et_face_group"].data]
    uvs = [d.vector for d in mesh.attributes["UVMap"].data]
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    uv_factor = 1.0 / max(max(xs) - min(xs), max(ys) - min(ys))  # Normalize to Text
    limit_attr = mesh.attributes.get(BEVEL_LIMIT)
    widths = [RADIUS] * len(mesh.vertices)
    if limit_attr is not None:
        widths = [max(min(RADIUS, d.value), NARROWEST * RADIUS) for d in limit_attr.data]
    levels = set()
    corners = patches = clamped = narrowed = v_errors = 0
    for poly, group in zip(mesh.polygons, groups, strict=True):
        if group != FACE_BEVEL:
            continue
        for vert_index, loop_index in zip(poly.vertices, poly.loop_indices, strict=True):
            corners += 1
            co = mesh.vertices[vert_index].co
            width = widths[vert_index]
            narrowed += width < RADIUS * (1 - 1e-6)
            front = co.z > DEPTH / 2
            zn = (DEPTH - co.z) / width if front else co.z / width
            candidates = [sample for sample in samples if abs(sample[0] - zn) <= LEVEL_TOLERANCE]
            if not candidates:
                patches += 1
                continue
            levels.add(round(zn, 3) + 0.0)  # + 0.0 turns -0.0 into 0.0
            location, normal, _index, _distance = walls.find_nearest(co)
            wn = abs((co - location).dot(normal)) / width  # distance to the wall plane, as the UV group measures
            _cap, wall, arc = min(candidates, key=lambda sample: abs(sample[1] - wn))
            if abs(wall - wn) > WALL_TOLERANCE:
                clamped += 1
                continue
            arc *= RADIUS
            expected = RADIUS * length + (DEPTH - 2 * RADIUS) + (RADIUS * length - arc) if front else arc
            if abs(uvs[loop_index].y / uv_factor - expected) > V_TOLERANCE:
                v_errors += 1
    if profile == "Chamfer":
        expected_levels = {round(k / SEGMENTS, 3) for k in range(SEGMENTS + 1)}
        if levels != expected_levels:
            problems.append(
                f"{label}: bevel levels {sorted(levels)} are not the straight cut {sorted(expected_levels)}"
            )
    if patches + clamped > corners * 0.05:
        problems.append(f"{label}: {patches + clamped} of {corners} bevel corners lie off the profile")
    if v_errors:
        problems.append(f"{label}: {v_errors} ring corners whose band V is not the arc length along the profile")
    print(
        f"[verify]   {label}: {corners} bevel corners, {patches} in corner patches, {clamped} at clamped corners, "
        f"{narrowed} on a narrowed bevel"
    )
    return problems


def main() -> int:
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(paths.BLEND_FILE))
    bevel = {"Bevel": True, "Bevel Width": RADIUS, "Segments": SEGMENTS}
    cases = {
        "plain": {"Bevel": False},
        "bevel": {**bevel, "Segments": 3},
        "two lines, bevel, triangles": {"Line 2": "Node 3", "Bevel": True, "Fill Mode": "Triangles"},
    }
    for profile in PROFILES:
        cases[f"{profile.lower()} profile"] = {**bevel, "Profile Type": profile}
    problems: list[str] = []
    walls = None
    for label, settings in cases.items():
        _geo, mesh = _evaluate(settings)
        if mesh is None:
            problems.append(f"{label}: no mesh")
            continue
        found = check_mesh(label, mesh)
        if label == "plain":
            walls = wall_tree(mesh)
        if label.endswith(" profile") and not found and walls is not None:
            found = check_profile(label, mesh, settings["Profile Type"], walls)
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
    print("[verify] OK: manifold, no doubles, quads on sides and bevel, UV band without seam, profiles followed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
