"""Checks of the order 25 prototype: .ET Select, the Grid fill and .ET Effects with the module operators.

Run: python -m easytext_build.proto_check (after build). The text comes from `ET Text Mesh` with Keep Helper
Attributes on, as the stage will see it; a second modifier holds the stage or the selection under test.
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
    rigs.set_modifier_input(mod, "Keep Helper Attributes", True)
    for name, value in settings.items():
        rigs.set_modifier_input(mod, name, value)
    return ob


def _stage(ob, effect: dict, select: dict, *, custom: bool = False, weight_only: bool = False) -> None:
    """The second modifier: .ET Effects with constant inputs, or the weight of .ET Select stored as `w` on faces;
    `custom` wires a closure of the check (lift by Strength × Weight along Z) into the Operator input."""
    g = GroupBuilder(STAGE_TREE, is_modifier=True)
    g.input("Geometry", "geometry")
    g.output("Geometry", "geometry")
    gi = g.inputs("Geometry")
    if weight_only:
        weight = g.group(et_select.NAME, inputs={"Geometry": gi["Geometry"], **select})["Weight"]
        out = g.store(gi["Geometry"], "w", weight, domain="FACE", data_type="FLOAT", name="Store w")[0]
    else:
        inputs = {"Mesh": gi["Geometry"], **effect, **select}
        if custom:
            zone_in, zone_out = g.closure("Lift", et_effects.CONTRACT_IN, et_effects.CONTRACT_OUT)
            rise = g.math("MULTIPLY", zone_in["Strength"], zone_in["Weight"], name="Rise")[0]
            lifted = g.node(
                "GeometryNodeSetPosition",
                "Lift",
                inputs={"Geometry": zone_in["Geometry"], "Offset": g.combine_xyz(0.0, 0.0, rise, name="Up")[0]},
            )[0]
            g.set_input(zone_out, "Geometry", lifted)
            inputs["Operator"] = zone_out["Closure"]
            inputs["Effect"] = "Custom"
        out = g.group(et_effects.NAME, inputs=inputs)["Mesh"]
    g.set_output("Geometry", out)
    tree = g.finish()
    mod = ob.modifiers.get("Stage") or ob.modifiers.new("Stage", "NODES")
    mod.node_group = tree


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


def check_grid() -> list[str]:
    problems: list[str] = []
    counts = {}
    # 48 cells over the line height fit quads into the strokes of the built-in font (a cell needs 2.5 cells of
    # stroke width); the coarser setting only has to give fewer faces
    for cells in (48, 24):
        ob = _text_object({"Text": "Easy", "Fill Mode": "Grid", "Grid Cells": cells, "Bevel": False})
        _geo, mesh = _mesh(ob)
        groups = _values(mesh, "et_face_group")
        front = [poly for poly, group in zip(mesh.polygons, groups, strict=True) if group == et_solid.FACE_FRONT]
        ys = [mesh.vertices[v].co.y for poly in front for v in poly.vertices]
        cell = (max(ys) - min(ys)) / cells
        longest = max((mesh.vertices[a].co - mesh.vertices[b].co).length for poly in front for a, b in poly.edge_keys)
        quads = sum(1 for poly in front if len(poly.vertices) == 4)
        counts[cells] = len(front)
        label = f"grid fill, {cells} cells"
        if longest > 4 * cell:
            problems.append(f"{label}: longest front edge {longest:.4f} is more than 4 cells of {cell:.4f}")
        if cells == 48 and quads < 0.2 * len(front):
            problems.append(f"{label}: only {quads} quads among {len(front)} front faces")
        print(f"[proto] {label}: {len(front)} front faces, {quads} quads, longest edge {longest / cell:.2f} cells")
    if counts[24] >= counts[48]:
        problems.append(f"grid fill: 24 cells give {counts[24]} front faces, 48 cells {counts[48]}; expected fewer")
    return problems


def check_effects() -> list[str]:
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

    def relative(positions):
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
    print(
        f"[proto] scatter: {scattered - base_count} vertices added on every 2nd letter, none at weight 0; custom lift 1"
    )
    return problems


def main() -> int:
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(paths.BLEND_FILE))
    problems = check_select() + check_grid() + check_effects()
    if problems:
        print("[proto] FAILED:\n  " + "\n  ".join(problems))
        return 1
    print("[proto] OK: selection rules, grid fill, deform per letter, displace, scatter, custom operator")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
