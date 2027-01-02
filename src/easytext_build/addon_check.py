"""Checks of the add-on's operators outside the update path, on the built asset file.

    python -m easytext_build.addon_check        (after build)

Presets: the plate belongs to the Sign preset. On both kinds of text Sign gives the plate (input on, faces
with the plate's material in the evaluated mesh), and Sign followed by any other preset leaves none.

Presets on a text made with an older version (asset files named in `EASYTEXT_OLD_ASSETS`, as for
`update_check`): a preset that uses a menu option the old groups do not have changes nothing and names the
input; after the update every preset applies.
"""

from __future__ import annotations

import hashlib
import importlib
import os
import pathlib
import re
import sys

from . import paths
from .core import SOCKET_MAP_KEY, group_socket
from .groups import registry
from .update_check import _addon, _norm, _panel_values, _start, _strip_stamps, _text_object

PLATE_MATERIAL = "ET Plate"
_COPY_SUFFIX = re.compile(
    r"\.\d{3}$"
)  # the number Blender adds to a name that is taken  # the material `.ET Plate` uses when none is picked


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


def _face_letters(mesh) -> list[int]:
    """et_char_index per face (Keep Helper Attributes has to be on), whatever domain the attribute is on."""
    layer = mesh.attributes.get("et_char_index")
    if layer is None:
        return [-1] * len(mesh.polygons)
    values = [item.value for item in layer.data]
    if layer.domain == "FACE":
        return values
    if layer.domain == "POINT":
        return [values[polygon.vertices[0]] for polygon in mesh.polygons]
    if layer.domain == "CORNER":
        return [values[polygon.loop_start] for polygon in mesh.polygons]
    return [-1] * len(mesh.polygons)


def _level_letters(ob, material) -> set[int]:
    """The letter indices on the faces with `material`."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    mesh = geometry.mesh
    if not mesh or material is None:
        return set()
    slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == material.name}
    letters = _face_letters(mesh)
    return {letters[polygon.index] for polygon in mesh.polygons if polygon.material_index in slots}


def _islands(ob, material) -> int:
    """Number of connected pieces (faces that share a vertex) among the faces with `material`."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    mesh = geometry.mesh
    if not mesh or material is None:
        return 0
    slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == material.name}
    parent: dict[int, int] = {}

    def root(v: int) -> int:
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    for polygon in mesh.polygons:
        if polygon.material_index in slots:
            first = root(polygon.vertices[0])
            for v in polygon.vertices[1:]:
                parent[root(v)] = first
    return len({root(v) for v in parent})


def _mean_y(ob, material, *, letter: int | None = None, level: bool = True) -> float:
    """Mean y of the vertices of the faces with `material` (level=True) or of the text's own faces (level=False),
    those of `letter` alone when given."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    mesh = geometry.mesh
    if not mesh or material is None:
        return 0.0
    slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == material.name}
    letters = _face_letters(mesh)
    ys = [
        mesh.vertices[v].co.y
        for polygon in mesh.polygons
        if (polygon.material_index in slots) == level and (letter is None or letters[polygon.index] == letter)
        for v in polygon.vertices
    ]
    return sum(ys) / len(ys) if ys else 0.0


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
        # join letters (order 24): one body per word that carries the first letter's index and moves as that
        # letter. The text is one word of four letters and the offset wide enough for the letters to touch.
        # Joined: one island, closed, fewer faces than apart, every level face on letter 0; apart: four islands
        # with the four letters. With a staggered entrance (Linear, Duration 20, Stagger 10, Offset -0.6 in y)
        # at frame 11 the first letter is half way and the others at their start: the joined body moves with
        # the first letter; apart, the body of the last letter moves with the last letter.
        first_line = next(name for name in ("Text", "Line 1") if name in words)
        for name in words:
            rigs.set_modifier_input(mod, name, "Easy" if name == first_line else "")
        levels.write(mod, 1, {"Offset": 0.12, "Round": False, "Join Letters": True})
        bake(ob)
        joined = (_faces_with(ob, mat), _islands(ob, mat), _open_edges(ob, mat), _level_letters(ob, mat))
        motion = {
            "Animate": False,
            "Direction": "In",
            "Order": "Left to Right",
            "Basis": "Letters",
            "Easing": "Linear",
            "Ease Direction": "Out",
            "Loop": "Once",
            "Start": 1,
            "Duration": 20,
            "Stagger": 10.0,
            "Stagger Mode": "Frames per Element",
            "Offset": (0.0, -0.6, 0.0),
            "Rotation": (0.0, 0.0, 0.0),
            "Scale": (1.0, 1.0, 1.0),
            "Center": "Letter",
            "Selector": False,
            "Hide Before Start": False,
        }

        def own(value):
            return value if isinstance(value, str | bool | int | float) or value is None else tuple(value)

        before = {name: own(rigs.get_modifier_input(mod, name)) for name in motion}
        for name, value in motion.items():
            rigs.set_modifier_input(mod, name, value)
        bpy.context.scene.frame_set(11)
        rest = (_mean_y(ob, mat), _mean_y(ob, mat, letter=0, level=False), _mean_y(ob, mat, letter=3, level=False))
        rigs.set_modifier_input(mod, "Animate", True)
        moved = (_mean_y(ob, mat), _mean_y(ob, mat, letter=0, level=False), _mean_y(ob, mat, letter=3, level=False))
        body, first, last = (m - r for m, r in zip(moved, rest, strict=True))
        if abs(body - first) > 1e-3 or abs(first - last) < 0.1:
            errors.append(f"{where}: the joined level moves {body:.3f}, letter 0 {first:.3f}, letter 3 {last:.3f}")
        rigs.set_modifier_input(mod, "Animate", False)
        levels.write(mod, 1, {"Join Letters": False})
        bake(ob)
        apart = (_faces_with(ob, mat), _islands(ob, mat), _open_edges(ob, mat), _level_letters(ob, mat))
        rest_last = _mean_y(ob, mat, letter=3)
        rigs.set_modifier_input(mod, "Animate", True)
        last_body = _mean_y(ob, mat, letter=3) - rest_last
        if abs(last_body - last) > 1e-3:
            errors.append(f"{where}: apart, the level of letter 3 moves {last_body:.3f}, letter 3 {last:.3f}")
        if joined[1:] != (1, 0, {0}) or apart[1:] != (4, 0, {0, 1, 2, 3}) or not joined[0] < apart[0]:
            errors.append(f"{where}: Join Letters gives (faces, islands, open edges, letters) {joined}, apart {apart}")
        for name, value in before.items():
            rigs.set_modifier_input(mod, name, value)
        bpy.context.scene.frame_set(1)
        for name, value in words.items():
            rigs.set_modifier_input(mod, name, value)
        levels.write(mod, 1, {"Offset": 0.05, "Round": True})
        bake(ob)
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
        # through the operators, as a click does: each bakes at once, must not raise and leaves no failed bake
        steps = len(levels.PRESETS["STEPS"][2])
        clicks = (
            ("level_add", {}, 1),
            ("level_add", {}, 2),
            ("level_move", {"slot": 2, "step": -1}, 2),
            ("level_remove", {"slot": 1}, 1),
            ("level_preset", {"preset": "STEPS"}, steps),
            ("level_refresh", {}, steps),
            ("level_clear", {}, 0),
        )
        bpy.context.view_layer.objects.active = ob
        fresh = [cls for cls in levels.CLASSES if not cls.is_registered]
        for cls in fresh:
            bpy.utils.register_class(cls)
        try:
            for name, arguments, expected in clicks:
                try:
                    result = getattr(bpy.ops.easytext, name)(**arguments)
                except RuntimeError as exc:
                    errors.append(f"{where}: the operator {name} raised: {str(exc).strip().splitlines()[-2][:160]}")
                    break
                if result != {"FINISHED"} or levels.count(mod) != expected or ob.name in levels._failed:
                    errors.append(
                        f"{where}: the operator {name} gave {sorted(result)}, {levels.count(mod)} levels instead "
                        f"of {expected}, failed bakes {sorted(levels._failed)}"
                    )
        finally:
            for cls in reversed(fresh):
                bpy.utils.unregister_class(cls)
        if _shape(ob) != plain:
            errors.append(f"{where}: after the operators the text is {_shape(ob)}, before {plain}")
        print(
            f"[addon] {where}: add, bake, size, foreign mesh, no letters, inset, round, join letters (islands and "
            f"the first letter's motion), toggle, layer, bevel and UV, depth, move, save, copy, remove, clear, "
            f"{len(levels.PRESETS)} presets, {len(clicks)} clicks"
        )


def _level_points(ob, material) -> tuple[tuple, dict]:
    """(vertices, edges, faces) of the evaluated mesh, and per letter the vertices of its level faces, measured
    from the letter's pivot, with the pivot."""
    import bpy
    import numpy as np

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
    mesh = geometry.mesh
    slots = {index for index, slot in enumerate(mesh.materials) if slot is not None and slot.name == material.name}
    used = sorted({v for polygon in mesh.polygons if polygon.material_index in slots for v in polygon.vertices})
    place = np.array([mesh.vertices[v].co for v in used], dtype=np.float64).reshape(-1, 3)
    letter = np.array([mesh.attributes["et_char_index"].data[v].value for v in used], dtype=np.int64)
    pivot = np.array([mesh.attributes["et_pivot"].data[v].vector for v in used], dtype=np.float64).reshape(-1, 3)
    points = {int(i): (place[letter == i] - pivot[letter == i], pivot[letter == i][0]) for i in np.unique(letter)}
    return (len(mesh.vertices), len(mesh.edges), len(mesh.polygons)), points


