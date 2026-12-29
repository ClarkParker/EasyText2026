"""Checks the update path of the add-on (extension/easy_text/update.py): a file with old node groups gets the
built ones and every value stays on the input it belongs to.

Run: python -m easytext_build.update_check

Without anything else the freshly built asset file plays the old version: its groups are appended without their
version stamp, so the mechanics are checked with every build. Real old versions are checked by naming their
asset files (the `easytext_v3.blend` inside an older add-on zip) in the environment variable
`EASYTEXT_OLD_ASSETS`, separated like `PATH`; there the inputs really differ in number and identifiers."""

from __future__ import annotations

import importlib
import importlib.util
import os
import pathlib
import re
import sys

from . import __version__, paths
from .core import SOCKET_MAP_KEY, VERSION_KEY
from .groups import registry

LIGHT_RIG = "ET Light Rig"
COPY_NAME = re.compile(r"\.\d{3}$")
VALUES = {  # input name: a value far from its default
    "Text": "Update",
    "Line 1": "Update",
    "Line 2": "check",
    "Size": 1.7,
    "Depth": 0.25,
    "Align X": "Left",
    "Bevel": True,
    "Bevel Width": 0.012,
    "Segments": 2,
    "Plate": True,
    "Margin X": 0.61,
    "Corner Radius": 0.11,
    "Offset": (0.2, -0.4, 0.6),
    "Animate": True,
    "Stagger": 3.5,
}


def _addon():
    """The add-on's modules `update` and `rigs`, loaded as a package from the working copy (nothing is registered)."""
    if "easy_text" not in sys.modules:
        folder = paths.ROOT / "extension" / "easy_text"
        spec = importlib.util.spec_from_file_location(
            "easy_text", folder / "__init__.py", submodule_search_locations=[str(folder)]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["easy_text"] = module
        spec.loader.exec_module(module)
    return importlib.import_module("easy_text.update"), importlib.import_module("easy_text.rigs")


def _norm(value):
    import bpy

    if isinstance(value, bpy.types.ID):
        return f"{type(value).__name__}:{value.name}"
    if value is None or isinstance(value, str | bool | int):
        return value
    if isinstance(value, float):
        return round(value, 5)
    return [round(x, 5) for x in value]


def _start(asset: pathlib.Path, names: list[str], *, strip: bool) -> None:
    """An empty file with the named groups of `asset`; `strip` removes the version stamp (a file before 3.0.6)."""
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(asset), link=False) as (_source, target):
        target.node_groups = names
    for library in list(bpy.data.libraries):  # the append's empty library entry is not part of a saved file
        bpy.data.libraries.remove(library)
    if strip:
        for tree in bpy.data.node_groups:
            if VERSION_KEY in tree:
                del tree[VERSION_KEY]


def _text_object(name: str, tree):
    import bpy

    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("Easy Text", "NODES")
    mod.node_group = tree
    return ob, mod


def _set(rigs, mod, values: dict) -> int:
    done = 0
    for name, value in values.items():
        try:
            rigs.set_modifier_input(mod, name, value)
        except KeyError:
            continue  # this tree has no such input
        done += 1
    return done


def _modifier_values(mod) -> dict:
    found = {}
    for name, identifier in dict(mod.node_group[SOCKET_MAP_KEY]).items():
        slot = getattr(mod.properties.inputs, identifier, None)
        if slot is not None:
            found[name] = _norm(slot.value)
    return found


def _panel_values(tree) -> dict:
    found = {}
    for node in tree.nodes:
        if node.type != "GROUP" or node.node_tree is None:
            continue
        seen: dict[str, int] = {}
        for sock in node.inputs:
            seen[sock.name] = seen.get(sock.name, 0) + 1
            if not sock.is_linked and hasattr(sock, "default_value"):
                found[f"{node.name}: {sock.name}" + (f" #{seen[sock.name]}" if seen[sock.name] > 1 else "")] = _norm(
                    sock.default_value
                )
    return found


def _mesh(ob, mod) -> tuple[int, int, list]:
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
    errors = [w.message for w in mod.node_warnings if w.type == "ERROR"]
    return (len(geometry.mesh.vertices), len(geometry.mesh.polygons), errors) if geometry.mesh else (0, 0, errors)


def _file_state(errors: list[str], where: str, *, old_allowed: bool = False) -> None:
    """After an update: only stamped groups, no leftovers of the append."""
    import bpy

    for tree in bpy.data.node_groups:
        if tree.name.endswith(".old"):
            if not old_allowed:
                errors.append(f"{where}: old group left behind: {tree.name}")
        elif tree.type == "GEOMETRY" and tree.get(SOCKET_MAP_KEY) is not None and tree.get(VERSION_KEY) != __version__:
            errors.append(f"{where}: {tree.name} has version stamp {tree.get(VERSION_KEY)!r}")
    for kind in ("node_groups", "materials", "fonts"):
        copies = [item.name for item in getattr(bpy.data, kind) if COPY_NAME.search(item.name)]
        if copies:
            errors.append(f"{where}: copies left behind: {copies}")
    if len(bpy.data.libraries):
        errors.append(f"{where}: library entries left behind: {[lib.filepath for lib in bpy.data.libraries]}")


