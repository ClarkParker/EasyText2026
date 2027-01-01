"""Checks of the effect stage (orders 25 and 26): .ET Select, the Grid fill behind the bevel and ET Effect with the
module operators.

Run: python -m easytext_build.proto_check (after build). The text comes from `ET Text Mesh` as a user gets it
(the letter data on its output); a second modifier holds the effect or the selection under test.
"""

from collections import defaultdict

from . import paths, rigs
from .core import GroupBuilder
from .groups import et_effects, et_select, et_solid, registry

STAGE_TREE = "Proto Stage"
TOL = 1e-6


def _text_object(settings: dict):
    import bpy

    mesh = bpy.data.meshes.new("proto")
    ob = bpy.data.objects.new("proto", mesh)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("Text", "NODES")
    mod.node_group = bpy.data.node_groups[registry.MAIN]
    for name, value in settings.items():
        rigs.set_modifier_input(mod, name, value)
    return ob


def _stage(ob, effect: dict, select: dict, *, custom: bool = False, weight_only: bool = False) -> None:
    """The second modifier, fresh each time: `ET Effect` itself with the given inputs set on the modifier (the
    product path), or the weight of .ET Select stored as `w` on faces; `custom` wraps ET Effect in a small tree
    that wires a closure of the check (lift by Strength × Weight along Z) into the Operator input."""
    import bpy

    old = ob.modifiers.get("Stage")
    if old is not None:
        ob.modifiers.remove(old)
    mod = ob.modifiers.new("Stage", "NODES")
    if not weight_only and not custom:
        mod.node_group = bpy.data.node_groups[et_effects.NAME]
        for name, value in {**effect, **select}.items():
            rigs.set_modifier_input(mod, name, value)
        return
    g = GroupBuilder(STAGE_TREE, is_modifier=True)
    g.input("Geometry", "geometry")
    g.output("Geometry", "geometry")
    gi = g.inputs("Geometry")
    if weight_only:
        weight = g.group(et_select.NAME, inputs={"Geometry": gi["Geometry"], **select})["Weight"]
        out = g.store(gi["Geometry"], "w", weight, domain="FACE", data_type="FLOAT", name="Store w")[0]
    else:
        zone_in, zone_out = g.closure("Lift", et_effects.CONTRACT_IN, et_effects.CONTRACT_OUT)
        rise = g.math("MULTIPLY", zone_in["Strength"], zone_in["Weight"], name="Rise")[0]
        lifted = g.node(
            "GeometryNodeSetPosition",
            "Lift",
            inputs={"Geometry": zone_in["Geometry"], "Offset": g.combine_xyz(0.0, 0.0, rise, name="Up")[0]},
        )[0]
        g.set_input(zone_out, "Geometry", lifted)
        inputs = {"Geometry": gi["Geometry"], **effect, **select, "Operator": zone_out["Closure"], "Effect": "Custom"}
        out = g.group(et_effects.NAME, inputs=inputs)["Geometry"]
    g.set_output("Geometry", out)
    mod.node_group = g.finish()


