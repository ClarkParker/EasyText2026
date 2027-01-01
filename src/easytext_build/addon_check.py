"""Checks of the add-on's operators outside the update path, on the built asset file.

    python -m easytext_build.addon_check        (after build)

Presets: the plate belongs to the Sign preset. On both kinds of text Sign gives the plate (input on, faces
with the plate's material in the evaluated mesh), and Sign followed by any other preset leaves none.

Presets on a text made with an older version (asset files named in `EASYTEXT_OLD_ASSETS`, as for
`update_check`): a preset that uses a menu option the old groups do not have changes nothing and names the
input; after the update every preset applies.
"""

from __future__ import annotations

import importlib
import os
import pathlib
import sys

from . import paths
from .core import SOCKET_MAP_KEY
from .groups import registry
from .update_check import _addon, _norm, _panel_values, _start, _text_object

PLATE_MATERIAL = "ET Plate"  # the material `.ET Plate` uses when none is picked


def _plate(rigs, ob, mod) -> tuple[bool, int]:
    """(the Plate input, the number of faces in the evaluated mesh that carry the plate's material). The et_*
    helper attributes are not on the finished mesh, so the plate is told by its material."""
    import bpy

    picked = rigs.get_modifier_input(mod, "Plate Material")  # empty on a modifier: the group falls back
    name = picked.name if picked is not None else PLATE_MATERIAL
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
    mesh = geometry.mesh
    faces = 0
    if mesh:
        slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == name}
        faces = sum(1 for polygon in mesh.polygons if polygon.material_index in slots)
    return bool(rigs.get_modifier_input(mod, "Plate")), faces


def check_presets(errors: list[str]) -> None:
    import bpy

    _update, rigs, _assets = _addon()
    ops = importlib.import_module("easy_text.ops")
    others = [key for key in ops.PRESETS if key != "SIGN"]
    for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
        where = f"presets, {kind}"
        _start(paths.BLEND_FILE, [group], strip=False)
        ob, mod = _text_object("text", bpy.data.node_groups[group])
        ops.apply_preset(mod, "SIGN")
        on, faces = _plate(rigs, ob, mod)
        if not on or not faces:
            errors.append(f"{where}: Sign gives no plate (input {on}, {faces} plate faces)")
        for key in others:
            ops.apply_preset(mod, "SIGN")
            ops.apply_preset(mod, key)
            on, faces = _plate(rigs, ob, mod)
            if on or faces:
                errors.append(f"{where}: the plate stays after Sign, then {key} (input {on}, {faces} plate faces)")
        print(f"[addon] {where}: Sign gives the plate, checked that {len(others)} other presets remove it")

        grouped = [key for _name, keys in ops.PRESET_GROUPS for key in keys]
        for key in ops.PRESETS:
            if grouped.count(key) != 1:
                errors.append(f"{where}: {key} is in {grouped.count(key)} preset groups")
        for key in grouped:
            if key not in ops.PRESETS:
                errors.append(f"{where}: a preset group names the unknown preset {key}")
        for key in dict(ops.PRESET_GROUPS)["Motion"]:
            if "Center" not in ops.PRESETS[key][2]:
                errors.append(f"{where}: {key} does not set Center and would keep the one of the preset before")
        applied = 0
        for key in ops.PRESETS:
            frame = None
            try:
                unknown = ops.apply_preset(mod, key)
                if unknown:
                    errors.append(f"{where}: {key} was refused ({unknown})")
                    continue
                faces = []
                for frame in (1, 20, 200):
                    bpy.context.scene.frame_set(frame)
                    faces.append(_face_count(ob))
            except Exception as exc:  # name the preset and the frame, then go on with the next one
                at = "applying" if frame is None else f"frame {frame}"
                errors.append(f"{where}: {key}, {at}: {type(exc).__name__}: {exc}")
                continue
            if not any(faces):
                errors.append(f"{where}: {key} has no faces at frames 1, 20 and 200")
                continue
            applied += 1
        bpy.context.scene.frame_set(1)
        print(f"[addon] {where}: {applied} presets applied and evaluated at 3 frames")


