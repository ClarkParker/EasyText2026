"""Mesh quality check: the guarantees of ET Text Mesh, measured on the built file.

Run: python -m easytext_build.verify   (bpy wheel; CI runs it after the smoke test)

For a plain text and for a bevelled one it checks the evaluated mesh:
  - closed and manifold: every edge belongs to exactly two faces, no loose vertices
  - no duplicate vertices: Merge by Distance would not remove anything
  - sides and bevel are quads, caps are n-gons or triangles
  - UVMap: present on corners, finite, caps inside 0..1 when normalised, the band (sides and bevel) continuous:
    the two U values along every band edge differ by less than one contour step, so there is no hidden seam
Before that, every node group of the file: no two inputs and no two outputs of one name, because the builder and the
add-on find them by name.
"""

from __future__ import annotations

import math
import sys
from collections import Counter

from . import mouldings, paths
from .groups import registry
from .groups.et_bevel import NARROWEST, NARROWEST_AT_MOST
from .groups.et_outline import BEVEL_LIMIT

FACE_SIDE, FACE_FRONT, FACE_BACK, FACE_BEVEL, FACE_PLATE = 0, 1, 2, 3, 4
DEPTH, RADIUS, SEGMENTS = 0.1, 0.02, 4  # bevel settings of the profile cases (Depth is the group default)

LEVEL_TOLERANCE = 2e-3  # a bevel vertex this close (in units of r) to a sample's cap distance sits on that ring
WALL_TOLERANCE = 0.02  # a ring vertex this far (in units of r) from its sample's wall distance was pulled off the
# profile by Mesh Bevel's clamped offset at a sharp convex outline corner; its band V is counted, not checked
WIDE_BEVELS = (0.05, 0.1, 0.2)  # bevel widths of the cases that must not cut through themselves (Depth 0.6)
TOUCHING_TEXT = "www.wxyz.vw"
HOLES_TEXT = "OB8ae"  # 5 letters with 7 holes
HOLES_FRONT_FACES = 12  # one cap face per letter plus one per hole, as N-gon fill splits a cap with a hole
ONE_GLYPH_TEXT = "O"  # alone: in Blender 5.2.0 the N-gon fill lost the hole of a single clockwise glyph (order 11)
ONE_GLYPH_FRONT_FACES = 2
SHIPPED_FONT = ("fonts", "DejaVuSansMono.woff2")  # in Blender's own datafiles, every 5.2 install has it


def shipped_font():
    """A font from Blender's datafiles with the TrueType turn (clockwise outer contours)."""
    import os

    import bpy

    path = os.path.join(bpy.utils.system_resource("DATAFILES"), *SHIPPED_FONT)
    for font in bpy.data.fonts:
        if font.filepath == path:
            return font
    return bpy.data.fonts.load(path)


def check_front_faces(label: str, mesh, expected: int) -> list[str]:
    """The front cap has one face per letter and one more per hole: a lost hole shows as a missing face."""
    groups = mesh.attributes.get("et_face_group")
    front = sum(1 for d in groups.data if d.value == FACE_FRONT) if groups else 0
    return (
        [] if front == expected else [f"{label}: {front} front cap faces instead of {expected} (a hole was lost)"]
    )  # built-in font: neighbouring w, v, x, y, z touch at their top corners (order 9)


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
# the named mouldings: the very point lists the group holds (order 21); .ET Profile rounds Segments up to the
# multiple of each, so their shoulders fall on Mesh Bevel's samples
PROFILES.update({name: points for name, (points, _multiple) in mouldings.MOULDINGS.items()})
MULTIPLES = {name: multiple for name, (_points, multiple) in mouldings.MOULDINGS.items()}


def _samples(points, segments):
    """Mesh Bevel's samples of a profile: segments + 1 points linearly by point index over the profile's points
    (`fill_from_custom`, mesh_bevel.cc, v5.3.1; evenly by length for a polyline of equal chords, which every profile
    of .ET Profile is), as (distance to the cap, distance to the wall, arc length from the cap end) in units of r;
    the profile starts on the wall and ends on the cap."""
    arcs = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arcs.append(arcs[-1] + math.dist(a, b))
    length = arcs[-1]
    samples = []
    last = len(points) - 1
    for k in range(segments + 1):
        t = k * last / segments
        i = min(int(t), last - 1)
        f = t - i
        x = points[i][0] + f * (points[i + 1][0] - points[i][0])
        y = points[i][1] + f * (points[i + 1][1] - points[i][1])
        s = arcs[i] + f * (arcs[i + 1] - arcs[i])
        samples.append((1.0 - x, 1.0 - y, length - s))
    return length, samples