def _differences(before: dict, after: dict) -> list[str]:
    return [f"{name}: {before[name]!r} became {after[name]!r}" for name in before if before[name] != after.get(name)]


def check_modifier(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A text with its values on the modifier (ET Text Mesh), next to a light rig."""
    import bpy

    update, rigs = _addon()
    where = f"{label}, modifier"
    _start(old, [registry.MAIN, LIGHT_RIG], strip=strip)
    own_material = bpy.data.materials.get("ET Front")
    if own_material is not None:
        own_material["mine"] = True  # the file's own material must survive the update
    ob, mod = _text_object("text", bpy.data.node_groups[registry.MAIN])
    rig = bpy.data.objects.new("rig", None)
    bpy.context.scene.collection.objects.link(rig)
    rig_mod = rig.modifiers.new("Light Rig", "NODES")
    rig_mod.node_group = bpy.data.node_groups[LIGHT_RIG]
    done = _set(rigs, mod, {**VALUES, "Front Material": bpy.data.materials.new("my front")})
    before, mesh_before = _modifier_values(mod), _mesh(ob, mod)
    fonts_before = len(bpy.data.fonts)

    report = update.update_file(paths.BLEND_FILE)
    after, mesh_after = _modifier_values(mod), _mesh(ob, mod)
    for used in (mod, rig_mod):
        if used.node_group.get(VERSION_KEY) != __version__ or used.node_group.name.endswith(".old"):
            errors.append(f"{where}: {used.name} still uses {used.node_group.name}")
    errors += [f"{where}: {line}" for line in _differences(before, after)]
    reference_ob, reference = _text_object("reference", bpy.data.node_groups[registry.MAIN])
    fresh = _modifier_values(reference)
    added = [name for name in after if name not in before]
    errors += [
        f"{where}: new input {name} is {after[name]!r}, default {fresh[name]!r}"
        for name in added
        if after[name] != fresh[name]
    ]
    for name, identifier in dict(reference.node_group[SOCKET_MAP_KEY]).items():  # the same values, set by name
        if name in before:
            getattr(reference.properties.inputs, identifier).value = getattr(
                mod.properties.inputs, dict(mod.node_group[SOCKET_MAP_KEY])[name]
            ).value
    mesh_reference = _mesh(reference_ob, reference)
    if mesh_after[0] == 0 or mesh_after[2] or mesh_after[:2] != mesh_reference[:2]:
        errors.append(f"{where}: mesh after {mesh_after}, a new text with the same values {mesh_reference}")
    if strip and mesh_after != mesh_before:
        errors.append(f"{where}: the same groups give another mesh: {mesh_before} became {mesh_after}")
    if report["lost"] or report["kept"] or report["carried"] < len(before):
        errors.append(f"{where}: report {report}")
    if own_material is not None and not bpy.data.materials["ET Front"].get("mine"):
        errors.append(f"{where}: the file's own material ET Front was replaced")
    if len(bpy.data.fonts) != fonts_before:
        errors.append(f"{where}: {fonts_before} fonts became {len(bpy.data.fonts)}")
    bpy.data.objects.remove(reference_ob)
    _file_state(errors, where)
    try:
        update.update_file(paths.BLEND_FILE)
        errors.append(f"{where}: a second update ran instead of reporting 'up to date'")
    except update.UpdateError:
        pass
    print(
        f"[update] {where}: {done} values set, {len(before)} inputs kept by name, {len(added)} new at their defaults, "
        f"mesh {mesh_before[0]} -> {mesh_after[0]} vertices, {report['groups']} groups replaced"
    )


def check_panel(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A text on the control panel (Easy Text): the values sit on the panel's group nodes."""
    import bpy

    update, rigs = _addon()
    where = f"{label}, control panel"
    _start(old, [registry.PANEL], strip=strip)
    ob, mod = _text_object("text", bpy.data.node_groups[registry.PANEL])
    done = _set(rigs, mod, VALUES)
    before, mesh_before = _panel_values(mod.node_group), _mesh(ob, mod)

    report = update.update_file(paths.BLEND_FILE)
    tree = bpy.data.node_groups[registry.PANEL]
    if mod.node_group != tree or tree.get(VERSION_KEY) != __version__:
        errors.append(f"{where}: the modifier uses {mod.node_group.name}, stamp {mod.node_group.get(VERSION_KEY)!r}")
    after, mesh_after = _panel_values(tree), _mesh(ob, mod)
    errors += [f"{where}: {line}" for line in _differences(before, after)]
    if mesh_after[0] == 0 or mesh_after[2]:
        errors.append(f"{where}: mesh after the update {mesh_after}")
    if strip and mesh_after != mesh_before:
        errors.append(f"{where}: the same groups give another mesh: {mesh_before} became {mesh_after}")
    if report["lost"] or report["kept"] or report["carried"] < len(before):
        errors.append(f"{where}: report {report}")
    _file_state(errors, where)
    with bpy.data.libraries.load(str(paths.BLEND_FILE), link=False) as (_source, target):  # an untouched panel
        target.node_groups = [registry.PANEL]
    fresh = _panel_values(target.node_groups[0])
    added = [name for name in after if name not in before]
    errors += [
        f"{where}: new input {name} is {after[name]!r}, default {fresh[name]!r}"
        for name in added
        if after[name] != fresh[name]
    ]
    print(
        f"[update] {where}: {done} values set, {len(before)} inputs kept by name, {len(added)} new at their defaults, "
        f"mesh {mesh_before[0]} -> {mesh_after[0]} vertices, {report['groups']} groups replaced"
    )


def check_own_tree(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A node tree of the user that contains an Easy Text group keeps the old groups, complete and renamed."""
    import bpy

    update, _rigs = _addon()
    where = f"{label}, own node tree"
    _start(old, [registry.MAIN], strip=strip)
    own = bpy.data.node_groups.new("My Tree", "GeometryNodeTree")
    node = own.nodes.new("GeometryNodeGroup")
    node.node_tree = bpy.data.node_groups[registry.MAIN]
    _ob, mod = _text_object("text", bpy.data.node_groups[registry.MAIN])
    report = update.update_file(paths.BLEND_FILE)
    if node.node_tree is None or node.node_tree.name != registry.MAIN + ".old" or report["kept"] != ["My Tree"]:
        errors.append(f"{where}: the node uses {getattr(node.node_tree, 'name', None)}, report {report}")
    else:
        todo, seen = [node.node_tree], set()
        while todo:  # the old tree must still be whole
            tree = todo.pop()
            if tree.name in seen:
                continue
            seen.add(tree.name)
            for inner in tree.nodes:
                if inner.bl_idname == "NodeUndefined" or (inner.type == "GROUP" and inner.node_tree is None):
                    errors.append(f"{where}: {tree.name} lost its node {inner.name}")
                elif inner.type == "GROUP":
                    todo.append(inner.node_tree)
    if mod.node_group.name != registry.MAIN or mod.node_group.get(VERSION_KEY) != __version__:
        errors.append(f"{where}: the text still uses {mod.node_group.name}")
    _file_state(errors, where, old_allowed=True)
    print(f"[update] {where}: the text is updated, 'My Tree' keeps {node.node_tree.name if node.node_tree else None}")


def check_stops(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """Keyframes on Easy Text inputs stop the update before anything changes; so does a file that is up to date."""
    import bpy

    update, rigs = _addon()
    where = f"{label}, stops"

    def stopped(what: str) -> None:
        names = sorted(tree.name for tree in bpy.data.node_groups)
        try:
            update.update_file(paths.BLEND_FILE)
        except update.UpdateError as exc:
            if sorted(tree.name for tree in bpy.data.node_groups) != names or len(bpy.data.libraries):
                errors.append(f"{where}: {what}: stopped, but the file changed")
            print(f"[update] {where}: {what}: {exc}")
        else:
            errors.append(f"{where}: {what}: the update ran")

    _start(old, [registry.MAIN], strip=strip)
    _ob, mod = _text_object("text", bpy.data.node_groups[registry.MAIN])
    rigs.input_slot(mod, "Size").keyframe_insert("value", frame=1)
    stopped("keyframe on a modifier input")

    _start(old, [registry.PANEL], strip=strip)
    _ob, mod = _text_object("text", bpy.data.node_groups[registry.PANEL])
    rigs.panel_socket(mod.node_group, "Size").keyframe_insert("default_value", frame=1)
    stopped("keyframe on the control panel")

    _start(paths.BLEND_FILE, [registry.MAIN], strip=False)
    _text_object("text", bpy.data.node_groups[registry.MAIN])
    stopped("groups of this version")


def main() -> int:
    if not paths.BLEND_FILE.exists():
        print(f"[update] build the assets first: {paths.BLEND_FILE} is missing")
        return 1
    sources = [("this build without its stamp", paths.BLEND_FILE, True)]
    for entry in filter(None, os.environ.get("EASYTEXT_OLD_ASSETS", "").split(os.pathsep)):
        path = pathlib.Path(entry)
        if not path.exists():
            print(f"[update] FAILED: {path} is missing")
            return 1
        sources.append((f"{path.parent.name}/{path.name}", path, False))
    errors: list[str] = []
    for label, path, strip in sources:
        for check in (check_modifier, check_panel, check_own_tree, check_stops):
            check(label, path, strip=strip, errors=errors)
    if errors:
        print("[update] FAILED:\n  " + "\n  ".join(errors))
        return 1
    print(f"[update] OK ({len(sources)} old version(s), target {__version__})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