def _face_count(ob) -> int:
    """Number of faces of the evaluated mesh."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
    mesh = geometry.mesh
    return len(mesh.polygons) if mesh else 0


def _faces_with(ob, material) -> int:
    """Number of faces of the evaluated mesh that carry `material`."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
    mesh = geometry.mesh
    if not mesh or material is None:
        return 0
    slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == material.name}
    return sum(1 for polygon in mesh.polygons if polygon.material_index in slots)


def _face_colors(ob, material) -> set[tuple]:
    """The distinct et_color values (rounded) of the evaluated faces that carry `material`."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    mesh = geometry.mesh
    if not mesh or "et_color" not in mesh.attributes or mesh.attributes["et_color"].domain != "FACE":
        return set()
    slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == material.name}
    colors = mesh.attributes["et_color"].data
    return {
        tuple(round(c, 3) for c in colors[polygon.index].color)
        for polygon in mesh.polygons
        if polygon.material_index in slots
    }


def check_layers(errors: list[str]) -> None:
    """The layer stack of the sidebar on both kinds of text: add, move, remove, the colour modes and every
    preset (a colour layer paints with ET Tint and stores et_color; a material layer paints with its material)."""
    import bpy

    _addon()
    layers = importlib.import_module("easy_text.layers")

    def painted_by(ob, mod, slot: int) -> int:
        mat = layers.get(mod, slot, "Material")
        if layers.get(mod, slot, "Mode") != "Material":
            mat = bpy.data.materials.get("ET Tint")
        return _faces_with(ob, mat)

    for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
        where = f"layers, {kind}"
        _start(paths.BLEND_FILE, [group], strip=False)
        ob, mod = _text_object("text", bpy.data.node_groups[group])
        slots = layers.add(mod), layers.add(mod)
        below, above = layers.get(mod, 1, "Material"), layers.get(mod, 2, "Material")
        if slots != (1, 2) or layers.count(mod) != 2 or None in (below, above) or below == above:
            errors.append(f"{where}: two added layers give slots {slots}, count {layers.count(mod)}")
            continue
        if _faces_with(ob, below) or not _faces_with(ob, above):
            errors.append(f"{where}: the upper layer does not win ({_faces_with(ob, above)} faces)")
        layers.move(mod, 2, -1)
        if not _faces_with(ob, below) or _faces_with(ob, above):
            errors.append(f"{where}: moved down, the layer still wins ({_faces_with(ob, above)} faces)")
        layers.remove(mod, 2)
        if layers.count(mod) != 1 or layers.get(mod, 1, "Material") != above or not _faces_with(ob, above):
            errors.append(f"{where}: after removing the upper layer {layers.count(mod)} layers are left")
        # colour mode: the layer stays a layer without a material, paints with ET Tint and stores its colour
        tint = bpy.data.materials.get("ET Tint")
        layers.write(mod, 1, {"Mode": "Color", "Material": None, "Color": (0.0, 1.0, 0.0, 1.0)})
        colors = _face_colors(ob, tint) if tint else set()
        if layers.count(mod) != 1 or layers.title(mod, 1) != "Color" or colors != {(0.0, 1.0, 0.0, 1.0)}:
            errors.append(f"{where}: colour layer: {layers.count(mod)} layers, et_color on ET Tint faces {colors}")
        layers.write(mod, 1, {"Mode": "Random Hue", "Seed": 3})
        hues = _face_colors(ob, tint) if tint else set()
        if len(hues) < 4 or not all(max(c[:3]) > 0.99 for c in hues):  # a full-value colour per letter
            errors.append(f"{where}: random hue: {len(hues)} colours {sorted(hues)[:3]}")
        moved = layers.move(mod, 1, 1)  # a colour layer above nothing cannot move; the stack is still one layer
        if moved or layers.count(mod) != 1:
            errors.append(f"{where}: a single colour layer moved ({moved}), count {layers.count(mod)}")
        layers.remove(mod, 1)
        if layers.count(mod) or layers.get(mod, 1, "Mode") != "Material":
            errors.append(f"{where}: after removing the colour layer {layers.count(mod)} layers are left")
        for key, (label, _description, spec) in layers.PRESETS.items():
            made = layers.apply_preset(mod, key)
            painted = sum(painted_by(ob, mod, slot) for slot in range(1, made + 1))
            if layers.count(mod) != len(spec) or not painted:
                errors.append(f"{where}: preset {label}: {layers.count(mod)} layers, {painted} painted faces")
        print(f"[addon] {where}: add, move, remove, the colour modes and {len(layers.PRESETS)} presets")


def _shape(ob) -> tuple[int, tuple, tuple]:
    """(faces, lowest corner, highest corner) of the evaluated mesh."""
    import bpy
    import numpy as np

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
    mesh = geometry.mesh
    if not mesh or not len(mesh.vertices):
        return 0, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    co = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    low, high = co.min(axis=0), co.max(axis=0)
    return len(mesh.polygons), tuple(round(float(v), 4) for v in low), tuple(round(float(v), 4) for v in high)


def _open_edges(ob, material) -> int:
    """Number of edges of the faces with `material` that do not lie between exactly two of those faces."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    mesh = geometry.mesh
    if not mesh or material is None:
        return 0
    slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == material.name}
    uses: dict[tuple, int] = {}
    for polygon in mesh.polygons:
        if polygon.material_index in slots:
            for key in polygon.edge_keys:
                uses[key] = uses.get(key, 0) + 1
    return sum(1 for used in uses.values() if used != 2)


