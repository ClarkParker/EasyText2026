"""Checks of the add-on's operators outside the update path, on the built asset file.

    python -m easytext_build.addon_check        (after build)

Presets: the plate belongs to the Sign preset. On both kinds of text Sign gives the plate (input on, faces
with the plate's material in the evaluated mesh), and Sign followed by any other preset leaves none.
"""

from __future__ import annotations

import importlib
import sys

from . import paths
from .groups import registry
from .update_check import _addon, _start, _text_object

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


def main() -> int:
    if not paths.BLEND_FILE.exists():
        print(f"[addon] build the assets first: {paths.BLEND_FILE} is missing")
        return 1
    errors: list[str] = []
    check_presets(errors)
    if errors:
        print("[addon] FAILED:\n  " + "\n  ".join(errors))
        return 1
    print("[addon] OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