def _time(ob, repeats: int = 5) -> float:
    """The text modifier's execution time in ms, the least of `repeats` evaluations (order 27 a)."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    times = []
    for _ in range(repeats):
        ob.update_tag()
        depsgraph.update()
        times.append(ob.evaluated_get(depsgraph).modifiers["Text"].execution_time * 1000.0)
    return min(times)


def _mesh(ob):
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    ob.update_tag()
    depsgraph.update()
    geo = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the set alive while reading
    return geo, geo.mesh


def _values(mesh, name):
    data = mesh.attributes[name].data
    return (
        [d.vector.copy() for d in data]
        if mesh.attributes[name].data_type == "FLOAT_VECTOR"
        else [d.value for d in data]
    )


def _positions(mesh):
    return [v.co.copy() for v in mesh.vertices]


def _by_letter(mesh):
    letters = _values(mesh, "et_char_index")
    groups = defaultdict(list)
    for index, letter in enumerate(letters):
        groups[letter].append(index)
    return groups


def check_select() -> list[str]:
    import bpy

    problems: list[str] = []
    ob = _text_object({"Text": "Easy Text", "Bevel": False})
    every = {"Rule": "Every Element"}

    alive = []  # the evaluated geometry sets, so a mesh stays readable after the next evaluation

    def weights(select):
        _stage(ob, {}, select, weight_only=True)
        geo, mesh = _mesh(ob)
        alive.append(geo)
        letter = _values(mesh, "et_letter_index")
        word = _values(mesh, "et_word_index")
        rows = []
        for poly, w, group in zip(mesh.polygons, _values(mesh, "w"), _values(mesh, "et_face_group"), strict=True):
            v = poly.vertices[0]
            rows.append((w, letter[v], word[v], group))
        return mesh, rows

    def expect(label, rows, rule):
        wrong = [
            (w, letter, word, group) for w, letter, word, group in rows if abs(w - rule(letter, word, group)) > TOL
        ]
        if wrong:
            problems.append(f"select, {label}: {len(wrong)} of {len(rows)} faces off, first {wrong[:3]}")

    _mesh_, rows = weights({"Rule": "Every Nth", "N": 2})
    expect("every 2nd letter", rows, lambda letter, word, group: 1.0 if letter % 2 == 0 else 0.0)
    _mesh_, rows = weights({"Rule": "Range", "Range Start": 0.0, "Range End": 0.5, "Shape": "Square"})
    expect("range 0..0.5 of 8 letters", rows, lambda letter, word, group: 1.0 if letter <= 3 else 0.0)
    _mesh_, rows = weights({"Basis": "Words", "Rule": "Every Nth", "N": 2})
    expect("every 2nd word", rows, lambda letter, word, group: 1.0 if word % 2 == 0 else 0.0)
    _mesh_, rows = weights({**every, "Face Side": "Front"})
    expect("front faces", rows, lambda letter, word, group: 1.0 if group == et_solid.FACE_FRONT else 0.0)
    _mesh_, rows = weights({**every, "Invert": True})
    expect("inverted", rows, lambda letter, word, group: 0.0)
    mesh, rows = weights({"Rule": "Random", "Share": 0.5, "Select Seed": 3})
    per_letter = defaultdict(set)
    for w, letter, _word, _group in rows:
        per_letter[letter].add(round(w, 6))
    if any(len(values) != 1 or not values <= {0.0, 1.0} for values in per_letter.values()):
        problems.append(f"select, random: weights not one of 0 or 1 per letter: {dict(per_letter)}")
    # a sphere falloff around the first letter's pivot takes that letter alone
    letters = _values(mesh, "et_letter_index")
    pivot = _values(mesh, "et_pivot")[letters.index(0)]
    origin = bpy.data.objects.new("proto origin", None)
    bpy.context.scene.collection.objects.link(origin)
    origin.location = pivot
    _mesh_, rows = weights({**every, "Falloff": "Sphere", "Origin": origin, "Radius": 0.1, "Feather": 0.0})
    expect("sphere falloff at letter 0", rows, lambda letter, word, group: 1.0 if letter == 0 else 0.0)
    print(f"[proto] select: 7 rules, 'Easy Text' ({len(rows)} faces): nth, range, words, front, invert, random, sphere")
    return problems


LONG_LINE = "Easy Text Geometry Node Tool v3 Grid"  # 30 letters and more on one line
GRID_CASES = (  # order 26 (a): the cap behind the bevel, whatever the bevel width, on short and long lines
    ("Easy Text, 48 cells, bevel 0.01", {"Text": "Easy Text", "Bevel": True, "Bevel Width": 0.01}),
    ("Easy Text, 48 cells, bevel 0.03", {"Text": "Easy Text", "Bevel": True, "Bevel Width": 0.03}),
    ("30 letters, 48 cells, bevel 0.01", {"Text": LONG_LINE, "Bevel": True, "Bevel Width": 0.01}),
)
LONG_EDGE = 2.5  # cells; at most LONG_SHARE of the cap's area may lie in faces with an edge longer than this
LONG_SHARE = 0.10


def _front_faces(mesh):
    groups = _values(mesh, "et_face_group")
    return [poly for poly, group in zip(mesh.polygons, groups, strict=True) if group == et_solid.FACE_FRONT]


def check_grid() -> list[str]:
    """Acceptance of order 26 (a), numbers printed: for each case the cell, the front faces and quads, the longest
    front edge in cells and the share of the cap's area in faces with an edge over 2.5 cells (at most 10 %); and
    FN Displace moves vertices inside every letter (vertices whose faces are all front faces)."""
    problems: list[str] = []
    for label, settings in GRID_CASES:
        ob = _text_object({"Fill Mode": "Grid", "Grid Cells": 48, **settings})
        _geo, mesh = _mesh(ob)
        front = _front_faces(mesh)
        ys = [v.co.y for v in mesh.vertices]
        cell = (max(ys) - min(ys)) / 48  # one line: the line height over Grid Cells
        longest = 0.0
        long_area = 0.0
        area = 0.0
        for poly in front:
            edges = max((mesh.vertices[a].co - mesh.vertices[b].co).length for a, b in poly.edge_keys)
            longest = max(longest, edges)
            area += poly.area
            if edges > LONG_EDGE * cell:
                long_area += poly.area
        quads = sum(1 for poly in front if len(poly.vertices) == 4)
        share = long_area / area if area else 1.0
        print(
            f"[proto] grid, {label}: cell {cell:.4f}, {len(front)} front faces, {quads} quads, longest edge "
            f"{longest / cell:.2f} cells, {share * 100:.1f} % of the cap in faces with an edge over {LONG_EDGE} cells"
        )
        if share > LONG_SHARE:
            problems.append(
                f"grid, {label}: {share * 100:.1f} % of the cap in long faces, allowed {LONG_SHARE * 100:.0f} %"
            )
        # the time of the whole text, Grid against N-gons (order 27 a; the PC's numbers count, these are the
        # container's, single-threaded parts slower there)
        grid_ms = _time(ob)
        rigs.set_modifier_input(ob.modifiers["Text"], "Fill Mode", "N-gons")
        ngon_ms = _time(ob)
        rigs.set_modifier_input(ob.modifiers["Text"], "Fill Mode", "Grid")
        print(f"[proto] grid, {label}: text {grid_ms:.0f} ms, the same with N-gons {ngon_ms:.0f} ms")

        # vertices inside the strokes: every face around them is a front face; Displace must move some in every letter
        groups = _values(mesh, "et_face_group")
        around = defaultdict(set)
        for poly, group in zip(mesh.polygons, groups, strict=True):
            for v in poly.vertices:
                around[v].add(group)
        inside = {v for v, seen in around.items() if seen == {et_solid.FACE_FRONT}}
        letters = _values(mesh, "et_char_index")
        base = _positions(mesh)
        _stage(ob, {"Effect": "Displace", "Amount": 0.1, "Scale": 3.0, "Strength": 1.0}, {"Rule": "Every Element"})
        _geo, mesh = _mesh(ob)
        if len(mesh.vertices) != len(base):
            problems.append(f"grid, {label}: the vertex count changed under Displace")
            continue
        moved_inside = defaultdict(int)
        inside_count = defaultdict(int)
        for v in inside:
            inside_count[letters[v]] += 1
            if (mesh.vertices[v].co - base[v]).length > TOL:
                moved_inside[letters[v]] += 1
        still = sorted(letter for letter in set(letters) if letter >= 0 and moved_inside[letter] == 0)
        print(
            f"[proto] grid, {label}: vertices inside the strokes per letter "
            f"{[inside_count[k] for k in sorted(inside_count)]}, moved by Displace in {len(moved_inside)} letters"
        )
        if still:
            problems.append(f"grid, {label}: Displace moved no vertex inside letters {still}")
    return problems


def check_effects() -> list[str]:
    import bpy

    problems: list[str] = []
    twist = {"Effect": "Deform", "Deform Mode": "Twist", "Axis": "Y", "Amount": 90.0, "Strength": 1.0}

    # two identical letters: the twist per letter in the letter's frame is the same for both
    ob = _text_object({"Text": "ll", "Bevel": False, "Depth": 0.2})
    _geo, mesh = _mesh(ob)
    base = _positions(mesh)
    letters = _by_letter(mesh)
    pivots = _values(mesh, "et_pivot")
    _stage(ob, {"Effect": "None"}, {})
    _geo, mesh = _mesh(ob)
    if (
        len(mesh.vertices) != len(base)
        or max((a - b).length for a, b in zip(_positions(mesh), base, strict=True)) > TOL
    ):
        problems.append("effects, none: the mesh is not the text as it came")

    def relative(positions, pivots=pivots, letters=letters):
        return {
            letter: sorted(tuple(round(c, 4) for c in positions[i] - pivots[i]) for i in indices)
            for letter, indices in letters.items()
        }

    _stage(ob, twist, {})
    _geo, mesh = _mesh(ob)
    twisted = _positions(mesh)
    moved = max((a - b).length for a, b in zip(twisted, base, strict=True))
    if moved < 1e-3:
        problems.append(f"effects, twist: nothing moved (largest move {moved:.5f})")
    rel = relative(twisted)
    if rel[0] != rel[1]:
        problems.append("effects, twist: the two l's differ relative to their pivots (the letter frame failed)")
    _stage(ob, {**twist, "Letter Frame": False}, {})
    _geo, mesh = _mesh(ob)
    if relative(_positions(mesh))[0] == relative(_positions(mesh))[1]:
        problems.append("effects, twist in the text frame: both l's deformed alike, so the frame switch did nothing")
    _stage(ob, twist, {"Rule": "Every Nth", "N": 2})
    _geo, mesh = _mesh(ob)
    part = _positions(mesh)
    if max((part[i] - base[i]).length for i in letters[1]) > TOL:
        problems.append("effects, twist on every 2nd letter: the second l moved")
    if max((part[i] - base[i]).length for i in letters[0]) < 1e-3:
        problems.append("effects, twist on every 2nd letter: the first l did not move")
    _stage(ob, {**twist, "Strength": 0.5}, {})
    _geo, mesh = _mesh(ob)
    half = _positions(mesh)
    off = max(((h - b) - (t - b) * 0.5).length for h, t, b in zip(half, twisted, base, strict=True))
    if off > 1e-5:
        problems.append(f"effects, twist at strength 0.5: not half the move of strength 1 (off by {off:.6f})")
    print(
        f"[proto] deform: twist on 'll' moves up to {moved:.3f}, alike per letter, half at Strength 0.5, by selection"
    )

    # displacement: only the selected letters move, by at most Amount, and the Grid fill moves its inner vertices
    moved_counts = {}
    for fill in ("Grid", "N-gons"):
        ob = _text_object({"Text": "Easy", "Fill Mode": fill, "Bevel": False, "Depth": 0.2})
        _geo, mesh = _mesh(ob)
        base = _positions(mesh)
        letters = _by_letter(mesh)
        _stage(ob, {"Effect": "Displace", "Amount": 0.1, "Scale": 3.0, "Strength": 1.0}, {"Rule": "Every Nth", "N": 2})
        _geo, mesh = _mesh(ob)
        if len(mesh.vertices) != len(base):
            problems.append(f"effects, displace ({fill}): the vertex count changed")
            continue
        moves = [(a - b).length for a, b in zip(_positions(mesh), base, strict=True)]
        if max(moves[i] for i in letters[1] + letters[3]) > TOL:
            problems.append(f"effects, displace ({fill}): an unselected letter moved")
        if max(moves) > 0.1 + TOL:
            problems.append(f"effects, displace ({fill}): a vertex moved {max(moves):.4f}, more than Amount")
        moved_counts[fill] = sum(1 for m in moves if m > TOL)
    if moved_counts.get("Grid", 0) <= moved_counts.get("N-gons", 0):
        problems.append(f"effects, displace: the Grid fill moved {moved_counts} vertices, no more than the n-gons")
    print(f"[proto] displace: moved vertices {moved_counts}, selected letters only, within Amount")

    # the letter frame after the animation: the stagger leaves the first l under way and the second waiting, so
    # the text moved them differently; et_pivot went with each letter, and the twist about it is the same for both
    motion = {"Text": "ll", "Bevel": False, "Depth": 0.2}
    moving = {
        **motion,
        "Animate": True,
        "Start": 0,
        "Duration": 40,
        "Stagger": 30.0,  # frames per letter: at frame 10 the first l is under way, the second still waits
        "Offset": (0.4, 0.3, 0.0),
        "Hide Before Start": False,
    }
    still = _text_object(motion)
    _geo, mesh = _mesh(still)
    rest = _positions(mesh)
    rest_pivots = _values(mesh, "et_pivot")
    ob = _text_object(moving)
    bpy.context.scene.frame_set(10)
    _geo, mesh = _mesh(ob)
    base = _positions(mesh)
    letters = _by_letter(mesh)
    pivots = _values(mesh, "et_pivot")
    progress = _values(mesh, "et_weight")
    if len(base) != len(rest):
        problems.append(f"effects, frame: the animated text has {len(base)} vertices, the still one {len(rest)}")
    else:
        shifts = {}
        for letter, indices in letters.items():
            shift = sum((base[i] - rest[i] for i in indices), base[indices[0]] * 0.0) / len(indices)
            shifts[letter] = shift
            off = max(((pivots[i] - rest_pivots[i]) - shift).length for i in indices)
            if off > 1e-4:
                problems.append(
                    f"effects, frame: letter {letter} moved by {tuple(shift)}, its et_pivot by another way ({off:.4f})"
                )
        if (shifts[0] - shifts[1]).length < 1e-3:
            problems.append(f"effects, frame: the stagger left both letters at the same place {tuple(shifts[0])}")
        weights = {letter: round(progress[indices[0]], 3) for letter, indices in letters.items()}
        _stage(ob, twist, {})
        _geo, mesh = _mesh(ob)
        rel = relative(_positions(mesh), pivots, letters)
        if rel[0] != rel[1]:
            problems.append("effects, frame: after the animation the two l's twist differently about their pivots")
        # Follow Animation: the effect scales with how far the letter has arrived (1 - et_weight), so a letter
        # that has not started (et_weight 1, fully away) does not move and one under way does
        follow = {"Effect": "Displace", "Amount": 0.1, "Scale": 3.0, "Strength": 1.0, "Follow Animation": True}
        _stage(ob, follow, {"Rule": "Every Element"})
        _geo, mesh = _mesh(ob)
        moved = {
            letter: max((mesh.vertices[i].co - base[i]).length for i in indices) for letter, indices in letters.items()
        }
        if not any(w >= 1 for w in weights.values()) or not any(w < 1 for w in weights.values()):
            problems.append(
                f"effects, follow: the test needs one started and one waiting letter, got weights {weights}"
            )
        for letter, w in weights.items():
            if (w >= 1) != (moved[letter] < TOL):
                problems.append(f"effects, follow: letter {letter} still away by {w} moved {moved[letter]:.4f}")
        print(
            f"[proto] frame: letters shifted by {[tuple(round(c, 3) for c in shifts[k]) for k in sorted(shifts)]}, "
            f"pivots with them, twist alike; Follow Animation with letters away by {weights}: moved {moved}"
        )

    # scatter adds geometry where the weight is above 0 and nothing where it is 0; a custom closure runs
    ob = _text_object({"Text": "Easy", "Bevel": False, "Depth": 0.2})
    _geo, mesh = _mesh(ob)
    base_count = len(mesh.vertices)
    base = _positions(mesh)
    _stage(ob, {"Effect": "Scatter", "Amount": 300.0, "Scale": 1.0}, {"Rule": "Every Nth", "N": 2})
    _geo, mesh = _mesh(ob)
    scattered = len(mesh.vertices)
    if scattered <= base_count:
        problems.append(f"effects, scatter: {scattered} vertices, no more than the text's {base_count}")
    _stage(ob, {"Effect": "Scatter", "Amount": 300.0}, {"Rule": "Every Element", "Invert": True})
    _geo, mesh = _mesh(ob)
    if len(mesh.vertices) != base_count:
        problems.append(f"effects, scatter at weight 0: {len(mesh.vertices)} vertices, expected {base_count}")
    _stage(ob, {"Strength": 1.0}, {}, custom=True)
    _geo, mesh = _mesh(ob)
    rises = [(a - b) for a, b in zip(_positions(mesh), base, strict=True)]
    if len(rises) != base_count or max(abs(r.x) + abs(r.y) + abs(r.z - 1.0) for r in rises) > TOL:
        problems.append("effects, custom closure: the text was not lifted by 1.0")
    # Scatter with an Object (order 27 b): a cube far away, small; its faces come in sixes, and its origin lands on
    # the surface (the object's location is not carried along)
    cube_mesh = bpy.data.meshes.new("proto cube")
    c = 1.0
    cube_mesh.from_pydata(
        [(x, y, z) for x in (-c, c) for y in (-c, c) for z in (-c, c)],
        [],
        [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)],
    )
    cube = bpy.data.objects.new("proto cube", cube_mesh)
    bpy.context.scene.collection.objects.link(cube)
    cube.location = (10.0, 0.0, 0.0)
    cube.scale = (0.02, 0.02, 0.02)
    ob = _text_object({"Text": "ll", "Bevel": False, "Depth": 0.2})
    _geo, mesh = _mesh(ob)
    plain_faces = len(mesh.polygons)
    right = max(v.co.x for v in mesh.vertices)
    _stage(ob, {"Effect": "Scatter", "Amount": 50.0, "Scale": 1.0, "Object": cube}, {"Rule": "Every Element"})
    _geo, mesh = _mesh(ob)
    added = len(mesh.polygons) - plain_faces
    far = max(v.co.x for v in mesh.vertices)
    if added <= 0 or added % 6:
        problems.append(f"effects, scatter object: {added} faces added, expected a multiple of six cube faces")
    if far > right + 0.1:
        problems.append(f"effects, scatter object: instances reach x = {far:.2f}, the object's location came along")
    print(
        f"[proto] scatter: {scattered - base_count} vertices added on every 2nd letter, none at weight 0; "
        f"custom lift 1; Object: {added // 6} cubes on the text, origin on the surface"
    )
    return problems


def main() -> int:
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(paths.BLEND_FILE))
    problems = check_select() + check_grid() + check_effects()
    if problems:
        print("[proto] FAILED:\n  " + "\n  ".join(problems))
        return 1
    print(
        "[proto] OK: selection rules, grid fill behind the bevel (with times), deform per letter, displace, scatter "
        "(also with an Object), custom operator"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