def _level_faces(ob, material) -> tuple[int, int, int]:
    """(faces, faces whose et_face_group is 5, corners with a UV off (0, 0)) of the faces with `material` in the
    evaluated mesh. Keep Helper Attributes has to be on for the face group."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    mesh = geometry.mesh
    if not mesh or material is None:
        return 0, 0, 0
    slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == material.name}
    groups = mesh.attributes.get("et_face_group")
    uv = mesh.uv_layers.get("UVMap")
    faces = grouped = mapped = 0
    for polygon in mesh.polygons:
        if polygon.material_index not in slots:
            continue
        faces += 1
        if groups is not None and groups.data[polygon.index].value == 5:
            grouped += 1
        if uv is not None:
            mapped += sum(1 for corner in polygon.loop_indices if any(abs(c) > 1e-6 for c in uv.data[corner].uv))
    return faces, grouped, mapped


def _z_range(ob, material) -> tuple[float, float]:
    """(lowest, highest) z of the vertices of the faces with `material` in the evaluated mesh."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    mesh = geometry.mesh
    if not mesh or material is None:
        return 0.0, 0.0
    slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == material.name}
    z = [
        mesh.vertices[v].co.z for polygon in mesh.polygons if polygon.material_index in slots for v in polygon.vertices
    ]
    return (min(z), max(z)) if z else (0.0, 0.0)