def check_level_glyphs(errors: list[str]) -> None:
    """A level builds every different glyph once (order 29). Every copy of a letter is the first one, moved; an
    older bake, which wrote no et_glyph, gives the same mesh without a new bake, is baked again by the next
    refresh, and gives the same mesh then; two joined words that start with the same letter keep their own
    bodies. The letters stand apart: where they overlap, a letter is built without its neighbour on purpose."""
    import bpy

    from .shape_check import VERTEX_TOL, _nearest

    _update, rigs, _assets = _addon()
    levels = importlib.import_module("easy_text.levels")
    if levels.pyclipper is None:
        errors.append("level glyphs: pyclipper is not installed in this Python")
        return
    copy_tol = 5e-6  # one built glyph moved about: rounding only. Letters built one by one differ by up to 8e-5
    # text, Join Letters, the bodies of the level, the different ones among them
    for words, joined, bodies, different in (("Hello Bello", False, 10, 5), ("To Ti", True, 2, 2)):
        where = f"level glyphs, {words}"
        _start(paths.BLEND_FILE, [registry.MAIN], strip=False)
        ob, mod = _text_object("text", bpy.data.node_groups[registry.MAIN])
        for name, value in (("Text", words), ("Bevel", True), ("Character Spacing", 1.6)):
            rigs.set_modifier_input(mod, name, value)
        levels.add(mod)
        levels.write(mod, 1, {"Offset": 0.05, "Round": True, "Join Letters": joined})
        material = levels.get(mod, 1, "Material")

        def refresh(ob=ob) -> bool:
            depsgraph = bpy.context.evaluated_depsgraph_get()
            depsgraph.update()
            return levels.refresh(ob, depsgraph)

        def glyphs(mod=mod) -> dict[int, int]:
            """letter -> et_glyph on the baked outlines"""
            mesh = rigs.get_modifier_input(mod, levels.SOURCE).data
            layer, index = mesh.attributes.get("et_glyph"), mesh.attributes["et_char_index"]
            if layer is None:
                return {}
            return {i.value // levels.LEVEL_BASE: g.value for i, g in zip(index.data, layer.data, strict=True)}

        def compare(what: str, one: tuple, other: tuple, where=where) -> None:
            (counts_a, a), (counts_b, b) = one, other
            wrong = [f"(vertices, edges, faces) {counts_a} -> {counts_b}"] if counts_a != counts_b else []
            if a.keys() != b.keys():
                wrong.append(f"letters {sorted(a)} -> {sorted(b)}")
            for i in sorted(a.keys() & b.keys()):
                wrong += _nearest(f"letter {i}", a[i][0] + a[i][1], b[i][0] + b[i][1], VERTEX_TOL)
            if wrong:
                errors.append(f"{where}: {what}: {'; '.join(wrong[:4])}")

        refresh()
        of_letter, built = glyphs(), _level_points(ob, material)
        first = {}
        for letter in sorted(of_letter):
            first.setdefault(of_letter[letter], letter)
        if len(of_letter) != bodies or len(first) != different or sorted(built[1]) != sorted(of_letter):
            errors.append(f"{where}: et_glyph per letter {of_letter}, the level has the letters {sorted(built[1])}")
            continue
        for letter, glyph in of_letter.items():
            own, model = built[1][letter][0], built[1][first[glyph]][0]
            wrong = _nearest("vertices", model, own, copy_tol)
            if len(own) != len(model) or wrong:
                errors.append(
                    f"{where}: letter {letter} is not letter {first[glyph]} moved: {len(model)} -> {len(own)} {wrong}"
                )

        # the bake of version 2, as the add-on up to 3.0.29 wrote it
        target = rigs.get_modifier_input(mod, levels.SOURCE)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
        before = {**levels.outline(ob, depsgraph), "glyph": None}
        version, levels.BAKE_VERSION = levels.BAKE_VERSION, 2
        try:
            levels.bake(target.data, before, levels.settings(mod), levels.fill_rule(mod))
            target.data[levels.SIGNATURE_KEY] = levels.signature(before, levels.settings(mod), levels.fill_rule(mod))
        finally:
            levels.BAKE_VERSION = version
        target.update_tag()
        if glyphs():
            errors.append(f"{where}: a bake without glyph numbers wrote et_glyph")
        old = _level_points(ob, material)
        compare("an older bake against a new one", built, old)
        if not refresh() or glyphs() != of_letter or refresh():
            errors.append(f"{where}: the older bake was not baked again once; et_glyph per letter {glyphs()}")
        compare("the older bake after the refresh", old, _level_points(ob, material))
        print(
            f"[addon] {where}: {bodies} bodies, {different} built, {built[0][0]} vertices; every copy is the first "
            "one moved; an older bake gives the same mesh before and after its refresh"
        )


def _faces_at(ob, frame: int) -> int:
    import bpy

    bpy.context.scene.frame_set(frame)
    return _face_count(ob)


def check_number_text(errors: list[str]) -> None:
    """Order 23: Count Up and Countdown make the text a number that changes with the frame, on both kinds of
    text (one digit at the start of Count Up, three at its end; Countdown the other way round); Source back to
    Text gives the typed text again, which does not change with the frame."""
    import bpy

    _update, rigs, _assets = _addon()
    ops = importlib.import_module("easy_text.ops")
    for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
        where = f"number text, {kind}"
        _start(paths.BLEND_FILE, [group], strip=False)
        ob, mod = _text_object("text", bpy.data.node_groups[group])
        still = [_faces_at(ob, frame) for frame in (1, 101)]
        if len(set(still)) != 1 or not still[0]:
            errors.append(f"{where}: the typed text changes with the frame or is empty ({still})")
        for key, frames, grows in (("COUNT_UP", (1, 101), True), ("COUNTDOWN", (1, 241), False)):
            unknown = ops.apply_preset(mod, key)
            if unknown or rigs.get_modifier_input(mod, "Source") != "Number":
                errors.append(f"{where}: {key} does not switch Source to Number (refused {unknown})")
                continue
            faces = [_faces_at(ob, frame) for frame in frames]
            if not all(faces) or (faces[1] > faces[0]) != grows:
                errors.append(f"{where}: {key} at frames {frames} gives {faces} faces")
        rigs.set_modifier_input(mod, "Source", "Text")
        back = [_faces_at(ob, frame) for frame in (1, 101)]
        if back != still:
            errors.append(f"{where}: Source Text does not give the typed text back ({back}, was {still})")
        bpy.context.scene.frame_set(1)
        print(f"[addon] {where}: Count Up grows, Countdown shrinks, Source Text gives the typed text back")


def _durations(mod) -> tuple[int, int]:
    """(Duration of the animation, Number Duration), each from its own socket and not by way of `rigs`."""
    if mod.node_group.name == registry.PANEL:
        nodes = mod.node_group.nodes
        animation = group_socket(nodes["Animation"], "Duration")
        return animation.default_value, group_socket(nodes["Text Settings"], "Number Duration").default_value
    names = dict(mod.node_group[SOCKET_MAP_KEY])
    return tuple(getattr(mod.properties.inputs, names[name]).value for name in ("Duration", "Number Duration"))


def check_durations(errors: list[str]) -> None:
    """Duration is the animation's and Number Duration the number's, on both kinds of text: every built-in preset
    sets the one it names and leaves the other alone. A user preset of an older version has one Duration: it goes to
    the animation, and to the number as well when the preset makes the text a number, which ran on it."""
    import json
    import tempfile

    import bpy

    _update, rigs, _assets = _addon()
    ops = importlib.import_module("easy_text.ops")
    presets = importlib.import_module("easy_text.user_presets")
    before = os.environ.get(presets.FOLDER_VARIABLE)
    for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
        where = f"durations, {kind}"
        _start(paths.BLEND_FILE, [group], strip=False)
        _ob, mod = _text_object("text", bpy.data.node_groups[group])

        def reset(mod=mod) -> None:
            for name, value in (("Source", "Text"), ("Duration", 777), ("Number Duration", 888)):
                rigs.set_modifier_input(mod, name, value)

        motion = number = 0
        for key, (_label, _description, values) in ops.PRESETS.items():
            reset()
            want = (values.get("Duration", 777), values.get("Number Duration", 888))
            ops.apply_preset(mod, key)
            if _durations(mod) != want:
                errors.append(f"{where}: {key} gives Duration, Number Duration {_durations(mod)}, expected {want}")
            motion += want[0] != 777
            number += want[1] != 888
        if not motion or number != len(ops.NUMBER_PRESETS):
            errors.append(f"{where}: {motion} presets set Duration, {number} Number Duration")
        with tempfile.TemporaryDirectory() as folder:
            os.environ[presets.FOLDER_VARIABLE] = folder
            try:
                for name, values, want in (
                    ("Old Motion", {"Duration": 33}, (33, 888)),
                    ("Old Number", {"Source": "Number", "Duration": 33}, (33, 33)),
                    ("New Number", {"Source": "Number", "Duration": 33, "Number Duration": 44}, (33, 44)),
                ):
                    content = json.dumps({"name": name, "values": values})
                    (pathlib.Path(folder) / f"{name}.json").write_text(content, encoding="utf-8")
                    reset()
                    _done, skipped = presets.apply(mod, name)
                    if _durations(mod) != want or skipped:
                        errors.append(f"{where}: {name} gives {_durations(mod)}, expected {want}, {skipped} skipped")
            finally:
                os.environ.pop(presets.FOLDER_VARIABLE, None)
                if before is not None:
                    os.environ[presets.FOLDER_VARIABLE] = before
        print(
            f"[addon] {where}: {motion} presets set the animation's Duration and leave Number Duration, {number} the "
            "other way round; user presets with one Duration and with both"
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


# What a Motion preset of the user stores, written out: the add-on derives it from the node group .ET Animation.
MOTION_INPUTS = {
    *("Animate", "Start", "Duration", "Stagger", "Stagger Mode", "Order", "Basis", "Seed", "Easing", "Ease Direction"),
    *("Spring Bounce", "Steps", "Direction", "Loop", "Out Start", "Out Length", "Offset", "Rotation", "Center"),
    *("Scale", "Selector", "Range Start", "Range End", "Range Offset", "Shape", "Amount", "Falloff", "Radius"),
    *("Feather", "Combine", "Hide Before Start", "Bounce", "Bounce Strength", "Bounce Speed", "Bounce Phase"),
}


def check_user_presets(errors: list[str]) -> None:
    """The user's presets on both kinds of text, in a folder of their own: a preset of everything brings every
    stored value and the mesh back, a level included; the words, the font and an object input stay; Look and
    Motion leave each other alone; a library material the file lacks is fetched; what does not fit is skipped and
    counted; replace, two names with one file
    name, a broken file, remove. The add-on is registered and every operator runs once."""
    import json
    import tempfile

    import bpy

    _update, rigs, _assets = _addon()
    addon = sys.modules["easy_text"]
    levels = importlib.import_module("easy_text.levels")
    presets = importlib.import_module("easy_text.user_presets")
    library = importlib.import_module("easy_text.materials")
    library.LIBRARY_FILE = paths.ASSET_DIR / "easytext_materials.blend"
    library.INDEX_FILE = paths.ASSET_DIR / "materials" / "library.json"
    run = bpy.ops.easytext
    before, opener, opened = os.environ.get(presets.FOLDER_VARIABLE), presets.open_folder, []
    presets.open_folder = opened.append  # no file browser on the computer that runs the check
    addon.register()
    try:
        for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
            where = f"user presets, {kind}"
            with tempfile.TemporaryDirectory() as folder:
                os.environ[presets.FOLDER_VARIABLE] = folder
                _start(paths.BLEND_FILE, [group], strip=False)
                ob, mod = _text_object("text", bpy.data.node_groups[group])
                bpy.context.view_layer.objects.active = ob
                line = "Text" if group == registry.MAIN else "Line 1"

                def put(values: dict, mod=mod) -> None:
                    for name, value in values.items():
                        rigs.set_modifier_input(mod, name, value)

                def get(name: str, mod=mod):
                    return _norm(rigs.get_modifier_input(mod, name))

                def write(name: str, content: str, folder=folder) -> None:
                    (pathlib.Path(folder) / f"{name}.json").write_text(content, encoding="utf-8")

                mine, other = bpy.data.materials.new("Mine"), bpy.data.materials.new("Other")
                state = {"Size": 1.3, "Bevel": True, "Profile Type": "Chamfer", "Front Material": mine, "Layer 1": True}
                state |= {"Layer 1 Mode": "Color", "Layer 1 Color": (0.8, 0.1, 0.3, 1.0), "Animate": True}
                state |= {"Easing": "Back", "Duration": 30, "Offset": (0.1, -0.7, 0.3), "Rotation": (0.4, 0.0, 0.2)}
                put(state)
                levels.add(mod)
                levels.refresh(ob, bpy.context.evaluated_depsgraph_get())
                bpy.context.scene.frame_set(12)
                saved, shape = _values(mod), _shape(ob)

                # everything: change every stored value, apply, compare
                if run.user_preset_save("EXEC_DEFAULT", name="Neon Rim", scope="ALL") != {"FINISHED"}:
                    errors.append(f"{where}: Save Preset did not finish")
                stored = presets.read_values(mod, "ALL")
                menus = {"Profile Type": "Round", "Easing": "Linear", "Layer 1 Mode": "Material"}
                for name, value in stored.items():
                    if isinstance(value, bool):
                        put({name: not value})
                    elif isinstance(value, int | float):
                        put({name: value + 1})
                    elif isinstance(value, list):
                        put({name: [part + 0.25 for part in value]})
                    elif isinstance(value, dict):
                        put({name: other})
                    elif name in menus:
                        put({name: menus[name]})
                levels.refresh(ob, bpy.context.evaluated_depsgraph_get())  # the operator has to bake them back
                now = presets.read_values(mod, "ALL")
                same = [n for n, v in stored.items() if now[n] == v and (n in menus or not isinstance(v, str))]
                if same or _shape(ob) == shape:
                    errors.append(f"{where}: the check could not change {same or 'the mesh'}")
                if run.user_preset_apply("EXEC_DEFAULT", name="Neon Rim") != {"FINISHED"}:
                    errors.append(f"{where}: Apply Preset did not finish")
                after = _values(mod)
                wrong = [name for name, value in saved.items() if after.get(name) != value]
                if wrong:
                    errors.append(f"{where}: not as saved after applying: {wrong}")
                if _shape(ob) != shape:
                    errors.append(f"{where}: the mesh is {_shape(ob)} after applying, {shape} when saved")

                # the words, the font and an object stay
                keep = {line: "Words", "Line 2": "stay", "Font": rigs.get_modifier_input(mod, "Font").copy()}
                keep |= {"Origin": bpy.data.objects.new("Origin", None)}
                put(keep)
                done, skipped = presets.apply(mod, "Neon Rim")
                if (done, skipped) != (len(stored), 0):
                    errors.append(f"{where}: {done} set and {skipped} skipped of {len(stored)} stored values")
                for name, value in keep.items():
                    if name in stored or get(name) != _norm(value):
                        errors.append(f"{where}: {name} is stored ({name in stored}) or changed to {get(name)}")

                # Look and Motion leave each other alone
                motion = set(presets.read_values(mod, "MOTION"))
                if motion != MOTION_INPUTS or presets.motion_names() != MOTION_INPUTS:
                    errors.append(f"{where}: Motion stores other inputs: {sorted(motion ^ MOTION_INPUTS)}")
                if set(presets.read_values(mod, "LOOK")) != set(stored) - MOTION_INPUTS:
                    errors.append(f"{where}: Look does not store everything that is not motion")
                look, moves = ("Size", "Plate"), ("Duration", "Out Start", "Bounce Strength")
                for scope, own, foreign in (("LOOK", look, moves), ("MOTION", moves, look)):
                    presets.save(mod, scope.title(), scope)
                    start = {name: get(name) for name in (*own, *foreign)}
                    for name, value in start.items():
                        if isinstance(value, list):
                            put({name: [part + 0.25 for part in value]})
                        else:
                            put({name: not value if isinstance(value, bool) else value + 3})
                    want = {name: start[name] if name in own else get(name) for name in start}
                    _done, skipped = presets.apply(mod, scope.title())
                    result = {name: get(name) for name in start}
                    if result != want or skipped:
                        errors.append(f"{where}: {scope} gives {result}, expected {want}, {skipped} skipped")
                    put({name: start[name] for name in foreign})

                # a library material comes back in a file that does not have it
                entry = library.index()[0]["name"]
                fetched = library.ensure(entry)
                put({"Front Material": fetched})
                presets.save(mod, "Library", "LOOK")
                bpy.data.materials.remove(fetched)
                put({"Front Material": mine})
                _done, skipped = presets.apply(mod, "Library")
                fetched = rigs.get_modifier_input(mod, "Front Material")
                if skipped or fetched is None or fetched.get(library.LIBRARY_KEY) != entry or bpy.data.libraries:
                    errors.append(f"{where}: {entry} from the library: {fetched} in the input, {skipped} skipped")
                presets.remove("Library")
                put({"Front Material": mine})

                # what does not fit is skipped and counted
                foreign = {"Size": 0.7, "No Such Input": 1, "Front Material": {"material": "Gone"}}
                write("Foreign", json.dumps({"name": "Foreign", "values": foreign}))
                wrong = {"Depth": "deep", "Bevel": 1, "Segments": 2.5, "Offset": [1, 2], "Easing": "Nope"}
                wrong |= {"Duration": 10**12, line: "no", "Font": {"material": "Mine"}, "Origin": None}
                write("Wrong", json.dumps({"name": "Wrong", "values": wrong}))
                counts = presets.apply(mod, "Foreign")
                if counts != (1, 2) or get("Size") != 0.7 or get("Front Material") != _norm(mine):
                    errors.append(f"{where}: an unknown input and a missing material: set and skipped {counts}")
                earlier, counts = _values(mod), presets.apply(mod, "Wrong")
                if counts != (0, len(wrong)) or _values(mod) != earlier:
                    errors.append(f"{where}: values of the wrong type: set and skipped {counts} of {len(wrong)}")

                # the list: replace, two names with one file name, broken files, remove, the folder
                names = [preset.name for preset in presets.listing()]
                if names != ["Foreign", "Look", "Motion", "Neon Rim", "Wrong"]:
                    errors.append(f"{where}: the list is {names}")
                run.user_preset_save("EXEC_DEFAULT", name="Neon Rim", scope="LOOK")
                replaced = presets.find("Neon Rim")
                put({"Size": 2.0})
                presets.apply(mod, "Neon Rim")
                if len(presets.listing()) != len(names) or replaced.scope != "LOOK" or get("Size") != 0.7:
                    errors.append(f"{where}: saving under a known name does not replace: {presets.listing()}")
                if presets.save(mod, "A/B", "ALL") == presets.save(mod, "A:B", "ALL"):
                    errors.append(f"{where}: A/B and A:B share a file")
                write("Broken", "{")
                write("No Values", json.dumps({"name": "No Values"}))
                listed = {preset.name for preset in presets.listing()}
                if listed != {*names, "A/B", "A:B"}:
                    errors.append(f"{where}: with two broken files the list is {sorted(listed)}")
                result = run.user_preset_remove("EXEC_DEFAULT", name="Neon Rim")
                if result != {"FINISHED"} or replaced.path.exists() or presets.find("Neon Rim"):
                    errors.append(f"{where}: Remove Preset leaves the preset ({result})")
                run.user_preset_folder("EXEC_DEFAULT")
                if opened[-1:] != [pathlib.Path(folder)]:
                    errors.append(f"{where}: Open Presets Folder opens {opened[-1:]}")
                print(
                    f"[addon] {where}: {len(stored)} values saved, changed and applied, the mesh as saved, text and "
                    f"font kept, look and motion ({len(motion)} inputs) apart, {entry} from the library, skip, "
                    "replace, broken file, remove, 4 operators"
                )
    finally:
        addon.unregister()
        presets.open_folder = opener
        os.environ.pop(presets.FOLDER_VARIABLE, None)
        if before is not None:
            os.environ[presets.FOLDER_VARIABLE] = before


def _mesh_print(ob) -> tuple[int, str]:
    """(vertex count, hash of the positions) of the evaluated mesh."""
    import bpy
    import numpy as np

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
    mesh = geometry.mesh
    co = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", co)
    return len(mesh.vertices), hashlib.sha256(co.round(4).tobytes()).hexdigest()


def _check_remove_variants(errors: list[str], kind: str, group: str, *, leveled: bool) -> None:
    """Remove Variants takes the variants of one text with all that was theirs only, and nothing else."""
    import bpy

    _update, rigs, _assets = _addon()
    levels = importlib.import_module("easy_text.levels")
    variants = importlib.import_module("easy_text.variants")
    where = f"remove variants, {kind}, {'with' if leveled else 'without'} levels"
    _start(paths.BLEND_FILE, [group], strip=False)
    view = bpy.context.view_layer
    texts = []
    for name in ("text", "second"):
        tree = bpy.data.node_groups[group]
        if group == registry.PANEL and texts:
            tree = tree.copy()  # a panel of its own for the second text
        ob, mod = _text_object(name, tree)
        if leveled:
            levels.add(mod)
            levels.refresh(ob, bpy.context.evaluated_depsgraph_get())
        texts.append(ob)
    ob, second = texts
    holder, attribute = rigs.value_holder(_assets.text_modifier(ob), "Depth")
    holder.keyframe_insert(attribute, frame=1)  # the variants get actions of their own

    def names() -> dict[str, set[str]]:
        kinds = ("objects", "meshes", "node_groups", "actions", "materials", "fonts", "collections")
        return {kind: {item.name for item in getattr(bpy.data, kind)} for kind in kinds}

    view.objects.active = second
    bpy.ops.easytext.make_variant()
    other = view.objects.active.name
    view.objects.active = ob
    if bpy.ops.easytext.remove_variants.poll():
        errors.append(f"{where}: offered for a text without variants")
    mesh = _mesh_print(ob)
    before = names()

    bpy.ops.easytext.variations(count=4, columns=2, seed=1)
    bpy.ops.easytext.make_variant()
    twin = view.objects.active
    made = names()
    helpers = {name for name in made["objects"] - before["objects"] if name.endswith("Levels")}
    copies = made["node_groups"] - before["node_groups"]
    if (
        len(made["objects"] - before["objects"]) != 5 + len(helpers)
        or len(helpers) != (5 if leveled else 0)
        or len(copies) != (5 if group == registry.PANEL else 0)
        or len(made["actions"] - before["actions"]) < 5
    ):
        errors.append(f"{where}: before the removal: {len(helpers)} helpers, copies {copies}")
    twin.name = "renamed"  # its helper keeps the old owner name on the control panel
    done = bpy.ops.easytext.remove_variants("EXEC_DEFAULT")
    after = names()
    left = [item.name for item in bpy.data.objects if item.get(variants.ORIGINAL_KEY) == ob.name]
    if done != {"FINISHED"} or left:
        errors.append(f"{where}: {done}, variants left: {left}")
    for found, names_before in before.items():
        if after[found] != names_before:
            errors.append(
                f"{where}: {found}: left over {sorted(after[found] - names_before)}, "
                f"missing {sorted(names_before - after[found])}"
            )
    if _mesh_print(ob) != mesh or not mesh[0]:
        errors.append(f"{where}: the original's mesh changed: {mesh} -> {_mesh_print(ob)}")
    if other not in bpy.data.objects or variants.COLLECTION not in bpy.data.collections:
        errors.append(f"{where}: the second text's variant or the collection is gone")
    if view.objects.active != ob or list(bpy.context.selected_objects) != [ob]:
        errors.append(f"{where}: the original is not the active and only selected object")
    view.objects.active = bpy.data.objects.get(other)
    bpy.ops.easytext.remove_variants("EXEC_DEFAULT")
    if variants.COLLECTION in bpy.data.collections or other in bpy.data.objects:
        errors.append(f"{where}: after the last variant the collection or the variant is still there")
    print(f"[addon] {where}: {len(helpers)} helpers, {len(copies)} panel copies, all removed with the variants")


def check_builtin_font(errors: list[str]) -> None:
    """Appending and updating the node groups leaves one built-in font in the file, not a second one."""
    import bpy

    _addon()
    addon = sys.modules["easy_text"]
    assets = importlib.import_module("easy_text.assets")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon.register()
    try:

        def builtin() -> list[str]:
            return [font.name for font in bpy.data.fonts if font.filepath == "<builtin>"]

        bpy.ops.easytext.create_text()
        first = builtin()
        for tree in bpy.data.node_groups:  # unstamped groups are old ones: the update appends the bundled ones
            if assets.VERSION_KEY in tree:
                del tree[assets.VERSION_KEY]
        done = bpy.ops.easytext.update_groups()
        bpy.ops.easytext.create_text()
        found = builtin()
        if done != {"FINISHED"} or len(first) != 1 or len(found) != 1:
            errors.append(f"built-in font: update {done}; after the first text {first}, at the end {found}")
        print(f"[addon] built-in font: text, update, text: {found}")
    finally:
        addon.unregister()


def check_variants(errors: list[str]) -> None:
    """Variants on both kinds of text, through the registered operators: a variant has the original's values and
    mesh, lives in its own collection, stands beside the original, and nothing done to one reaches the other
    (values, keys, baked levels); the generator makes a grid that its seed repeats, without an overlap, and it
    leaves the motion and every keyed input alone."""
    import math

    import bpy

    _update, rigs, assets = _addon()
    layers = importlib.import_module("easy_text.layers")
    levels = importlib.import_module("easy_text.levels")
    variants = importlib.import_module("easy_text.variants")
    for cls in variants.CLASSES:
        bpy.utils.register_class(cls)

    def values(mod) -> dict:
        """The values without the helper object, which is another one on every text."""
        return {name: value for name, value in _values(mod).items() if not name.endswith(levels.SOURCE)}

    def spot(ob) -> tuple:
        bpy.context.view_layer.update()
        return tuple(round(v, 4) for v in ob.matrix_world.translation)

    def overlaps(items) -> list[tuple[str, str]]:
        """The pairs of objects whose bounds in the world overlap."""
        boxes = []
        for item in items:
            centre, size = rigs.world_bounds(item)
            boxes.append((item.name, centre - size / 2, centre + size / 2))
        return [
            (name, other)
            for at, (name, low, high) in enumerate(boxes)
            for other, low2, high2 in boxes[at + 1 :]
            if all(low[i] < high2[i] - 1e-4 and low2[i] < high[i] - 1e-4 for i in range(3))
        ]

    def grid_of(ob, **settings) -> list:
        """The variants of a new grid, in their order."""
        bpy.context.view_layer.objects.active = ob
        before = set(bpy.data.objects)
        bpy.ops.easytext.variations(**settings)
        made = [item for item in set(bpy.data.objects) - before if variants.SEED_KEY in item]
        return sorted(made, key=lambda item: item[variants.SEED_KEY][1])

    def variant_of(ob):
        bpy.context.view_layer.objects.active = ob
        done = bpy.ops.easytext.make_variant()
        twin = bpy.context.view_layer.objects.active
        return twin if done == {"FINISHED"} and twin != ob else None

    def grid(ob, **settings) -> list:
        """(values, place, mesh, size) of every variant in a grid; its objects are removed again."""
        made = grid_of(ob, **settings)
        found = [
            (values(assets.text_modifier(item)), spot(item), _shape(item), rigs.world_bounds(item)[1]) for item in made
        ]
        if any(list(item[variants.SEED_KEY]) != [settings["seed"], at] for at, item in enumerate(made)):
            errors.append(f"{where}: the variants of a grid do not carry their seed and index")
        bpy.data.batch_remove(made)
        return found

    for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
        where = f"variants, {kind}"
        _start(paths.BLEND_FILE, [group], strip=False)
        bpy.context.view_layer.objects.active = None
        if bpy.ops.easytext.make_variant.poll() or bpy.ops.easytext.variations.poll():
            errors.append(f"{where}: the operators are offered without an active text")
        ob, mod = _text_object("text", bpy.data.node_groups[group])
        ob.location, ob.rotation_euler = (1.0, 2.0, 3.0), (math.radians(90.0), 0.0, 0.0)
        rigs.set_modifier_input(mod, "Bevel", True)
        rigs.set_modifier_input(mod, "Size", 1.5)
        width, height = (rigs.world_bounds(ob)[1][axis] for axis in (0, 2))

        def beside(steps: int, rows: int = 0, width=width, height=height) -> tuple:
            return 1.0 + steps * width * 1.15, 2.0, 3.0 + rows * height * 1.3  # rows go up, away from the floor

        def off(ob, place) -> bool:
            return max(abs(a - b) for a, b in zip(spot(ob), place, strict=True)) > 1e-3

        # one variant: equal, beside the original, active, in its collection
        plain = _shape(ob)
        twin = variant_of(ob)
        other = assets.text_modifier(twin)
        if other is None:
            errors.append(f"{where}: no variant was made, or it is no Easy Text")
            continue
        if values(other) != values(mod) or _shape(twin) != plain or not plain[0]:
            errors.append(f"{where}: the variant differs: {_shape(twin)}, the original {plain}")
        homes = [coll.name for coll in twin.users_collection]
        if homes != [variants.COLLECTION] or twin.name != "text Variant" or twin.get(variants.ORIGINAL_KEY) != "text":
            errors.append(f"{where}: {twin.name} of {twin.get(variants.ORIGINAL_KEY)} is in {homes}")
        if list(bpy.context.selected_objects) != [twin] or twin.data == ob.data:
            errors.append(f"{where}: the variant is not the only selected object, or shares the mesh")
        if off(twin, beside(1)):
            errors.append(f"{where}: the variant stands at {spot(twin)}, expected {beside(1)}")
        # independent in both directions
        depth = rigs.get_modifier_input(mod, "Depth")
        for changed, kept, name in ((other, ob, "variant"), (mod, twin, "original")):
            rigs.set_modifier_input(changed, "Depth", depth * 3.0)
            if _shape(kept) != plain or _shape(changed.id_data) == plain:
                errors.append(f"{where}: Depth on the {name} gives {_shape(changed.id_data)} and {_shape(kept)}")
            rigs.set_modifier_input(changed, "Depth", depth)
        # a layer on the variant paints the variant alone; its tree names the same default materials
        layers.add(other)
        painted = [_faces_with(item, layers.get(other, 1, "Material")) for item in (twin, ob)]
        layers.remove(other, 1)
        if not painted[0] or painted[1]:
            errors.append(f"{where}: a layer on the variant paints {painted[0]} faces there, {painted[1]} here")
        if assets.default_materials(other.node_group) != assets.default_materials(mod.node_group):
            errors.append(f"{where}: the variant's tree has other default materials")
        # the next one, made from the active variant, counts for the same original; a freed spot is used again
        second = variant_of(twin)
        if off(second, beside(2)) or second[variants.ORIGINAL_KEY] != "text":
            errors.append(f"{where}: the second variant stands at {spot(second)}, expected {beside(2)}")
        bpy.data.objects.remove(twin)
        third = variant_of(ob)
        if off(third, beside(1)):
            errors.append(f"{where}: with the first deleted, the next stands at {spot(third)}, expected {beside(1)}")
        bpy.data.batch_remove([second, third])
        # levels: a helper and faces of its own; an offset on the variant leaves the original's outlines
        levels.add(mod)
        levels.refresh(ob, bpy.context.evaluated_depsgraph_get())
        mat = levels.get(mod, 1, "Material")
        twin = variant_of(ob)
        other = assets.text_modifier(twin)
        own, theirs = (levels.helper(item, m, create=False) for item, m in ((twin, other), (ob, mod)))
        faces = _faces_with(ob, mat)
        if None in (own, theirs) or own == theirs or own.data == theirs.data or _faces_with(twin, mat) != faces:
            errors.append(f"{where}: levels: helpers {own} and {theirs}, {_faces_with(twin, mat)} of {faces} faces")
        stacked = _shape(ob)
        levels.write(other, 1, {"Offset": 0.2})
        baked = levels.refresh(twin, bpy.context.evaluated_depsgraph_get())
        if not faces or not baked or _shape(ob) != stacked or _shape(twin)[1][0] >= stacked[1][0]:
            errors.append(f"{where}: a wider level on the variant: {_shape(twin)}, the original {_shape(ob)}")
        bpy.data.objects.remove(twin)
        levels.clear(mod)
        # the generator: a grid, repeated by its seed
        first = grid(ob, count=6, columns=3, seed=1)
        widest, highest = (max(size[axis] for *_rest, size in first) for axis in (0, 2))
        expected = [beside(at % 3 + 1, at // 3, widest, highest) for at in range(6)]
        places = [place for _found, place, *_rest in first]
        if len(first) != 6 or any(
            max(abs(a - b) for a, b in zip(place, want, strict=True)) > 1e-3
            for place, want in zip(places, expected, strict=False)
        ):
            errors.append(f"{where}: the grid stands at {places}, expected {expected}")
        if grid(ob, count=6, columns=3, seed=1) != first:
            errors.append(f"{where}: the same seed gives another grid")
        if [found for found, *_rest in grid(ob, count=6, columns=3, seed=2)] == [found for found, *_rest in first]:
            errors.append(f"{where}: another seed gives the same values")
        fixed = [name for name in values(mod) if name.split(": ")[-1] in ("Size", "Text", "Line 1", "Font")]
        if not fixed or any(found[name] != values(mod)[name] for found, *_rest in first for name in fixed):
            errors.append(f"{where}: the generator changes one of {fixed}")
        switches = dict.fromkeys(("vary_preset", "vary_depth", "vary_bevel", "vary_font"), False)
        same = grid(ob, count=6, columns=3, seed=1, **switches)
        if len(same) != 6 or any(found != values(mod) or mesh != plain for found, _place, mesh, _size in same):
            errors.append(f"{where}: with every switch off the variants differ from the original")
        # no two bounds overlap: a grid with a plate in it, and two grids after a variant
        rigs.set_modifier_input(mod, "Size", 1.0)
        rigs.set_modifier_input(mod, "Bevel", False)
        made = grid_of(ob, seed=1)
        plates = [bool(rigs.get_modifier_input(assets.text_modifier(item), "Plate")) for item in made]
        alone = overlaps([ob, *made])
        bpy.data.batch_remove(made)
        twin = variant_of(ob)
        made = [twin, *grid_of(ob, seed=1), *grid_of(ob, seed=1)]
        together = overlaps([ob, *made])
        bpy.data.batch_remove(made)
        if not any(plates) or alone or len(made) != 13 or together:
            errors.append(f"{where}: plates {plates}; overlaps in one grid {alone}, in two after a variant {together}")
        made = [variant_of(ob), *grid_of(ob, seed=1), *grid_of(ob, seed=1)]
        floor = rigs.world_bounds(ob)[0][2] - rigs.world_bounds(ob)[1][2] / 2
        sunk = [item.name for item in made if item.matrix_world.translation[2] < ob.matrix_world.translation[2] - 1e-4]
        bpy.data.batch_remove(made)
        if sunk:
            errors.append(
                f"{where}: variants of an upright text stand below it (its lowest point is at {floor}): {sunk}"
            )
        made = grid_of(ob, count=8, columns=8, seed=1)
        made += [variant_of(ob), variant_of(ob)]
        after = overlaps([ob, *made])
        bpy.data.batch_remove(made)
        if len(made) != 10 or after:
            errors.append(f"{where}: two variants after a row of 8: overlaps {after}")
        # the motion stays, also where a look preset switches it off
        before = [rigs.get_modifier_input(mod, name) for name in ("Animate", "Duration")]
        rigs.set_modifier_input(mod, "Animate", True)
        rigs.set_modifier_input(mod, "Duration", 37)
        made = grid_of(ob, seed=1)
        moving = {
            tuple(rigs.get_modifier_input(assets.text_modifier(item), name) for name in ("Animate", "Duration"))
            for item in made
        }
        bpy.data.batch_remove(made)
        if moving != {(True, 37)}:
            errors.append(f"{where}: with Animate on and Duration 37 the variants have {moving}")
        for name, value in zip(("Animate", "Duration"), before, strict=True):
            rigs.set_modifier_input(mod, name, value)
        # a keyed Depth is not varied: the keys and the values at both frames are the original's
        holder, attribute = rigs.value_holder(mod, "Depth")
        for frame, value in ((1, depth), (11, depth * 2.0)):
            setattr(holder, attribute, value)
            holder.keyframe_insert(attribute, frame=frame)
        bpy.context.scene.frame_set(1)
        made = grid_of(ob, seed=1, vary_depth=True)
        # read before an evaluation: that writes the keys' value again and would hide a varied one
        varied = assets.text_modifier(made[0])
        for look in (0.0, 0.9):
            variants._vary(varied, (look, 0.9, 0.9, 0.0), True, True, True, [])
            if abs(rigs.get_modifier_input(varied, "Depth") - depth) > 1e-5:
                errors.append(f"{where}: keyed Depth is set to {rigs.get_modifier_input(varied, 'Depth')}, not {depth}")
        for frame, value in ((1, depth), (11, depth * 2.0)):
            bpy.context.scene.frame_set(frame)
            found = {round(rigs.get_modifier_input(assets.text_modifier(item), "Depth"), 4) for item in (ob, *made)}
            if found != {round(value, 4)}:
                errors.append(f"{where}: keyed Depth at frame {frame}: {found}, expected {value}")
        for item in (ob, *made):
            keyed = item if group == registry.MAIN else assets.text_modifier(item).node_group
            curves = keyed.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
            points = [[round(v, 4) for v in point.co] for curve in curves for point in curve.keyframe_points]
            if points != [[1.0, round(depth, 4)], [11.0, round(depth * 2.0, 4)]]:
                errors.append(f"{where}: keyed Depth: {item.name} has the keys {points}")
        bpy.data.batch_remove(made)
        (ob if group == registry.MAIN else mod.node_group).animation_data_clear()
        bpy.context.scene.frame_set(1)
        rigs.set_modifier_input(mod, "Depth", depth)
        width = rigs.world_bounds(ob)[1][0]
        # keys: the variant has its own, and a keyed location does not pull it back onto the original
        holder, attribute = rigs.value_holder(mod, "Depth")
        holder.keyframe_insert(attribute, frame=1)
        ob.keyframe_insert("location", frame=1)
        twin = variant_of(ob)
        other = assets.text_modifier(twin)
        keyed = (ob, twin) if group == registry.MAIN else (mod.node_group, other.node_group)
        for source, copy in {(ob, twin), keyed}:
            here, there = source.animation_data.action, copy.animation_data.action
            if there is None or here == there or copy.animation_data.action_slot is None:
                errors.append(f"{where}: {copy.name} has the action {there}, the original {here}")
                continue
            for curve in there.layers[0].strips[0].channelbags[0].fcurves:
                if curve.data_path != "location":
                    curve.keyframe_points[0].co.y = depth * 3.0
                    curve.update()
        bpy.context.scene.frame_set(1)
        depths = [round(_shape(item)[2][2] - _shape(item)[1][2], 3) for item in (ob, twin)]
        if depths[0] >= depths[1] or off(twin, beside(1, 0, width)):
            errors.append(
                f"{where}: keyed: depths {depths}, the variant at {spot(twin)}, expected {beside(1, 0, width)}"
            )
        print(
            f"[addon] {where}: copy, collection, place, both directions, layer, second, deleted, levels, grid, "
            f"seeds, switches, overlaps, motion, keyed input, keys"
        )
        for leveled in (False, True):
            _check_remove_variants(errors, kind, group, leveled=leveled)
    for cls in variants.CLASSES:
        bpy.utils.unregister_class(cls)


def check_effects(errors: list[str]) -> None:
    """Effects (order 26, way B): `effects.add` appends ET Effect from the asset file and puts the modifier after
    the text, a Scatter effect adds faces, the stack moves and removes as the panel asks, and nothing moves an
    effect before the text; a second add shares the groups the first brought (no numbered copies)."""
    import bpy

    _update, rigs, _assets = _addon()
    effects = importlib.import_module("easy_text.effects")
    where = "effects, modifier text"
    _start(paths.BLEND_FILE, [registry.MAIN], strip=False)
    ob, mod = _text_object("text", bpy.data.node_groups[registry.MAIN])
    rigs.set_modifier_input(mod, "Bevel", False)
    plain = _face_count(ob)
    first = effects.add(ob, mod)
    if first.node_group is None or first.node_group.name != effects.GROUP:
        errors.append(f"{where}: add gave the group {first.node_group and first.node_group.name!r}")
        return
    if [m.name for m in ob.modifiers] != [mod.name, first.name]:
        errors.append(f"{where}: the effect is not after the text: {[m.name for m in ob.modifiers]}")
    if _face_count(ob) != plain:
        errors.append(f"{where}: an effect at its defaults (None) changed the face count {plain} -> {_face_count(ob)}")
    if effects._effect_name(first) != "Effect":
        errors.append(f"{where}: a new effect without a kind is titled {effects._effect_name(first)!r}")
    rigs.set_modifier_input(first, "Effect", "Scatter")
    rigs.set_modifier_input(first, "Amount", 200.0)
    if effects._effect_name(first) != "Scatter":
        errors.append(f"{where}: the row title of a Scatter effect reads {effects._effect_name(first)!r}")
    scattered = _face_count(ob)
    if scattered <= plain:
        errors.append(f"{where}: Scatter gave {scattered} faces, no more than the text's {plain}")
    second = effects.add(ob, mod, "Deform")
    if rigs.get_modifier_input(second, "Effect") != "Deform" or effects._effect_name(second) != "Deform":
        errors.append(f"{where}: add with the kind Deform gave {rigs.get_modifier_input(second, 'Effect')!r}")
    for kind, _label, _tip in effects.KINDS:  # every kind the sidebar offers is an option of the group's menu
        try:
            rigs.set_modifier_input(second, "Effect", kind)
        except (TypeError, ValueError, KeyError) as exc:
            errors.append(f"{where}: the Effect menu of the group has no option {kind!r}: {exc}")
    rigs.set_modifier_input(second, "Effect", "Deform")
    # the sidebar's table of what each kind shows names inputs of the group, and leaves each kind its own
    names = {item.name for item in second.node_group.interface.items_tree if item.item_type == "SOCKET"}
    for kind, keeps, drops in (
        ("Deform", "Amount", "Object"),
        ("Displace", "Seed", "Object"),
        ("Scatter", "Object", "Source"),
    ):
        rigs.set_modifier_input(second, "Effect", kind)
        hide, labels = effects.shown(second)
        if (hide | set(labels)) - names or keeps in hide or drops not in hide or "Strength" in hide:
            errors.append(
                f"{where}: {kind} hides {sorted(hide)} and relabels {sorted(labels)}; inputs: {sorted(names)}"
            )
    # the selection shows what its Rule and Falloff use
    for rule, falloff, keeps, drops in (
        ("Every Element", "None", "Face Side", "N"),
        ("Every Nth", "None", "N", "Share"),
        ("Range", "Sphere", "Radius", "N"),
        ("Random", "Noise", "Select Seed", "Shape"),
    ):
        rigs.set_modifier_input(second, "Rule", rule)
        rigs.set_modifier_input(second, "Falloff", falloff)
        hide, labels = effects.shown(second)
        if (hide | set(labels)) - names or keeps in hide or drops not in hide:
            errors.append(f"{where}: selection {rule} / {falloff} hides {sorted(hide)}")
    rigs.set_modifier_input(second, "Rule", "Every Element")
    rigs.set_modifier_input(second, "Falloff", "None")
    rigs.set_modifier_input(second, "Effect", "None")
    if not {"Rule", "Strength", "Amount"} <= effects.shown(second)[0]:
        errors.append(f"{where}: an effect without a kind shows more than its menu")
    rigs.set_modifier_input(second, "Effect", "Deform")
    groups = sorted(g.name for g in bpy.data.node_groups if _COPY_SUFFIX.search(g.name))
    if groups:
        errors.append(f"{where}: the second effect brought numbered copies {groups}")
    order = [m.name for m in ob.modifiers]
    if order != [mod.name, first.name, second.name]:
        errors.append(f"{where}: two effects, order {order}")
    if not effects.move(ob, mod, second.name, -1) or [m.name for m in ob.modifiers] != [
        mod.name,
        second.name,
        first.name,
    ]:
        errors.append(f"{where}: move up failed: {[m.name for m in ob.modifiers]}")
    if effects.move(ob, mod, second.name, -1) or list(ob.modifiers)[0] != mod:
        errors.append(f"{where}: an effect moved before the text: {[m.name for m in ob.modifiers]}")
    if not effects.remove(ob, first.name) or _face_count(ob) != plain:
        errors.append(f"{where}: after removing the Scatter effect {_face_count(ob)} faces, expected {plain}")
    if effects.remove(ob, mod.name):
        errors.append(f"{where}: remove took the text modifier")
    if effects.effects(ob, mod) != [second]:
        errors.append(f"{where}: the stack reads {[m.name for m in effects.effects(ob, mod)]}, expected one effect")
    print(
        f"[addon] {where}: add after the text, Scatter {plain} -> {scattered} faces, move, remove, no numbered copies"
    )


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


def _points(ob, frame: int):
    """The places of all points of a text at a frame."""
    import bpy
    import numpy as np

    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    mesh = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    places = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", places)
    return places


def _apart(one, other) -> float:
    """The largest distance between two results of `_points`; infinite when the numbers of points differ."""
    return float(abs(one - other).max(initial=0.0)) if one.shape == other.shape else float("inf")


def check_lines(errors: list[str]) -> None:
    """Any number of lines on both kinds of text: `lines.write` and `lines.read` give the same lines back with
    the mesh of the lines typed into one field, the control panel refuses what its four fields cannot hold, the
    property `easytext_text` reads and writes the lines, and assigning it releases a frozen text."""
    import bpy

    _update, rigs, assets = _addon()
    addon = sys.modules["easy_text"]
    freeze = importlib.import_module("easy_text.freeze")
    lines = importlib.import_module("easy_text.lines")
    run = bpy.ops.easytext
    six = ["One", "Two", "Three", "Four", "Five", "Six"]
    four = six[:4]
    gap = ["A", "", "B"]
    cases = {
        "one line": ["One"],
        "four lines": four,
        "six lines": six,
        "an empty line in the middle": gap,
        "an empty line at the top": ["", "A", "B"],
        "an empty line at the end": ["A", "B", ""],
        "only empty lines": ["", ""],
        "100 short lines": [f"L{number}" for number in range(100)],
    }

    def start(group: str):
        """An active text in an empty file."""
        _start(paths.BLEND_FILE, [group], strip=False)
        ob, mod = _text_object("text", bpy.data.node_groups[group])
        bpy.context.view_layer.objects.active = ob
        return ob, mod

    def fields(mod) -> list[str]:
        return [rigs.get_modifier_input(mod, name) for name in lines.names(mod)]

    def fill(mod, values: list[str]) -> None:
        """Type into the fields, as by hand; the fields without a value are emptied."""
        for name, value in zip(lines.names(mod), values + [""] * (4 - len(values)), strict=True):
            rigs.set_modifier_input(mod, name, value)

    def put(ob, mod, new: list[str]) -> None:
        """Write the lines; they must read back as they are, joined in `easytext_text`."""
        done = lines.write(mod, new)
        found = lines.read(mod)
        if not done or found != new or ob.easytext_text != "\n".join(new):
            errors.append(
                f"{where}: {len(new)} lines {new[:6]}: write {done}, read {len(found)} lines {found[:8]}, "
                f"easytext_text is {ob.easytext_text[:40]!r}"
            )

    def mesh_of(ob) -> tuple:
        return _points(ob, 1), _shape(ob)

    def same(one: tuple, other: tuple) -> bool:
        return _apart(one[0], other[0]) < 1e-6 and one[1] == other[1]

    def height(shape: tuple) -> float:
        return shape[2][1] - shape[1][1]

    def line_values(ob) -> set[int]:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
        geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
        layer = geometry.mesh.attributes.get("et_line_index") if geometry.mesh else None
        return {item.value for item in layer.data} if layer else set()

    addon.register()
    try:
        for kind, group in (("modifier text", registry.MAIN), ("control panel text", registry.PANEL)):
            where = f"lines, {kind}"
            panel = group == registry.PANEL
            # the lines come back, and make the mesh of the same lines typed into the first field
            ob, mod = start(group)
            shapes = {}
            for case, new in cases.items():
                put(ob, mod, new)
                if case == "six lines":
                    held = fields(mod)
                    if held != [*six[:3], "\n".join(six[3:])]:
                        errors.append(f"{where}: after six lines the fields hold {held}")
                written = mesh_of(ob)
                shapes[case] = written[1]
                if any(new) and not written[0].size:
                    errors.append(f"{where}: {case}: the text has no mesh")
                fill(mod, ["\n".join(new)])
                if not same(written, mesh_of(ob)):
                    errors.append(f"{where}: {case}: written and typed into the first field give different meshes")
                if case == "four lines":
                    fill(mod, four)
                    if not same(written, mesh_of(ob)):
                        errors.append(f"{where}: {case}: written and one line per field give different meshes")
            put(ob, mod, ["A", "B"])
            if not height(shapes["an empty line in the middle"]) > height(_shape(ob)) + 0.1:
                errors.append(f"{where}: an empty line in the middle leaves no gap")
            rigs.set_modifier_input(mod, "Keep Helper Attributes", True)
            put(ob, mod, six)
            if len(line_values(ob)) != len(six):
                errors.append(f"{where}: six lines have the et_line_index values {sorted(line_values(ob))}")

            # the room of the fields: 1023 bytes each on the control panel, any length on a modifier
            ob, mod = start(group)
            long = [f"{number:03d} " + "x" * 26 for number in range(150)]
            put(ob, mod, long[:120])
            if panel:
                sizes = [len(value.encode()) for value in fields(mod)]
                if max(sizes) > lines.SOCKET_BYTES:
                    errors.append(f"{where}: after 120 lines the fields hold {sizes} bytes")
                refused = (
                    ("150 lines", long),
                    ("600 two-byte letters", ["ä" * 600]),
                    ("a line of 1024 bytes", ["x" * 1024]),
                    ("five lines of 1023 bytes", ["x" * 1023] * 5),
                )
                for case, new in refused:
                    held, points = fields(mod), len(_points(ob, 1))
                    done = lines.write(mod, new)
                    if done or fields(mod) != held or len(_points(ob, 1)) != points or not points:
                        errors.append(f"{where}: {case}: write {done}, or the fields or the mesh changed")
                put(ob, mod, ["ä" * 500])
                # to the byte: a field keeps 1023 bytes, and an empty line after a full field goes to the next one
                for new in (["x" * 1023], ["x" * 1023] * 4, ["x" * 1023, "", "B"], ["ä" * 511 + "x", "B" * 1023]):
                    put(ob, mod, new)
                    sizes = [len(value.encode()) for value in fields(mod)]
                    if max(sizes) > 1023:
                        errors.append(f"{where}: lines of {[len(line.encode()) for line in new]} bytes: fields {sizes}")
            else:
                put(ob, mod, long)
                put(ob, mod, ["ä" * 600])

            # fields filled by hand with a gap between them: written again as read, the text looks the same
            ob, mod = start(group)
            fill(mod, ["A", "", "C"])
            typed = mesh_of(ob)
            if lines.read(mod) != ["A", "C"] or not lines.write(mod, lines.read(mod)) or not same(typed, mesh_of(ob)):
                errors.append(f"{where}: fields A, empty, C read {lines.read(mod)} or change when written again")

            # the sidebar draws the box in place of the four fields, on the node that holds them
            names, node = lines.custom(ob, mod)
            if list(names) != list(lines.names(mod)) or not callable(names[lines.names(mod)[0]]):
                errors.append(f"{where}: the sidebar replaces {list(names)}")
            if (node is not None) != panel or (panel and node.name != "Text Lines"):
                errors.append(f"{where}: the box stands on the node {node and node.name!r}")

            # the property of the whole text
            ob, mod = start(group)
            for text, new in (("A\nB", ["A", "B"]), ("A\r\nB\rC", ["A", "B", "C"])):
                ob.easytext_text = text
                if lines.read(mod) != new or ob.easytext_text != "\n".join(new):
                    errors.append(f"{where}: assigning {text!r} gives {lines.read(mod)}")
            put(ob, mod, six)
            written = fields(mod)
            fill(mod, ["Other"])
            ob.easytext_text = "\n".join(six)
            if fields(mod) != written:
                errors.append(f"{where}: six lines assigned give the fields {fields(mod)}, written {written}")
            if panel:
                held, text = fields(mod), ob.easytext_text
                ob.easytext_text = "\n".join(long)
                if fields(mod) != held or ob.easytext_text != text:
                    errors.append(f"{where}: assigning 150 lines changes the text")

            # assigning the text releases a frozen one
            ob, mod = start(group)
            put(ob, mod, six)
            bpy.context.view_layer.update()
            if run.freeze() != {"FINISHED"} or freeze.KEY not in ob:
                errors.append(f"{where}: the text cannot be frozen")
            before = _points(ob, 1)
            ob.easytext_text = "Another"
            bpy.context.view_layer.update()
            if freeze.KEY in ob or _apart(before, _points(ob, 1)) < 1e-4:
                errors.append(f"{where}: assigning a text leaves it frozen or with its old mesh")

        # a control panel linked from another file: what is written there is not saved, so the box is off
        where = "lines, linked control panel"
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(str(paths.BLEND_FILE), link=True) as (_source, target):
            target.node_groups = [registry.PANEL]
        tree = bpy.data.node_groups[registry.PANEL]
        ob, mod = _text_object("text", tree)
        held = fields(mod)
        ob.easytext_text = "Changed"
        if tree.library is None or lines.available(mod) or lines.custom(ob, mod)[0] or fields(mod) != held:
            errors.append(f"{where}: available {lines.available(mod)}, fields {held} -> {fields(mod)}")
        if lines.write(mod, ["Changed"]) or fields(mod) != held:
            errors.append(f"{where}: write changes the linked fields")

        where = "lines"
        bpy.ops.wm.read_factory_settings(use_empty=True)
        done = run.create_text(text="\n".join(six), control_panel=False)
        found = lines.read(assets.text_modifier(bpy.context.view_layer.objects.active))
        if done != {"FINISHED"} or found != six:
            errors.append(f"{where}: create_text {done} with six lines reads {found}")
        print(
            f"[addon] lines: {len(cases)} line lists on both kinds read back with the mesh of typed lines, panel "
            "limit to the byte, fields with a gap, the sidebar hook, the text property, a linked panel is left "
            "alone, Create Text, an assigned text releases a freeze"
        )
    finally:
        addon.unregister()


FREEZE_FRAMES = (4, 9, 20)  # in the entrance that `check_freeze` plays
UNSEEN = ("a value inside a node group", "the keys of Depth")  # changes that leave the mesh of this text as it is


def check_freeze(errors: list[str]) -> None:
    """Freeze for Playback on both kinds of text, through the registered operators and handlers: the frozen
    frames are the open ones; every change of the still text releases it and shows, wherever it is made; a change
    of the animation does not; what moves by itself is refused; update, variants, save and reopen, levels."""
    import tempfile

    import bpy

    update, rigs, assets = _addon()
    addon = sys.modules["easy_text"]
    freeze = importlib.import_module("easy_text.freeze")
    levels = importlib.import_module("easy_text.levels")
    variants = importlib.import_module("easy_text.variants")
    run = bpy.ops.easytext

    def motion_input(mod, name: str) -> tuple:
        """(owner, property) of an input of the animation, on the control panel from the node Animation itself."""
        if rigs.is_panel(mod.node_group):
            return group_socket(mod.node_group.nodes["Animation"], name), "default_value"
        return rigs.value_holder(mod, name)

    def start(group: str, **values):
        """A bevelled, animated text in an empty file."""
        _start(paths.BLEND_FILE, [group], strip=False)
        ob, mod = _text_object("text", bpy.data.node_groups[group])
        bpy.context.view_layer.objects.active = ob
        motion = {"Animate": True, "Start": 1, "Duration": 12, "Stagger": 1.0, "Offset": (0.0, 0.0, 0.5)}
        for name, value in {"Bevel": True, **values}.items():
            rigs.set_modifier_input(mod, name, value)
        for name, value in motion.items():
            setattr(*motion_input(mod, name), value)
        bpy.context.view_layer.update()
        return ob, mod

    def shots(ob) -> list:
        return [_points(ob, frame) for frame in FREEZE_FRAMES]

    def most_apart(one: list, other: list) -> float:
        return max(map(_apart, one, other))

    def is_frozen(ob) -> bool:
        return freeze.KEY in ob and freeze.frozen(assets.text_modifier(ob))

    def is_open(ob) -> bool:
        return freeze.KEY not in ob and not freeze.frozen(assets.text_modifier(ob))

    def frozen(ob) -> bool:
        bpy.context.view_layer.objects.active = ob
        bpy.context.view_layer.update()
        return is_frozen(ob) or (run.freeze.poll() and run.freeze() == {"FINISHED"} and is_frozen(ob))

    def changes(ob, mod, line: str) -> dict:
        """{what: a function that changes it} for the still part of a text, in every place it can be changed."""
        fonts = pathlib.Path(bpy.utils.system_resource("DATAFILES", path="fonts"))
        font = bpy.data.fonts.load(str(fonts / "DejaVuSansMono.woff2"))
        data = bpy.data.curves.new("Profile", "CURVE")
        spline = data.splines.new("POLY")
        spline.points.add(2)
        for point, place in zip(spline.points, ((0, 0), (0.2, 0.8), (1, 1)), strict=True):
            point.co = (*place, 0.0, 1.0)
        rigs.set_modifier_input(mod, "Profile Type", "Custom")
        rigs.set_modifier_input(mod, "Profile Curve", bpy.data.objects.new("Profile", data))
        levels.add(mod)
        bpy.context.view_layer.update()
        levels.refresh(ob, bpy.context.evaluated_depsgraph_get())
        depth, attribute = rigs.value_holder(mod, "Depth")
        inner = bpy.data.node_groups[".ET Mesh Generation"].nodes["Width if Bevel"].inputs["False"]

        def change_profile():
            spline.points[1].co = (0.8, 0.2, 0.0, 1.0)
            data.update_tag()

        def change_hidden():
            ob.hide_viewport = True
            bpy.context.view_layer.update()
            rigs.set_modifier_input(mod, "Depth", 0.3)

        return {
            line: lambda: rigs.set_modifier_input(mod, line, "Another"),
            "Size": lambda: rigs.set_modifier_input(mod, "Size", 1.5),
            "Font": lambda: rigs.set_modifier_input(mod, "Font", font),
            "Level 1 Offset": lambda: levels.write(mod, 1, {"Offset": 0.2}),
            "Depth, written to its socket": lambda: setattr(depth, attribute, 0.25),
            "the curve in Profile Curve": change_profile,
            "Depth of a hidden text": change_hidden,
            "a value inside a node group": lambda: setattr(inner, "default_value", 0.001),
            "the keys of Depth": lambda: depth.keyframe_insert(attribute, frame=1),
        }

    def refused(ob, mod, why: str) -> None:
        bpy.context.view_layer.update()
        if run.freeze.poll() or freeze.freeze(bpy.context, ob, mod) is None or not is_open(ob):
            errors.append(f"{where}: a text with {why} is not refused")

    addon.register()
    try:
        for kind, group, line in (
            ("modifier text", registry.MAIN, "Text"),
            ("control panel text", registry.PANEL, "Line 1"),
        ):
            where = f"freeze, {kind}"
            # (a) the frozen frames are the open ones
            ob, mod = start(group)
            opened = shots(ob)
            if _apart(opened[0], opened[2]) < 0.1:
                errors.append(f"{where}: the animation of the check does not move the text")
            if not frozen(ob) or not len(freeze._bakes(mod)[0].data_blocks):
                errors.append(f"{where}: after Freeze the bake holds no data")
            if most_apart(opened, shots(ob)) > 1e-6:
                errors.append(f"{where}: frozen and open frames are {most_apart(opened, shots(ob))} apart")
            if run.unfreeze() != {"FINISHED"} or not is_open(ob) or most_apart(opened, shots(ob)) > 1e-6:
                errors.append(f"{where}: Release leaves a bake, a signature or another mesh")

            # (b) a change of the still text releases it, and it shows
            for name, change in changes(ob, mod, line).items():
                if not frozen(ob):
                    errors.append(f"{where}: the text cannot be frozen before the change of {name}")
                before = _points(ob, 20)
                change()
                bpy.context.view_layer.update()
                if not is_open(ob):
                    errors.append(f"{where}: a change of {name} does not release the freeze")
                ob.hide_viewport = False
                bpy.context.view_layer.update()
                levels.refresh(ob, bpy.context.evaluated_depsgraph_get())
                if name not in UNSEEN and _apart(before, _points(ob, 20)) < 1e-4:
                    errors.append(f"{where}: after a change of {name} the text shows its old mesh")

            # (c) the animation is behind the bake: it changes, and the text stays frozen
            ob, mod = start(group)
            ready = frozen(ob)
            for name, value in {"Duration": 30, "Stagger": 2.0, "Offset": (0.3, 0.0, 1.0), "Seed": 3}.items():
                setattr(*motion_input(mod, name), value)
                bpy.context.view_layer.update()
                if not ready or not is_frozen(ob):
                    errors.append(f"{where}: a change of {name} releases the freeze")
            changed = shots(ob)
            freeze.release(ob, mod)
            if most_apart(changed, opened) < 0.01 or most_apart(changed, shots(ob)) > 1e-6:
                errors.append(f"{where}: a frozen text does not follow its animation inputs")

            # (d) what moves by itself is refused
            rigs.set_modifier_input(mod, "Source", "Number")
            refused(ob, mod, "Source on Number")
            rigs.set_modifier_input(mod, "Source", "Text")
            slot, attribute = motion_input(mod, "Duration")
            slot.keyframe_insert(attribute, frame=1)
            if not frozen(ob):
                errors.append(f"{where}: a keyframe on Duration keeps the text from being frozen")
            freeze.release(ob, mod)
            slot, attribute = rigs.value_holder(mod, "Size")
            slot.keyframe_insert(attribute, frame=1)
            refused(ob, mod, "a keyframe on Size")
            slot.keyframe_delete(attribute, frame=1)
            slot.driver_add(attribute)
            refused(ob, mod, "a driver on Size")

            # (e) the update releases, and the new groups can be frozen
            ob, mod = start(group)
            ready = frozen(ob)
            _strip_stamps()
            bpy.context.view_layer.update()
            ready = ready and frozen(ob)  # the version is part of the signature
            report = update.update_file(paths.BLEND_FILE)
            bpy.context.view_layer.update()
            if not ready or report["released"] != 1 or not is_open(ob):
                errors.append(f"{where}: Update Groups released {report['released']} of 1 frozen text")
            if assets.is_outdated(mod.node_group) or most_apart(opened, shots(ob)) > 1e-6 or not frozen(ob):
                errors.append(f"{where}: after Update Groups the text is not the same or cannot be frozen")

            # (f) a variant with values of its own is released and shows them; the original stays frozen
            setattr(*motion_input(mod, "Animate"), False)
            still = _shape(ob)
            run.variations(count=3, columns=3, seed=2, vary_preset=False, vary_depth=True, vary_bevel=False)
            bpy.context.view_layer.update()
            made = [item for item in bpy.data.objects if variants.SEED_KEY in item]
            for item in made:
                depth = rigs.get_modifier_input(assets.text_modifier(item), "Depth")
                thick = _shape(item)[2][2] - _shape(item)[1][2]
                if not is_open(item) or abs(thick - depth) > 1e-3:
                    errors.append(f"{where}: {item.name} is {thick} deep, its Depth is {depth}, open: {is_open(item)}")
            if len(made) != 3 or not is_frozen(ob) or _shape(ob) != still:
                errors.append(f"{where}: {len(made)} of 3 variants, the original is frozen: {is_frozen(ob)}")

            # (g) save and reopen; (h) three levels and a plate
            ob, mod = start(group, Plate=True)
            levels.apply_preset(mod, "STEPS")
            bpy.context.view_layer.update()
            levels.refresh(ob, bpy.context.evaluated_depsgraph_get())
            opened = shots(ob)
            if not frozen(ob) or most_apart(opened, shots(ob)) > 1e-6:
                errors.append(f"{where}: three levels and a plate: {most_apart(opened, shots(ob))} apart when frozen")
            if levels.refresh(ob, bpy.context.evaluated_depsgraph_get()) or not is_frozen(ob):
                errors.append(f"{where}: the levels of a frozen text are baked again without a change")
            with tempfile.TemporaryDirectory() as folder:
                file = str(pathlib.Path(folder) / "frozen.blend")
                bpy.ops.wm.save_as_mainfile(filepath=file)
                bpy.ops.wm.open_mainfile(filepath=file)
                ob = bpy.data.objects["text"]
                if not is_frozen(ob) or most_apart(opened, shots(ob)) > 1e-6:
                    errors.append(f"{where}: reopened: frozen {is_frozen(ob)}, {most_apart(opened, shots(ob))} apart")
                # a file saved between a change and its release: opening it releases
                freeze.unregister_handlers()
                rigs.set_modifier_input(assets.text_modifier(ob), "Size", 2.0)
                bpy.ops.wm.save_as_mainfile(filepath=file)
                freeze.register_handlers()
                bpy.ops.wm.open_mainfile(filepath=file)
                if not is_open(bpy.data.objects["text"]):
                    errors.append(f"{where}: a file saved with an outdated bake opens frozen")
                # a script that changes a text and renders at once: the render asks before it starts
                ob = bpy.data.objects["text"]
                ready = frozen(ob)
                rigs.set_modifier_input(assets.text_modifier(ob), "Size", 1.0)
                freeze._on_render_init()
                if not ready or not is_open(ob):
                    errors.append(f"{where}: a render right after a change starts with the old bake")
                bpy.ops.wm.read_factory_settings(use_empty=True)
            print(
                f"[addon] {where}: {len(FREEZE_FRAMES)} equal frames, 9 changes release, 4 of the "
                "animation do not, Number, keyframe and driver refused, update, variants, levels and plate, reopen"
            )
    finally:
        addon.unregister()


def main() -> int:
    if not paths.BLEND_FILE.exists():
        print(f"[addon] build the assets first: {paths.BLEND_FILE} is missing")
        return 1
    errors: list[str] = []
    check_presets(errors)
    check_layers(errors)
    check_levels(errors)
    check_level_glyphs(errors)
    check_number_text(errors)
    check_durations(errors)
    check_material_library(errors)
    check_user_presets(errors)
    check_variants(errors)
    check_builtin_font(errors)
    check_lines(errors)
    check_freeze(errors)
    check_effects(errors)
    check_old_texts(errors)
    if errors:
        print("[addon] FAILED:\n  " + "\n  ".join(errors))
        return 1
    print("[addon] OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