def _evaluate(settings: dict, tree: str = registry.MAIN):
    import bpy

    from . import rigs

    mesh = bpy.data.meshes.new("verify")
    ob = bpy.data.objects.new("verify", mesh)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("ET", "NODES")
    mod.node_group = bpy.data.node_groups[tree]
    rigs.set_modifier_input(mod, "Keep Helper Attributes", True)
    for name, value in settings.items():
        rigs.set_modifier_input(mod, name, value)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geo = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the set alive while reading
    return geo, geo.mesh


def check_mesh(label: str, mesh, *, closed_only: bool = False) -> list[str]:
    """The mesh contract; `closed_only` stops after the manifold and doubles checks (crossing outlines keep a
    continuous UV band only per outline, which is not what these cases test)."""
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
    loose_edges = len(mesh.edges) - len(edge_faces)
    if loose_edges or bad:
        problems.append(f"{label}: {len(bad)} non-manifold edges of {len(mesh.edges)}, {loose_edges} in no face")
    used = set()
    for poly in mesh.polygons:
        used.update(poly.vertices)
    loose = len(verts) - len(used)
    if loose:
        problems.append(f"{label}: {loose} loose vertices")

    # duplicates: positions quantised, counted within a letter (letters that touch at a point keep one vertex each
    # there, order 9; the plate and the layers carry -1 and count as one piece)
    letters = _letters(mesh)
    positions = Counter((letters[i], round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5)) for i, v in enumerate(verts))
    doubles = sum(n - 1 for n in positions.values() if n > 1)
    if doubles:
        problems.append(f"{label}: {doubles} duplicate vertices")
    if closed_only:
        return problems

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
    band = []  # (U span, length along the outline) of every side and bevel quad
    loop_len = mesh.attributes.get("et_loop_len")
    et_u = mesh.attributes.get("et_u")
    for poly, group in zip(mesh.polygons, groups, strict=True):
        corner_uvs = [uvs[i] for i in poly.loop_indices]
        if group in (FACE_FRONT, FACE_BACK):
            cap_outside += sum(1 for u in corner_uvs if not (-1e-4 <= u.x <= 1 + 1e-4 and -1e-4 <= u.y <= 1 + 1e-4))
        elif group in (FACE_SIDE, FACE_BEVEL) and loop_len is not None and et_u is not None:
            us = [u.x for u in corner_uvs]
            along = [et_u.data[v].value for v in poly.vertices]
            # the quad's share of its loop; the quad that closes the loop runs from the last point back to the
            # first, so its share is the rest of the loop, not the distance between the two et_u values
            loop = loop_len.data[poly.vertices[0]].value
            length = min(max(along) - min(along), loop - (max(along) - min(along)))
            band.append((max(us) - min(us), length, group))
    if cap_outside:
        problems.append(f"{label}: {cap_outside} cap corners outside 0..1")
    # U runs along the outline at one rate for the whole text, so a quad's U span is its share of the loop times
    # that rate. A seam that is not closed inside the quad spans the rest of the loop instead, many times more.
    rates = sorted(span / length for span, length, group in band if group == FACE_SIDE and length > 1e-6)
    if rates:
        rate = rates[len(rates) // 2]
        band_jumps = sum(1 for span, length, _ in band if span > 2.0 * rate * length + 1e-6)
        if band_jumps:
            problems.append(f"{label}: {band_jumps} band faces with a U jump (seam inside the band)")
    if loop_len is None:
        problems.append(f"{label}: et_loop_len missing (helper attributes not kept)")
    return problems


def _letters(mesh) -> list[int]:
    """et_char_index per vertex (-1 where the attribute is missing or the vertex is not a letter's)."""
    attr = mesh.attributes.get("et_char_index")
    if attr is None or attr.domain != "POINT":
        return [-1] * len(mesh.vertices)
    return [d.value for d in attr.data]


def shells(mesh) -> int:
    """Connected pieces of the mesh (vertices joined by edges)."""
    parent = list(range(len(mesh.vertices)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for edge in mesh.edges:
        a, b = (find(v) for v in edge.vertices)
        if a != b:
            parent[a] = b
    return len({find(i) for i in range(len(mesh.vertices))})


def cutting_pairs(mesh) -> int:
    """Pairs of faces of one letter that cut through each other: their triangles intersect and they share no
    vertex. A sound solid has none; a bevel wider than the stroke it sits on makes them (the inset of one side
    passes the other). Faces of different letters are left out: letters are separate solids that may touch or
    overlap by the font's spacing (order 9), as is the plate: the text stands on it, so its faces touch the
    text's back."""
    import bmesh
    from mathutils.bvhtree import BVHTree

    group_attr = mesh.attributes.get("et_face_group")
    plate = {i for i, d in enumerate(group_attr.data) if d.value == FACE_PLATE} if group_attr else set()
    letters = _letters(mesh)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        tree = BVHTree.FromBMesh(bm, epsilon=0.0)

        def same_letter(a, b):
            return bool({letters[v.index] for v in bm.faces[a].verts} & {letters[v.index] for v in bm.faces[b].verts})

        return sum(
            1
            for a, b in tree.overlap(tree)
            if a < b
            and a not in plate
            and b not in plate
            and same_letter(a, b)
            and not ({v.index for v in bm.faces[a].verts} & {v.index for v in bm.faces[b].verts})
        )
    finally:
        bm.free()


def check_shells(label: str, mesh, expected: int) -> list[str]:
    """Letters that only touch stay separate solids (order 9): one connected piece per letter."""
    found = shells(mesh)
    return (
        [f"{label}: {found} connected pieces instead of {expected} (letters that touch are joined)"]
        if found != expected
        else []
    )


def check_cutting(label: str, mesh) -> list[str]:
    pairs = cutting_pairs(mesh)
    return [f"{label}: {pairs} pairs of faces cut through each other"] if pairs else []


def check_materials(label: str, mesh) -> list[str]:
    """No empty material slot, and every face points at a slot that holds a material (order 3, unit 1: a Set
    Material with an empty material appends an empty slot even when it selects nothing)."""
    slots = [mat.name if mat is not None else None for mat in mesh.materials]
    problems = []
    if None in slots:
        problems.append(f"{label}: empty material slot at {[i for i, s in enumerate(slots) if s is None]} in {slots}")
    used = {poly.material_index for poly in mesh.polygons}
    dangling = sorted(i for i in used if i >= len(slots) or slots[i] is None)
    if dangling:
        problems.append(f"{label}: faces use the slots {dangling} without a material, slots {slots}")
    return problems


def check_plate(label: str, mesh, top_z: float, bottom_z: float) -> list[str]:
    """Plate shading (order 3, unit 3): the corners of the flat top (the plane at `top_z` = -Gap) follow the face
    normal (within 1 degree), and the rim bevel stays smooth (one normal per shared vertex). Faces next to the
    relief are left out: the relief rises above the top plane and is meant to shade smoothly into it.
    Underside (order 7, unit 1): every vertex of a face that looks down lies on the plane `bottom_z`
    = -Gap - Thickness, with Relief on as well (before, the relief showed on the bottom)."""
    import math

    from mathutils import Vector

    groups = [d.value for d in mesh.attributes["et_face_group"].data]
    plate = [poly for poly in mesh.polygons if groups[poly.index] == FACE_PLATE]
    if not plate:
        return [f"{label}: no plate faces"]
    verts, corners = mesh.vertices, mesh.corner_normals
    up = Vector((0.0, 0.0, 1.0))
    one_degree = math.radians(1.0)
    raised = {  # every vertex of a face that rises above the top plane (the relief)
        i for poly in plate if any(verts[j].co.z > top_z + 1e-6 for j in poly.vertices) for i in poly.vertices
    }
    flat = [
        poly
        for poly in plate
        if poly.normal.angle(up) < one_degree
        and all(abs(verts[i].co.z - top_z) < 1e-6 for i in poly.vertices)
        and not raised.intersection(poly.vertices)
    ]
    worst = max((corners[c].vector.angle(poly.normal) for poly in flat for c in poly.loop_indices), default=0.0)
    problems = []
    if not flat:
        problems.append(f"{label}: no flat top face found")
    if worst > one_degree:
        problems.append(f"{label}: top corner normals tilt by up to {math.degrees(worst):.2f} degrees")
    bevel = [
        poly
        for poly in plate
        if one_degree <= poly.normal.angle(up) <= math.radians(89.0)
        and max(verts[i].co.z for i in poly.vertices) <= top_z + 1e-6
    ]
    by_vertex: dict[int, list] = {}
    for poly in bevel:
        for c in poly.loop_indices:
            by_vertex.setdefault(mesh.loops[c].vertex_index, []).append(corners[c].vector)
    split = sum(
        1
        for normals in by_vertex.values()
        if len(normals) > 1 and max(a.angle(b) for a in normals for b in normals) > one_degree
    )
    if split:
        problems.append(f"{label}: the rim bevel is split at {split} of {len(by_vertex)} shared vertices")
    # the underside: every face that looks down at all (the side walls are level, the top and the bevel look up)
    down = [poly for poly in plate if poly.normal.z < -0.02]
    heights = sorted({verts[i].co.z for poly in down for i in poly.vertices})
    if not down:
        problems.append(f"{label}: no underside faces")
    elif heights[0] < bottom_z - 1e-6 or heights[-1] > bottom_z + 1e-6:
        problems.append(
            f"{label}: the underside spans z {heights[0]:.3f} to {heights[-1]:.3f} instead of lying flat at "
            f"{bottom_z:.3f} ({len(heights)} heights on {len(down)} faces)"
        )
    print(
        f"[verify]   {label}: {len(flat)} flat top faces, worst corner tilt {math.degrees(worst):.2f} degrees, "
        f"{len(bevel)} rim bevel faces smooth at {len(by_vertex) - split} of {len(by_vertex)} shared vertices, "
        f"{len(down)} underside faces on {len(heights)} height(s)"
    )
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
    multiple = int(MULTIPLES.get(profile, 1.0))
    segments = math.ceil(SEGMENTS / multiple) * multiple  # what .ET Profile makes of SEGMENTS for this profile
    length, samples = _samples(PROFILES[profile], segments)
    groups = [d.value for d in mesh.attributes["et_face_group"].data]
    uvs = [d.vector for d in mesh.attributes["UVMap"].data]
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    uv_factor = 1.0 / max(max(xs) - min(xs), max(ys) - min(ys))  # Normalize to Text
    limit_attr = mesh.attributes.get(BEVEL_LIMIT)
    widths = [RADIUS] * len(mesh.vertices)
    if limit_attr is not None:
        floor = min(NARROWEST * RADIUS, NARROWEST_AT_MOST)
        widths = [max(min(RADIUS, d.value), floor) for d in limit_attr.data]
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


def check_socket_names() -> list[str]:
    """Two inputs (or two outputs) of one name in a group: whatever looks one up by its name gets the first, so the
    other does nothing (the Duration of the number and of the animation in ET Text Mesh, up to 3.0.30)."""
    import bpy

    found = []
    for tree in bpy.data.node_groups:
        names = Counter((item.in_out, item.name) for item in tree.interface.items_tree if item.item_type == "SOCKET")
        found += [f"{tree.name}: {n} {io.lower()}s named {name!r}" for (io, name), n in names.items() if n > 1]
    print(f"[verify] socket names: {len(bpy.data.node_groups)} groups, double: {found or 'none'}")
    return found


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
    # material slots: the cases of order 3, unit 1 (plate, a layer, both kinds of text)
    layer = {"Layer 1": True, "Layer 1 Material": bpy.data.materials["ET Front"], "Layer 1 Rule": "Every Nth Letter"}
    cases["plate"] = {"Bevel": False, "Plate": True}
    cases["plate, relief"] = {"Bevel": False, "Plate": True, "Relief": True}
    cases["plate, bevel, layer"] = {**bevel, "Plate": True, **layer}
    # a colour layer paints with the shared ET Tint (order 15): no empty slot, every face has a material
    cases["plate, bevel, colour layer"] = {**bevel, "Plate": True, "Layer 1": True, "Layer 1 Mode": "Gradient"}
    cases["control panel, plate"] = {"Plate": True}
    # the euro sign of the built-in font: three outlines that cross (order 3, unit 2); Even-Odd is open
    for rule in ("Even-Odd", "Non-Zero"):
        cases[f"euro, {rule.lower()}"] = {"Text": "€", "Fill Rule": rule, "Bevel": False}
        cases[f"euro, {rule.lower()}, bevel"] = {"Text": "€", "Fill Rule": rule, "Bevel": True, "Bevel Width": 0.01}
    # a bevel far wider than the strokes (owner's report, 3.0.11: Depth 0.6, Bevel Width 0.2 tore the letters):
    # the limit of each point keeps the bevel out of itself at every width
    for width in WIDE_BEVELS:
        cases[f"wide bevel {width}"] = {
            "Line 2": "Geometry Node v3",
            "Depth": 0.6,
            **bevel,
            "Bevel Width": width,
            "Segments": 8,
        }
    # One finding per case is reported, not failing, because the owner decides it (order 3, unit 2); every other
    # finding on these cases (an empty slot, a double, a loose part) fails as on any case (order 7, unit 2).
    # letters that touch at one point (the top corners of w, v, x, y of the built-in font coincide): each letter
    # stays its own solid, with and without the bevel (order 9, point 1)
    touching = {"Text": TOUCHING_TEXT, "Depth": 0.6, "Segments": 8}
    cases["touching letters"] = {**touching, "Bevel": False}
    # a font Blender ships, with the TrueType turn (outer contours clockwise): the holes of O B 8 a e must stay
    # holes, which N-gon fill only does for counter-clockwise outer contours (order 9)
    cases["holes, shipped font"] = {"Text": HOLES_TEXT, "Font": shipped_font(), "Depth": 0.6, "Bevel": False}
    cases["holes, shipped font, bevel"] = {"Text": HOLES_TEXT, "Font": shipped_font(), "Depth": 0.6, "Bevel": True}
    # one glyph alone: Blender 5.2.0 (Linux and Windows) fills a single clockwise glyph as a disc and leaves the
    # hole's edges loose, while several glyphs keep their holes; the outline group's reversal covers both
    cases["holes, one glyph"] = {"Text": ONE_GLYPH_TEXT, "Font": shipped_font(), "Depth": 0.6, "Bevel": False}
    cases["holes, one glyph, bevel"] = {"Text": ONE_GLYPH_TEXT, "Font": shipped_font(), "Depth": 0.6, "Bevel": True}
    cases["touching letters, bevel"] = {**touching, "Bevel": True, "Bevel Width": 0.02}
    # the Grid fill (order 25): the caps as small quads with a ring of triangles, closed and without doubles,
    # with the bevel, with holes, and letters that touch stay their own solids
    cases["grid fill"] = {"Fill Mode": "Grid", "Bevel": False}
    cases["grid fill, bevel"] = {**bevel, "Fill Mode": "Grid"}
    cases["grid fill, holes"] = {"Text": HOLES_TEXT, "Font": shipped_font(), "Fill Mode": "Grid", "Bevel": False}
    cases["touching letters, grid fill"] = {**touching, "Fill Mode": "Grid", "Bevel": False}
    open_findings = {"euro, even-odd": ("non-manifold edges",), "euro, even-odd, bevel": ("non-manifold edges",)}
    problems = check_socket_names()
    walls = None
    for label, settings in cases.items():
        tree = registry.PANEL if label.startswith("control panel") else registry.MAIN
        _geo, mesh = _evaluate(settings, tree)
        if mesh is None:
            problems.append(f"{label}: no mesh")
            continue
        found = check_mesh(label, mesh, closed_only=label.startswith("euro")) + check_materials(label, mesh)
        if label.startswith("plate") or label.endswith("plate"):
            gap = settings.get("Gap", 0.0)
            found += check_plate(label, mesh, top_z=-gap, bottom_z=-gap - settings.get("Thickness", 0.2))
        if settings.get("Bevel") and not label.startswith("euro"):
            found += check_cutting(label, mesh)
        if label.startswith("holes, shipped font"):
            found += check_front_faces(label, mesh, HOLES_FRONT_FACES)
        if label.startswith("holes, one glyph"):
            found += check_front_faces(label, mesh, ONE_GLYPH_FRONT_FACES)
        if label.startswith("touching letters"):
            found += check_shells(label, mesh, expected=len(TOUCHING_TEXT))
        if label in open_findings:
            for line in found:
                if any(kind in line for kind in open_findings[label]):
                    print(f"[verify]   open (order 3, unit 2): {line}")
            found = [line for line in found if not any(kind in line for kind in open_findings[label])]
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
    print(
        "[verify] OK: manifold, no doubles, quads on sides and bevel, UV band without seam, profiles followed, "
        "no empty material slot, no bevel that cuts through itself"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