def _highest_letter(ob) -> int:
    """The highest et_char_index on the evaluated mesh (Keep Helper Attributes has to be on)."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    layer = geometry.mesh.attributes.get("et_char_index") if geometry.mesh else None
    return max((item.value for item in layer.data), default=-1) if layer else -1


def check_levels(errors: list[str]) -> None:
    """The levels of the sidebar on both kinds of text: no probe and no bake without a level; a level is a
    closed body with its own material, as much wider as its offset and behind the text; the bake runs once per
    change and follows a new size; an inset wider than the strokes leaves nothing; round corners, the on/off
    toggle, a second level, a layer that leaves the levels alone, the letter indices, save and reopen, a copy
    of the text, remove, and every preset."""
    import tempfile

    import bpy

    _update, rigs, _assets = _addon()
    levels = importlib.import_module("easy_text.levels")
    layers = importlib.import_module("easy_text.layers")
    if levels.pyclipper is None:
        errors.append("levels: pyclipper is not installed in this Python")
        return

    def bake(ob) -> bool:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
        return levels.refresh(ob, depsgraph)

    def probe(ob) -> bool:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
        return levels.outline(ob, depsgraph) is not None

    for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
        where = f"levels, {kind}"
        _start(paths.BLEND_FILE, [group], strip=False)
        ob, mod = _text_object("text", bpy.data.node_groups[group])
        if not levels.available(mod):
            errors.append(f"{where}: the groups have no level inputs")
            continue
        rigs.set_modifier_input(mod, "Keep Helper Attributes", True)
        plain, letters = _shape(ob), _highest_letter(ob)
        if probe(ob) or bake(ob):
            errors.append(f"{where}: a text without a level has a probe or a bake")
        # one level: a rim behind the text
        slot, baked = levels.add(mod), bake(ob)
        mat = levels.get(mod, 1, "Material")
        faces, low, high = _shape(ob)
        rim, grow = _faces_with(ob, mat), levels.STEP_OFFSET
        wider = (plain[1][0] - low[0], high[0] - plain[2][0])
        if slot != 1 or not baked or not rim or faces != plain[0] + rim or _open_edges(ob, mat):
            errors.append(
                f"{where}: first level: slot {slot}, baked {baked}, {rim} faces, {_open_edges(ob, mat)} open edges"
            )
        if not all(grow - 1e-3 <= w <= levels.MITER_LIMIT * grow + 1e-3 for w in wider):
            errors.append(f"{where}: an offset of {grow} makes the text {wider} wider")
        if abs(low[2] - (plain[1][2] - levels.STEP_DEPTH)) > 1e-3 or abs(high[2] - plain[2][2]) > 1e-3:
            errors.append(f"{where}: the level is not behind the text: z {low[2]} to {high[2]}")
        if _highest_letter(ob) != letters:
            errors.append(f"{where}: a level has letter indices up to {_highest_letter(ob)}, the text up to {letters}")
        if bake(ob):
            errors.append(f"{where}: a second bake without a change")
        # other outlines: the bake follows
        size = rigs.get_modifier_input(mod, "Size")
        rigs.set_modifier_input(mod, "Size", size * 2.0)
        followed, big = bake(ob), _shape(ob)
        if not followed or big[2][0] - big[1][0] < 1.9 * (plain[2][0] - plain[1][0]) or _open_edges(ob, mat):
            errors.append(f"{where}: after doubling the size: baked {followed}, width {big[2][0] - big[1][0]}")
        rigs.set_modifier_input(mod, "Size", size)
        bake(ob)
        # a mesh of the user in the Level Outlines input is never written to: the text gets a helper of its own
        own = rigs.get_modifier_input(mod, levels.SOURCE)
        foreign = bpy.data.objects.new("Foreign", bpy.data.meshes.new("Foreign"))
        foreign.data.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        rigs.set_modifier_input(mod, levels.SOURCE, foreign)
        bake(ob)
        fresh = rigs.get_modifier_input(mod, levels.SOURCE)
        if len(foreign.data.vertices) != 3 or fresh in (foreign, None) or not _faces_with(ob, mat):
            errors.append(
                f"{where}: a foreign mesh as Level Outlines: it has {len(foreign.data.vertices)} of 3 vertices, "
                f"the input holds {getattr(fresh, 'name', None)}, the level has {_faces_with(ob, mat)} faces"
            )
        bpy.data.objects.remove(foreign)
        if own is not None and own != fresh:
            bpy.data.objects.remove(own)
        # a text without letters has no levels either, and gets them back with its letters
        words = {}
        for name in ("Text", "Line 1", "Line 2", "Line 3", "Line 4"):
            try:
                words[name] = rigs.get_modifier_input(mod, name)
            except KeyError:
                continue
            rigs.set_modifier_input(mod, name, "")
        bake(ob)
        bare = _faces_with(ob, mat)
        for name, value in words.items():
            rigs.set_modifier_input(mod, name, value)
        bake(ob)
        if not words or bare or not _faces_with(ob, mat):
            errors.append(f"{where}: without letters the level has {bare} faces, with them {_faces_with(ob, mat)}")
        # an inset wider than any stroke leaves nothing, and nothing fails
        levels.write(mod, 1, {"Offset": -5.0})
        bake(ob)
        if _faces_with(ob, mat) or _shape(ob) != plain:
            errors.append(f"{where}: an inset of 5 leaves {_faces_with(ob, mat)} faces")
        # round corners have more points than sharp ones
        target = levels.helper(ob, mod, create=False)
        levels.write(mod, 1, {"Offset": 0.05, "Round": False})
        bake(ob)
        sharp = len(target.data.vertices)
        levels.write(mod, 1, {"Round": True})
        bake(ob)
        if not sharp or len(target.data.vertices) <= sharp or _open_edges(ob, mat):
            errors.append(f"{where}: round corners: {len(target.data.vertices)} points, sharp {sharp}")
        # off and on again without a bake
        levels.write(mod, 1, {"": False})
        if bake(ob) or _faces_with(ob, mat) or not probe(ob):
            errors.append(f"{where}: a level that is off still has {_faces_with(ob, mat)} faces, or was baked again")
        levels.write(mod, 1, {"": True})
        # a second level with its own material; a layer on every face leaves both alone
        levels.add(mod)
        bake(ob)
        second = levels.get(mod, 2, "Material")
        counts = _faces_with(ob, mat), _faces_with(ob, second)
        if levels.count(mod) != 2 or not all(counts) or second == mat or _open_edges(ob, second):
            errors.append(f"{where}: two levels: count {levels.count(mod)}, faces {counts}")
        layers.add(mod)
        layers.write(mod, 1, {"Front": True, "Back": True, "Side": True, "Bevel": True})
        if (_faces_with(ob, mat), _faces_with(ob, second)) != counts or not _faces_with(
            ob, layers.get(mod, 1, "Material")
        ):
            errors.append(f"{where}: a layer changes the faces of the levels")
        layers.remove(mod, 1)
        # the text's bevel and UVs on a level (order 22): more faces, still closed, face group 5 on all of them,
        # a UV on (nearly) every corner; the level's own depth sets its thickness
        bevel_before = rigs.get_modifier_input(mod, "Bevel")  # on by default on the control panel
        rigs.set_modifier_input(mod, "Bevel", False)
        flat = _level_faces(ob, mat)
        rigs.set_modifier_input(mod, "Bevel", True)
        faces, grouped, mapped = _level_faces(ob, mat)
        if faces <= flat[0] or grouped != faces or mapped < 3 * faces or _open_edges(ob, mat):
            errors.append(
                f"{where}: with the bevel the level has {faces} faces (flat {flat[0]}), {grouped} in group 5, "
                f"{mapped} mapped corners, {_open_edges(ob, mat)} open edges"
            )
        if flat[1] != flat[0] or flat[2] < 3 * flat[0]:
            errors.append(
                f"{where}: without the bevel {flat[1]} of {flat[0]} level faces are in group 5, {flat[2]} mapped"
            )
        thin = _z_range(ob, mat)
        levels.write(mod, 1, {"Depth": levels.get(mod, 1, "Depth") * 3.0})
        thick = _z_range(ob, mat)
        if abs((thick[1] - thick[0]) - 3.0 * (thin[1] - thin[0])) > 1e-3 or abs(thick[0] - thin[0]) > 1e-4:
            errors.append(f"{where}: level 1 three times as deep spans z {thick}, before {thin}")
        levels.write(mod, 1, {"Depth": levels.get(mod, 1, "Depth") / 3.0})
        rigs.set_modifier_input(mod, "Bevel", bevel_before)
        # move: level 2 towards the text swaps the two; back again
        if (
            not levels.move(mod, 2, -1)
            or levels.get(mod, 1, "Material") != second
            or levels.get(mod, 2, "Material") != mat
        ):
            errors.append(f"{where}: moving level 2 towards the text did not swap the levels")
        if levels.move(mod, 1, -1) or not levels.move(mod, 1, 1) or levels.get(mod, 1, "Material") != mat:
            errors.append(f"{where}: moving past the ends or back did not behave")
        bake(ob)
        # the baked outlines are saved with the file
        with tempfile.TemporaryDirectory() as folder:
            path = str(pathlib.Path(folder) / "levels.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False)
            bpy.ops.wm.open_mainfile(filepath=path)
            ob = bpy.data.objects["text"]
            mod = ob.modifiers[0]
            mat, second = levels.get(mod, 1, "Material"), levels.get(mod, 2, "Material")
            if (_faces_with(ob, mat), _faces_with(ob, second)) != counts or bake(ob):
                errors.append(f"{where}: after save and reopen: {_faces_with(ob, mat)} faces, or a new bake")
        # a copy of a modifier text gets outlines of its own
        if group == registry.MAIN:
            twin = ob.copy()
            bpy.context.scene.collection.objects.link(twin)
            bake(twin)
            own = levels.helper(twin, twin.modifiers[0], create=False)
            if own is None or own == levels.helper(ob, mod, create=False) or not _faces_with(twin, mat):
                errors.append(f"{where}: a copy of the text shares the baked outlines")
            bpy.data.objects.remove(twin)
        # remove: the levels after it move up, and without a level the text is what it was
        levels.remove(mod, 1)
        bake(ob)
        if levels.count(mod) != 1 or levels.get(mod, 1, "Material") != second or not _faces_with(ob, second):
            errors.append(f"{where}: after removing level 1 the stack is {levels.count(mod)} levels")
        levels.remove(mod, 1)
        if levels.count(mod) or _shape(ob) != plain or probe(ob):
            errors.append(f"{where}: without levels the text is {_shape(ob)}, before {plain}")
        # a new level is measured in the text's Size, and its colour gets darker slot by slot
        rigs.set_modifier_input(mod, "Size", size * 2.0)
        levels.add(mod)
        wide = levels.get(mod, 1, "Offset")
        levels.remove(mod, 1)
        rigs.set_modifier_input(mod, "Size", size)
        if abs(wide - 2.0 * size * levels.STEP_OFFSET) > 1e-6:
            errors.append(f"{where}: a level of a text twice the size has the offset {wide}")
        light = [0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in map(levels.color, range(1, levels.SLOTS + 1))]
        if any(far >= near for near, far in zip(light, light[1:], strict=False)):
            errors.append(f"{where}: the colours of the levels do not get darker: {light}")
        for key, (label, _description, spec) in levels.PRESETS.items():
            made = levels.apply_preset(mod, key)
            bake(ob)
            solid = [_faces_with(ob, levels.get(mod, slot, "Material")) for slot in range(1, made + 1)]
            gaps = sum(_open_edges(ob, levels.get(mod, slot, "Material")) for slot in range(1, made + 1))
            if levels.count(mod) != len(spec) or not all(solid) or gaps:
                errors.append(f"{where}: preset {label}: {levels.count(mod)} levels, faces {solid}, {gaps} open edges")
        levels.clear(mod)
        if levels.count(mod) or _shape(ob) != plain or probe(ob):
            errors.append(f"{where}: after Remove All Levels the text is {_shape(ob)}, before {plain}")
        print(
            f"[addon] {where}: add, bake, size, foreign mesh, no letters, inset, round, toggle, layer, bevel and "
            f"UV, depth, move, save, copy, remove, clear, {len(levels.PRESETS)} presets"
        )


def check_material_library(errors: list[str]) -> None:
    """The bundled material library on both kinds of text: every material appends once, complete and without a
    library entry, and the menu's operator puts it on a layer and on a base material input."""
    import bpy

    _addon()
    layers = importlib.import_module("easy_text.layers")
    library = importlib.import_module("easy_text.materials")
    library.LIBRARY_FILE = paths.ASSET_DIR / "easytext_materials.blend"
    library.INDEX_FILE = paths.ASSET_DIR / "materials" / "library.json"
    bpy.utils.register_class(library.EASYTEXT_OT_material_library)
    base = "Front Material"

    def has_undefined(tree, seen: set) -> bool:
        for node in tree.nodes:
            if node.bl_idname == "NodeUndefined":
                return True
            group = getattr(node, "node_tree", None)
            if group is not None and group.name not in seen:
                seen.add(group.name)
                if has_undefined(group, seen):
                    return True
        return False

    def pick(ob, target: str, name: str) -> bool:
        bpy.context.view_layer.objects.active = ob
        return bpy.ops.easytext.material_library(target=target, material=name) == {"FINISHED"}

    for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
        where = f"material library, {kind}"
        _start(paths.BLEND_FILE, [group], strip=False)
        ob, mod = _text_object("text", bpy.data.node_groups[group])
        entries = library.index()
        names = [entry["name"] for entry in entries]
        with bpy.data.libraries.load(str(library.LIBRARY_FILE)) as (source, _target):
            stored = list(source.materials)
        for gone in list(bpy.data.libraries):
            bpy.data.libraries.remove(gone)
        if not names or sorted(stored) != sorted(library.PREFIX + name for name in names):
            errors.append(f"{where}: the index names {len(names)} materials, the library file has {len(stored)}")
            continue
        count = len(bpy.data.libraries)
        appended = 0
        for name in names:
            mat = library.ensure(name)
            if mat.get(library.LIBRARY_KEY) != name or mat.use_fake_user or has_undefined(mat.node_tree, set()):
                errors.append(f"{where}: {name}: wrong property, fake user or undefined node")
            elif len(bpy.data.libraries) != count or library.ensure(name) != mat:
                errors.append(f"{where}: {name}: leaves a library entry or appends twice")
            else:
                appended += 1
        picked = [
            next((e["name"] for e in entries if e["category"] == category), None)
            for category in ("Metal", "Glass", "Stylized")
        ]
        layers.add(mod)
        on_layer = 0
        for name in picked:
            target = layers.field(1, "Material")
            if name and pick(ob, target, name) and _faces_with(ob, library.find(name)):
                on_layer += 1
            else:
                errors.append(f"{where}: {name} does not arrive on layer 1")
        layers.remove(mod, 1)
        on_base = 0
        if picked[0] and pick(ob, base, picked[0]) and _faces_with(ob, library.find(picked[0])):
            on_base = 1
        else:
            errors.append(f"{where}: {picked[0]} does not arrive as {base}")
        print(f"[addon] {where}: {appended} materials appended, {on_layer} on a layer, {on_base} as base material")
    bpy.utils.unregister_class(library.EASYTEXT_OT_material_library)


def _values(mod) -> dict:
    """Every value of a text: the inputs of the modifier and the sockets of the group nodes in its tree."""
    found = dict(_panel_values(mod.node_group))
    for name, identifier in dict(mod.node_group.get(SOCKET_MAP_KEY) or {}).items():
        slot = getattr(mod.properties.inputs, identifier, None)
        if slot is not None:
            found[name] = _norm(slot.value)
    return found


def check_old_texts(errors: list[str]) -> None:
    import bpy

    update, _rigs, _assets = _addon()
    ops = importlib.import_module("easy_text.ops")
    layers = importlib.import_module("easy_text.layers")
    for entry in filter(None, os.environ.get("EASYTEXT_OLD_ASSETS", "").split(os.pathsep)):
        old = pathlib.Path(entry)
        for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
            where = f"presets on an old text, {old.parent.name}/{old.name}, {kind}"
            _start(old, [group], strip=False)
            _ob, mod = _text_object("text", bpy.data.node_groups[group])
            try:  # the Layers panel asks this on every redraw; an old text lacks the newer slot fields
                if layers.available(mod):
                    layers.count(mod)
            except Exception as exc:
                errors.append(f"{where}: the layer stack raised {type(exc).__name__}: {exc}")
            refused = []
            for key in ops.PRESETS:
                before = _values(mod)
                try:
                    unknown = ops.apply_preset(mod, key)
                except Exception as exc:  # the operator would end in a Python error
                    errors.append(f"{where}: {key} raised {type(exc).__name__}: {exc}")
                    continue
                if unknown:
                    refused.append(key)
                    changed = [name for name, value in _values(mod).items() if before.get(name) != value]
                    if changed:
                        errors.append(f"{where}: {key} was refused ({unknown}) but changed {changed}")
            for key in ("HEADLINE", "SIGN"):  # they name no option that a later version added
                if key in refused:
                    errors.append(f"{where}: {key} was refused on the old text")
            update.update_file(paths.BLEND_FILE)
            if not layers.available(mod) or layers.count(mod):
                errors.append(f"{where}: after the update the layer stack is missing or not empty")
            still = [key for key in ops.PRESETS if ops.apply_preset(mod, key)]
            if still:
                errors.append(f"{where}: after the update these presets are still refused: {still}")
            print(
                f"[addon] {where}: {len(ops.PRESETS)} presets, refused before the update without a change: "
                f"{', '.join(refused) or 'none'}; after the update all apply"
            )


def main() -> int:
    if not paths.BLEND_FILE.exists():
        print(f"[addon] build the assets first: {paths.BLEND_FILE} is missing")
        return 1
    errors: list[str] = []
    check_presets(errors)
    check_layers(errors)
    check_levels(errors)
    check_material_library(errors)
    check_old_texts(errors)
    if errors:
        print("[addon] FAILED:\n  " + "\n  ".join(errors))
        return 1
    print("[addon] OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
