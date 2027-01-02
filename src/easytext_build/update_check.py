"""Checks the update path of the add-on (extension/easy_text/update.py): a file with old node groups gets the
built ones, every value stays on the input it belongs to, and nothing of the user is lost.

Run: python -m easytext_build.update_check

Without anything else the freshly built asset file plays the old version: its groups are appended without their
version stamp, so the mechanics are checked with every build. Real old versions are checked by naming their
asset files (the `easytext_v3.blend` inside an older add-on zip) in the environment variable
`EASYTEXT_OLD_ASSETS`, separated like `PATH`; there the inputs really differ in number and identifiers."""

from __future__ import annotations

import hashlib
import importlib
import importlib.util
import os
import pathlib
import re
import sys
import tempfile

from . import __version__, paths
from .core import DIGEST_KEY, SOCKET_MAP_KEY, VERSION_KEY
from .groups import et_effects, registry

LIGHT_RIG = "ET Light Rig"
COPY_NAME = re.compile(r"\.\d{3}$")
WORDS = "my own words"  # what the user writes into a note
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
EFFECT_VALUES = {  # the same for the inputs of an effect; its Origin gets an object
    "Effect": "Scatter",
    "Strength": 0.8,
    "Amount": 300.0,
    "Scale": 0.07,
    "Seed": 5,
    "Falloff": "Sphere",
    "Radius": 0.4,
    "Invert": True,
}
MOTION = {  # one letter four times: every letter weighs the same, whatever the mesh of a version looks like
    "Text": "IIII",
    "Line 1": "IIII",
    "Line 2": "",
    "Bevel": False,
    "Animate": True,
    "Start": 1,
    "Duration": 20,
    "Stagger": 2.0,
    "Offset": (0.0, 1.5, 0.0),
    "Hide Before Start": False,
}
MOTION_FRAMES = (1, 3, 5, 8, 11, 14, 17, 20, 23, 26, 40)
MOTION_REST = 200  # long after the last letter has arrived
MOTION_TOLERANCE = 0.0005  # parts of the way; the same curve differs by float noise only
OLD_EASINGS = ("Linear", "Ease In", "Ease Out", "Ease In-Out", "Overshoot")  # the options up to 3.0.7
NEW_EASINGS = (  # a file that has the easing families already: the same groups must give the same motion
    {"Easing": "Quad", "Ease Direction": "In"},
    {"Easing": "Back", "Ease Direction": "Out"},
    {"Easing": "Bounce", "Ease Direction": "In-Out"},
)


def _addon():
    """The add-on's modules `update`, `rigs` and `assets`, loaded as a package from the working copy (nothing is
    registered). The add-on reads the built asset file."""
    if "easy_text" not in sys.modules:
        folder = paths.ROOT / "extension" / "easy_text"
        spec = importlib.util.spec_from_file_location(
            "easy_text", folder / "__init__.py", submodule_search_locations=[str(folder)]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["easy_text"] = module
        spec.loader.exec_module(module)
    assets = importlib.import_module("easy_text.assets")
    assets.ASSET_FILE = paths.BLEND_FILE
    return importlib.import_module("easy_text.update"), importlib.import_module("easy_text.rigs"), assets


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
        _strip_stamps()


def _strip_stamps() -> None:
    """The groups of the file count as older than every version: the next update replaces them."""
    import bpy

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
        if hasattr(slot, "value"):  # a geometry or closure input has none
            found[name] = _norm(slot.value)
    return found


def _panel_values(tree) -> dict:
    """{"node: input": value}; the Duration of Text Settings (up to 3.0.30) goes by its name of today."""
    found = {}
    for node in tree.nodes:
        if node.type != "GROUP" or node.node_tree is None:
            continue
        seen: dict[str, int] = {}
        for sock in node.inputs:
            seen[sock.name] = seen.get(sock.name, 0) + 1
            if not sock.is_linked and hasattr(sock, "default_value"):
                name = f"{node.name}: {sock.name}" + (f" #{seen[sock.name]}" if seen[sock.name] > 1 else "")
                name = "Text Settings: Number Duration" if name == "Text Settings: Duration" else name
                found[name] = _norm(sock.default_value)
    return found


def _mesh(ob, mod) -> tuple[int, int, list, list]:
    """(vertices, faces, node errors, material names) of the evaluated text."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
    errors = [w.message for w in mod.node_warnings if w.type == "ERROR"]
    if not geometry.mesh:
        return 0, 0, errors, []
    materials = sorted(material.name for material in geometry.mesh.materials if material is not None)
    return len(geometry.mesh.vertices), len(geometry.mesh.polygons), errors, materials


def _names() -> dict[str, list[str]]:
    """The names of everything an update may touch, to show that a stop left the file alone."""
    import bpy

    kinds = ("node_groups", "materials", "fonts", "texts", "libraries", "actions", "objects")
    names = {kind: sorted(item.name for item in getattr(bpy.data, kind)) for kind in kinds}
    names["digests"] = sorted(f"{text.name}: {text.get(DIGEST_KEY)}" for text in bpy.data.texts)
    return names


def _file_state(errors: list[str], where: str, *, old_allowed: bool = False, panel_copies: tuple = ()) -> None:
    """After an update: only stamped groups, no leftovers of the append, every built note with its digest.
    `panel_copies`: the numbered groups that belong to the file (control panels, modules next to one in use)."""
    import bpy

    for tree in bpy.data.node_groups:
        if tree.name.endswith(".old"):
            if not old_allowed:
                errors.append(f"{where}: old group left behind: {tree.name}")
        elif tree.type == "GEOMETRY" and tree.get(SOCKET_MAP_KEY) is not None and tree.get(VERSION_KEY) != __version__:
            errors.append(f"{where}: {tree.name} has version stamp {tree.get(VERSION_KEY)!r}")
    for kind in ("node_groups", "materials", "fonts") + (() if old_allowed else ("texts",)):
        copies = [item.name for item in getattr(bpy.data, kind) if COPY_NAME.search(item.name)]
        copies = [name for name in copies if name not in panel_copies]
        if copies:
            errors.append(f"{where}: copies left behind: {copies}")
    for text in bpy.data.texts:
        if not text.name.endswith(".old") and DIGEST_KEY in text and text[DIGEST_KEY] != _digest(text):
            errors.append(f"{where}: note {text.name!r} does not have the wording of its digest")
    if len(bpy.data.libraries):
        errors.append(f"{where}: library entries left behind: {[lib.filepath for lib in bpy.data.libraries]}")


def _digest(text) -> str:
    return hashlib.sha256(text.as_string().encode("utf-8")).hexdigest()


def _renamed_to(name: str, value):
    """What the update makes of a menu option that a version renamed (`update.RENAMED_OPTIONS`), else the value."""
    update, _rigs, _assets = _addon()
    short = name.split(": ", 1)[-1]  # panel keys read "node: input"
    renamed = update.RENAMED_OPTIONS.get(short, {}).get(value) if isinstance(value, str) else None
    return renamed[0] if renamed is not None else value


def _differences(before: dict, after: dict) -> list[str]:
    return [
        f"{name}: {before[name]!r} became {after[name]!r}"
        for name in before
        if _renamed_to(name, before[name]) != after.get(name)
    ]


def check_modifier(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A text with its values on the modifier (ET Text Mesh), next to a light rig. One bundled material carries
    a mark of the user, another one a new name: both stay in their places."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, modifier"
    _start(old, [registry.MAIN, LIGHT_RIG], strip=strip)
    own_material = bpy.data.materials.get("ET Front")
    if own_material is not None:
        own_material["mine"] = True  # the file's own material must survive the update
    renamed = bpy.data.materials.get("ET Side")
    if renamed is not None:
        renamed.name = "My Side"
    ob, mod = _text_object("text", bpy.data.node_groups[registry.MAIN])
    rig = bpy.data.objects.new("rig", None)
    bpy.context.scene.collection.objects.link(rig)
    rig_mod = rig.modifiers.new("Light Rig", "NODES")
    rig_mod.node_group = bpy.data.node_groups[LIGHT_RIG]
    done = _set(rigs, mod, VALUES)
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
    if report["lost"] or report["kept"] or report["copies"] or report["carried"] < len(before):
        errors.append(f"{where}: report {report}")
    if own_material is not None and not bpy.data.materials["ET Front"].get("mine"):
        errors.append(f"{where}: the file's own material ET Front was replaced")
    if renamed is not None and ("My Side" not in mesh_before[3] or mesh_after[3] != mesh_before[3]):
        errors.append(f"{where}: the text used the materials {mesh_before[3]}, now {mesh_after[3]}")
    if renamed is not None and "ET Side" in bpy.data.materials:
        errors.append(f"{where}: a new ET Side came in next to the renamed material")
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
        f"mesh {mesh_before[0]} -> {mesh_after[0]} vertices, materials {mesh_after[3]}, "
        f"{report['groups']} groups replaced"
    )


def check_panel(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A text on the control panel (Easy Text): the values sit on the panel's group nodes. The user has written
    into one of the panel's notes and picked a material of their own for the front."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, control panel"
    _start(old, [registry.PANEL], strip=strip)
    ob, mod = _text_object("text", bpy.data.node_groups[registry.PANEL])
    done = _set(rigs, mod, VALUES)
    brick = bpy.data.materials.new("Brick")
    rigs.panel_socket(mod.node_group, "Front Material").default_value = brick
    note = next((text for text in bpy.data.texts if text.name.startswith(f"{registry.PANEL} – ")), None)
    note_name = note.name if note is not None else None
    if note is not None:
        note.write(f"\n{WORDS}")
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
    if report["lost"] or report["kept"] or report["copies"] or report["carried"] < len(before):
        errors.append(f"{where}: report {report}")
    if "Brick" not in mesh_before[3] or mesh_after[3] != mesh_before[3] or brick.use_fake_user:
        errors.append(
            f"{where}: the text used the materials {mesh_before[3]}, now {mesh_after[3]}; "
            f"Brick kept by a fake user: {brick.use_fake_user}"
        )
    written = [text.name for text in bpy.data.texts if WORDS in text.as_string()]
    if note_name is not None and (len(written) != 1 or written[0] not in report["notes"]):
        errors.append(f"{where}: the words in {note_name!r} are now in {written}, report {report['notes']}")
    if note_name is not None and strip and report["notes"] != [f"{note_name}.old"]:
        errors.append(f"{where}: only the edited note should be kept, report {report['notes']}")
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
        f"mesh {mesh_before[0]} -> {mesh_after[0]} vertices, {report['groups']} groups replaced, "
        f"old notes kept as texts: {len(report['notes'])}"
    )


def _everything() -> dict:
    """What an update may change in the file's own data, to show that a step back left it as it was: the names,
    the values, paths, drivers and users, and the identity of the groups."""
    import bpy

    found = {
        "names": _names(),
        "groups": sorted((t.session_uid, t.name, t.use_fake_user) for t in bpy.data.node_groups),
    }
    found["materials"] = sorted((m.session_uid, m.name, m.use_fake_user) for m in bpy.data.materials)
    found["panels"] = {t.name: _panel_values(t) for t in bpy.data.node_groups if t.name.startswith(registry.PANEL)}
    found["paths"] = [
        (action.name, curve.data_path)
        for action in bpy.data.actions
        for layer in action.layers
        for strip in layer.strips
        for bag in strip.channelbags
        for curve in bag.fcurves
    ]
    for owner in [*bpy.data.objects, *bpy.data.node_groups]:
        data = owner.animation_data
        if data is not None:
            slot = data.action_slot and data.action_slot.handle
            strips = [(s.name, s.frame_start, s.frame_end) for track in data.nla_tracks for s in track.strips]
            found[f"animation of {owner.name}"] = (data.action and data.action.name, slot, strips)
        for driver in data.drivers if data is not None else ():
            targets = [t for variable in driver.driver.variables for t in variable.targets]
            read = [(t.id and t.id.session_uid, t.data_path) for t in targets]
            found.setdefault(f"drivers of {owner.name}", []).append((driver.data_path, driver.driver.expression, read))
    for ob in bpy.data.objects:
        for mod in ob.modifiers:
            slots = [getattr(mod.properties.inputs, i, None) for i in dict(mod.node_group[SOCKET_MAP_KEY]).values()]
            slots = [slot for slot in slots if hasattr(slot, "value")]  # a geometry or closure input has none
            what = "modifier" if mod == ob.modifiers[0] else f"modifier {mod.name!r}"
            found[f"{what} of {ob.name}"] = (
                mod.node_group.session_uid,
                [(_norm(s.value), getattr(s, "type", ""), getattr(s, "attribute_name", "")) for s in slots],
            )
    return found


def check_panel_copies(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A second text on its own copy of the control panel ("Easy Text.001") is updated with the original: own
    values, own material, own keys and drivers. Also when only the copy is left, and when an earlier update left
    the copy behind on ".old" groups. A failure while the copy is carried leaves the file as it was, and so do
    the cases that the original's functions do not carry exactly; what shares an action slot moves together."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, panel copies"
    copy_name = f"{registry.PANEL}.001"
    frames = ((1, 0.1), (20, 0.6))

    def build(*, shared: bool = False, mesh_text: bool = False):
        """(original text, text on the copy): with `shared` Margin X is keyed before the panel is copied, so that
        both trees use one action slot; else it is keyed on the copy only."""
        _start(old, [registry.PANEL, *([registry.MAIN] if mesh_text else [])], strip=strip)
        panel = bpy.data.node_groups[registry.PANEL]
        pair = _text_object("text", panel)
        _set(rigs, pair[1], VALUES)
        if shared:
            _keys(rigs.panel_socket(panel, "Margin X"), "default_value", frames)
        copy = panel.copy()
        on_copy = _text_object("on copy", copy)
        rigs.panel_socket(copy, "Depth").default_value = 0.4
        rigs.panel_socket(copy, "Size").default_value = 1.2
        rigs.panel_socket(copy, "Front Material").default_value = bpy.data.materials.new("Brick")
        if not shared:
            _keys(rigs.panel_socket(copy, "Margin X"), "default_value", frames)
        if copy.name != copy_name:
            errors.append(f"{where}: the copy is named {copy.name}")
        return pair, on_copy

    def margins(tree) -> list[float]:
        found = []
        for frame, _value in frames:
            bpy.context.scene.frame_set(frame)
            found.append(round(rigs.panel_socket(tree, "Margin X").default_value, 4))
        bpy.context.scene.frame_set(1)
        return found

    def compare(what: str, texts: tuple, *, second=None) -> dict | None:
        """Update, then every text of `texts` must read as before on its own tree of this version."""
        here = f"{where}, {what}"
        before = [(margins(mod.node_group), _panel_values(mod.node_group), _mesh(ob, mod)) for ob, mod in texts]
        try:
            report = update.update_file(paths.BLEND_FILE)
        except update.UpdateError as exc:
            errors.append(f"{here}: {exc}")
            return None
        trees = [mod.node_group for _ob, mod in texts]
        if len({tree.name for tree in trees}) != len(trees) or any(update.is_outdated(tree) for tree in trees):
            errors.append(f"{here}: the texts use {[(t.name, t.get(VERSION_KEY)) for t in trees]}")
        for (ob, mod), (keyed, values, mesh) in zip(texts, before, strict=True):
            tree = mod.node_group
            if margins(tree) != keyed:
                errors.append(f"{here}: Margin X of {ob.name!r} read {keyed}, after the update {margins(tree)}")
            errors.extend(f"{here}: {ob.name!r}: {line}" for line in _differences(values, _panel_values(tree)))
            mesh_after = _mesh(ob, mod)
            if mesh_after[0] == 0 or mesh_after[2] or mesh_after[3] != mesh[3] or (strip and mesh_after != mesh):
                errors.append(f"{here}: the mesh of {ob.name!r} was {mesh}, is {mesh_after}")
        if report.get("panel_copies") != [copy_name] or report["copies"] or report["lost"] or report["kept"]:
            errors.append(f"{here}: report {report}")
        _file_state(errors, here, panel_copies=(copy_name,))
        return report

    # (a) two texts, each with its own values; the copy has its own action
    original, on_copy = build()
    rigs.panel_socket(original[1].node_group, "Margin X").default_value = 0.33
    report = compare("two texts", (original, on_copy))
    read = [
        [round(rigs.panel_socket(mod.node_group, name).default_value, 4) for name in ("Depth", "Size")]
        for _ob, mod in (original, on_copy)
    ]
    keyed = [margins(mod.node_group) for _ob, mod in (original, on_copy)]
    if read != [[0.25, 1.7], [0.4, 1.2]] or keyed != [[0.33, 0.33], [0.1, 0.6]]:
        errors.append(f"{where}, two texts: Depth and Size {read}, Margin X at the two frames {keyed}")
    if report is not None:
        print(
            f"[update] {where}: {report['groups']} groups and {report.get('panel_copies')} replaced, "
            f"Depth and Size {read}, Margin X at frames 1 and 20 {keyed}"
        )

    # one action slot for both trees, a driver on a moved input of the copy, a follower that reads the copy
    original, on_copy = build(shared=True)
    copy = on_copy[1].node_group
    rigs.panel_socket(copy, "Stagger").driver_add("default_value").driver.expression = "frame / 10"
    follower = bpy.data.objects.new("follower", None)
    bpy.context.scene.collection.objects.link(follower)
    driver = follower.driver_add("location", 0).driver
    driver.expression = "v"
    variable = driver.variables.new()
    variable.name = "v"
    variable.targets[0].id_type = "NODETREE"
    variable.targets[0].id = copy
    variable.targets[0].data_path = rigs.panel_socket(copy, "Margin X").path_from_id("default_value")
    compare("a shared action", (original, on_copy))
    copy = on_copy[1].node_group
    target = follower.animation_data.drivers[0].driver.variables[0].targets[0]
    want = rigs.panel_socket(copy, "Margin X").path_from_id("default_value")
    if target.id != copy or target.data_path != want:
        errors.append(f"{where}, a shared action: the follower reads {target.id} {target.data_path}, not {want}")
    bpy.context.scene.frame_set(20)
    bpy.context.view_layer.update()
    driven = round(rigs.panel_socket(copy, "Stagger").default_value, 4)
    if driven != 2.0 or abs(follower.location.x - 0.6) > 1e-4:
        errors.append(f"{where}, a shared action: at frame 20 Stagger {driven}, the follower {follower.location.x}")

    # (b) only the copy is left: without the original's text, and without the original panel
    for what in ("the original's text deleted", "the original panel deleted"):
        original, on_copy = build()
        bpy.data.objects.remove(original[0])
        if what.startswith("the original panel"):
            bpy.data.node_groups.remove(bpy.data.node_groups[registry.PANEL])
        compare(what, (on_copy,))
        if (registry.PANEL in bpy.data.node_groups) == what.startswith("the original panel"):
            errors.append(f"{where}, {what}: node groups {_names()['node_groups']}")

    # an earlier update left the copy on .old groups, next to a panel of this version with its own action
    original, on_copy = build()
    bpy.data.objects.remove(original[0])
    bpy.data.node_groups.remove(bpy.data.node_groups[registry.PANEL])
    for tree in bpy.data.node_groups:
        if tree != on_copy[1].node_group:
            tree.name += ".old"
    known = _assets.known_ids()
    with bpy.data.libraries.load(str(paths.BLEND_FILE), link=False) as (_source, target):
        target.node_groups = [registry.PANEL]
    _assets.keep_own_data(known)
    for library in list(bpy.data.libraries):
        bpy.data.libraries.remove(library)
    current = _text_object("text", bpy.data.node_groups[registry.PANEL])
    uid, groups = current[1].node_group.session_uid, len(bpy.data.node_groups)
    compare("left behind by an earlier update", (current, on_copy))
    if current[1].node_group.session_uid != uid or len(bpy.data.node_groups) >= groups:
        errors.append(f"{where}, left behind by an earlier update: node groups {_names()['node_groups']}")

    # (c) every stop and every failure leaves the file as it was
    def unchanged(what: str, expected: str) -> None:
        before = _everything()
        try:
            update.update_file(paths.BLEND_FILE)
            errors.append(f"{where}, {what}: the update ran")
            return
        except update.UpdateError as exc:
            message = str(exc)
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            errors.append(f"{where}, {what}: raised {message}")
        if expected not in message:
            errors.append(f"{where}, {what}: the message does not name {expected!r}: {message}")
        after = _everything()
        changed = [key for key in before if after.get(key) != before[key]] + [key for key in after if key not in before]
        if changed:
            errors.append(f"{where}, {what}: stopped, but the file changed: {changed}")

    def fail_on_copy(tree, *_args) -> None:
        if tree.name == copy_name:
            raise ValueError("staged")

    stages = {  # function of update.py: when it fails (the arguments are those of the call)
        "_apply_panel": fail_on_copy,
        "_move_animation": lambda _source, tree, *_args: fail_on_copy(tree),
        "_leftovers": lambda copies: fail_on_copy(type("Copy", (), {"name": copy_name})) if copies else None,
    }
    for name, fail in stages.items():
        _original, on_copy = build(shared=True, mesh_text=True)
        mesh_ob, mesh_mod = _text_object("mesh text", bpy.data.node_groups[registry.MAIN])
        _set(rigs, mesh_mod, VALUES)
        _keys(rigs.input_slot(mesh_mod, "Stagger"), "value", ((1, 1.0), (20, 2.0)))
        rigs.input_slot(mesh_mod, "Size").attribute_name = "mine"
        bpy.data.materials["ET Side"].name = "My Side"
        mesh_before = _mesh(mesh_ob, mesh_mod)
        real = getattr(update, name, None)

        def staged(*args, _real=real, _fail=fail):
            _fail(*args)
            return _real(*args)

        setattr(update, name, staged)
        try:
            unchanged(f"{name} fails on the copy", "staged")
        finally:
            setattr(update, name, real)
        if _mesh(mesh_ob, mesh_mod) != mesh_before:
            errors.append(f"{where}, {name} fails on the copy: the mesh of another text changed")

    def strip_on_copy():
        _original, (_ob, mod) = build()
        data = mod.node_group.animation_data
        clip = data.nla_tracks.new().strips.new("clip", 1, data.action)
        data.action = None
        return data, clip

    _data, clip = strip_on_copy()
    clip.use_auto_blend = True
    unchanged("auto blend on a strip of the copy", "use_auto_blend")
    data, _clip = strip_on_copy()
    data.use_nla = False
    unchanged("NLA switched off on the copy", "use_nla")
    _original, (_ob, mod) = build()
    mod.node_group.animation_data.action_slot = None
    unchanged("an action without a slot on the copy", "action_slot")
    print(
        f"[update] {where}: only the copy left, left behind by an earlier update, a shared action; stops and failures"
    )


def check_copies_left(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """Copies of the control panel that the update leaves alone, and shared actions that must not stop it: a copy
    no object uses and panels of several versions on one action slot; a copy whose structure the user edited; a
    copy of this version and one of a newer version. What stays is the same tree with the same values, paths and
    mesh. Last a step back that cannot write one value: it says so and puts the rest back."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, copies left"
    copy_name = f"{registry.PANEL}.001"
    frames = ((1, 0.1), (20, 0.6))

    def keyed_text():
        _start(old, [registry.PANEL], strip=strip)
        panel = bpy.data.node_groups[registry.PANEL]
        text = _text_object("text", panel)
        _keys(rigs.panel_socket(panel, "Margin X"), "default_value", frames)
        return panel, text

    def append_panel():
        with bpy.data.libraries.load(str(paths.BLEND_FILE), link=False) as (_source, target):
            target.node_groups = [registry.PANEL]
        for library in list(bpy.data.libraries):
            bpy.data.libraries.remove(library)
        return target.node_groups[0]

    def readings(tree) -> list[dict]:
        found = []
        for frame, _value in frames:
            bpy.context.scene.frame_set(frame)
            found.append(_panel_values(tree))
        bpy.context.scene.frame_set(1)
        return found

    def curves(tree) -> list[str]:
        """The F-curve paths of every action the tree uses."""
        data = tree.animation_data
        if data is None:
            return []
        actions = [data.action, *(s.action for track in data.nla_tracks for s in track.strips)]
        return [
            curve.data_path
            for action in actions
            if action is not None
            for bag in action.layers[0].strips[0].channelbags
            for curve in bag.fcurves
        ]

    def run(what: str, *, moving: tuple = (), staying: tuple = ()) -> dict | None:
        """Update: the texts `moving` read as before on a tree of this version, the trees `staying` are untouched
        (with the mesh of their text when they have one)."""
        here = f"{where}, {what}"
        before = [(readings(mod.node_group), _mesh(ob, mod)) for ob, mod in moving]
        was = [(tree.session_uid, _panel_values(tree), curves(tree)) for tree, _text in staying]
        meshes = [_mesh(*text) if text else None for _tree, text in staying]
        try:
            report = update.update_file(paths.BLEND_FILE)
        except Exception as exc:
            errors.append(f"{here}: {type(exc).__name__}: {exc}")
            return None
        for (ob, mod), (values, mesh) in zip(moving, before, strict=True):
            if update.is_outdated(mod.node_group) or mod.node_group.name.endswith(".old"):
                errors.append(f"{here}: {ob.name!r} uses {mod.node_group.name}")
            for row, new_row in zip(values, readings(mod.node_group), strict=True):
                errors.extend(f"{here}: {ob.name!r}: {line}" for line in _differences(row, new_row))
            mesh_after = _mesh(ob, mod)
            if mesh_after[0] == 0 or mesh_after[2] or mesh_after[3] != mesh[3] or (strip and mesh_after != mesh):
                errors.append(f"{here}: the mesh of {ob.name!r} was {mesh}, is {mesh_after}")
        trees = {tree.session_uid: tree for tree in bpy.data.node_groups}
        for (_tree, text), (uid, values, paths_before), mesh in zip(staying, was, meshes, strict=True):
            tree = trees.get(uid)
            if tree is None or (_panel_values(tree), curves(tree)) != (values, paths_before):
                errors.append(
                    f"{here}: a tree that stays changed: {tree and (tree.name, curves(tree))}, {paths_before}"
                )
            if text and (text[1].node_group.session_uid != uid or _mesh(*text) != mesh):
                errors.append(f"{here}: the text of a tree that stays changed: {_mesh(*text)}, was {mesh}")
        return report

    def expect(what: str, report: dict | None, **wanted) -> None:
        for key, value in wanted.items():
            if report is not None and report.get(key) != value:
                errors.append(f"{where}, {what}: {key} is {report.get(key)}, not {value}")

    # a copy no object uses shares the action of the original
    panel, text = keyed_text()
    unused = panel.copy()
    what = "an unused copy on the shared action"
    expect(what, run(what, moving=(text,), staying=((unused, None),)), copies=[copy_name], panel_copies=[])

    # an earlier update moved the original and the shared action, and left the copies behind on .old groups
    for what, stamp in (("the original moved twice", "3.0.5"), ("the original is of this version", None)):
        panel, text = keyed_text()
        copy = panel.copy()
        on_copy = _text_object("on copy", copy)
        on_strip = _text_object("on strip", panel.copy())
        data = on_strip[1].node_group.animation_data
        data.nla_tracks.new().strips.new("clip", 1, data.action)
        data.action = None
        unused = panel.copy()
        action, slot = panel.animation_data.action, panel.animation_data.action_slot
        text[1].node_group = None
        bpy.data.node_groups.remove(panel)
        for tree in bpy.data.node_groups:
            if not tree.name.startswith(registry.PANEL):
                tree.name += ".old"
        known = _assets.known_ids()
        panel = text[1].node_group = append_panel()
        _assets.keep_own_data(known)
        data = panel.animation_data_create()
        data.action, data.action_slot = action, slot
        margin = rigs.panel_socket(panel, "Margin X").path_from_id("default_value")
        action.layers[0].strips[0].channelbags[0].fcurves[0].data_path = margin
        staying = [(unused, None)]
        if stamp is None:
            staying.append((panel, text))
        else:
            for tree in _assets.arrivals("node_groups", known):
                tree[VERSION_KEY] = stamp
        moving = (on_copy, on_strip) if stamp is None else (text, on_copy, on_strip)
        report = run(what, moving=moving, staying=tuple(staying))
        expect(what, report, panel_copies=[copy_name, f"{registry.PANEL}.002"], copies=[f"{registry.PANEL}.003"])
        read = [round(row["Mesh Generation: Margin X"], 4) for row in readings(text[1].node_group)]
        if read != [0.1, 0.6]:
            errors.append(f"{where}, {what}: Margin X of the original reads {read}")

    # a copy with changes of the user inside keeps its tree and its mesh
    def other_group(tree) -> None:
        own = tree.nodes["Mesh Generation"].node_tree.copy()  # the name only gets a number
        out = next(node for node in own.nodes if node.type == "GROUP_OUTPUT")
        sock = next(s for s in out.inputs if s.type == "GEOMETRY")
        merge, source = own.nodes.new("GeometryNodeMergeByDistance"), sock.links[0].from_socket
        merge.inputs["Distance"].default_value = 0.2
        own.links.new(source, merge.inputs[0])
        own.links.new(merge.outputs[0], sock)
        tree.nodes["Mesh Generation"].node_tree = own

    def own_node(tree) -> None:
        value = tree.nodes.new("ShaderNodeValue")
        value.outputs[0].default_value = 0.37
        tree.links.new(value.outputs[0], rigs.panel_socket(tree, "Depth"))

    edits = {
        "'Mesh Generation' uses": other_group,
        "'Text Lines' is muted": lambda tree: setattr(tree.nodes["Text Lines"], "mute", True),
        "link into 'Animation' removed": lambda tree: tree.links.remove(
            tree.nodes["Animation"].inputs["Mesh"].links[0]
        ),
        "node 'Value' added": own_node,
        "node 'final' removed": lambda tree: tree.nodes.remove(tree.nodes["final"]),
    }
    for what, edit in edits.items():
        panel, text = keyed_text()
        copy = panel.copy()
        on_copy = _text_object("on copy", copy)
        edit(copy)
        report = run(what, moving=(text,), staying=((copy, on_copy),))
        expect(what, report, panel_copies=[], lost=[])
        named = report.get("edited_copies", []) if report is not None else []
        if report is not None and (len(named) != 1 or what not in named[0] or copy_name not in report["copies"]):
            errors.append(f"{where}, {what}: edited_copies {named}, copies {report['copies']}")

    # a copy of this version, whatever is in it, and a copy of a newer version
    def auto_blend(tree) -> None:
        _keys(rigs.panel_socket(tree, "Margin X"), "default_value", frames)
        data = tree.animation_data
        data.nla_tracks.new().strips.new("clip", 1, data.action).use_auto_blend = True
        data.action = None

    for what, edit in (("plain", lambda _tree: None), ("own node", own_node), ("auto blend", auto_blend)):
        what = f"a copy of this version, {what}"
        _panel, text = keyed_text()
        current = append_panel()
        edit(current)
        report = run(what, moving=(text,), staying=((current, _text_object("current", current)),))
        expect(what, report, panel_copies=[], copies=[], edited_copies=[])
        if any(tree.users == 0 for tree in bpy.data.node_groups):
            errors.append(f"{where}, {what}: node groups without a user")
    panel, text = keyed_text()
    newer = panel.copy()
    newer[VERSION_KEY] = "99.0.0"
    report = run("a copy of a newer version", moving=(text,), staying=((newer, _text_object("newer", newer)),))
    expect("a copy of a newer version", report, panel_copies=[], copies=[copy_name])

    # a step back that cannot write one value (a driver gave the menu a number without an option)
    _start(old, [registry.PANEL, registry.MAIN], strip=strip)
    _text_object("text", bpy.data.node_groups[registry.PANEL])
    _ob, mod = _text_object("mesh text", bpy.data.node_groups[registry.MAIN])
    rigs.input_slot(mod, "Size").value = 1.7
    rigs.input_slot(mod, "Easing").driver_add("value").driver.expression = "99"
    bpy.context.scene.frame_set(3)
    bpy.context.view_layer.update()
    before, real = _everything(), update._move_animation

    def staged(*_args) -> None:
        raise ValueError("staged")

    update._move_animation = staged
    message = ""
    try:
        update.update_file(paths.BLEND_FILE)
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"
    finally:
        update._move_animation = real
    changed = [key for key, value in _everything().items() if before.get(key) != value]
    if "not fully restored: Easing of 'mesh text'" not in message or changed not in ([], ["modifier of mesh text"]):
        errors.append(f"{where}, a value that cannot be written back: {message}, changed {changed}")
    if round(rigs.input_slot(mod, "Size").value, 4) != 1.7:
        errors.append(f"{where}, a value that cannot be written back: Size is {rigs.input_slot(mod, 'Size').value}")
    print(
        f"[update] {where}: shared actions with an unused copy and with panels of two versions, {len(edits)} kinds of "
        f"edits, copies of this and of a newer version; {message}"
    )


def check_own_tree(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A node tree of the user that contains an Easy Text group keeps the old groups, complete and renamed. The
    tree has the name of the control panel: the name alone does not make it an Easy Text group."""
    import bpy

    update, _rigs, _assets = _addon()
    where = f"{label}, own node tree"
    _start(old, [registry.MAIN], strip=strip)
    own = bpy.data.node_groups.new(registry.PANEL, "GeometryNodeTree")
    own.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    own.interface.new_socket("Headline", in_out="INPUT", socket_type="NodeSocketString")
    node = own.nodes.new("GeometryNodeGroup")
    node.node_tree = bpy.data.node_groups[registry.MAIN]
    own_ob, own_mod = _text_object("mine", own)
    headline = next(item.identifier for item in own.interface.items_tree if item.name == "Headline")
    getattr(own_mod.properties.inputs, headline).value = "HELLO"
    _ob, mod = _text_object("text", bpy.data.node_groups[registry.MAIN])
    if update.built(own):
        errors.append(f"{where}: the user's tree counts as an Easy Text group")

    report = update.update_file(paths.BLEND_FILE)
    if bpy.data.node_groups.get(registry.PANEL) != own or own_mod.node_group != own or len(own.nodes) != 1:
        errors.append(f"{where}: the user's tree {registry.PANEL!r} was replaced")
    elif getattr(own_mod.properties.inputs, headline).value != "HELLO":
        errors.append(f"{where}: the value on the user's tree is gone")
    if node.node_tree is None or node.node_tree.name != registry.MAIN + ".old" or report["kept"] != [own.name]:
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
    print(
        f"[update] {where}: the text is updated, the user's {own.name!r} keeps {getattr(node.node_tree, 'name', None)}"
    )


def _rename_input(tree, old_name: str, new_name: str) -> None:
    """An input of an old group under a name the new version does not have (interface and socket map)."""
    item = next(
        i for i in tree.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT" and i.name == old_name
    )
    item.name = new_name
    mapping = dict(tree[SOCKET_MAP_KEY])
    mapping[new_name] = mapping.pop(old_name)
    tree[SOCKET_MAP_KEY] = mapping


def _meta_strip(ob, owner, strip) -> bool:
    """Wrap an NLA strip of `owner` (the object, or a node tree it uses) into a meta strip: only the NLA editor's
    operator builds one, so an area of the Layout screen is switched to it under a context override. False when
    the operator does not run headless."""
    import bpy

    screen = bpy.data.screens.get("Layout")
    if screen is None or not screen.areas:
        return False
    area = screen.areas[0]
    kind = area.type
    try:
        area.type = "NLA_EDITOR"
        region = next((r for r in area.regions if r.type == "WINDOW"), None)
        if ob.name in bpy.context.view_layer.objects:
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
        strip.select = True
        with bpy.context.temp_override(
            screen=screen,
            area=area,
            region=region,
            scene=bpy.context.scene,
            view_layer=bpy.context.view_layer,
            selected_nla_strips=[strip],
            active_object=ob,
            selected_objects=[ob],
        ):
            bpy.ops.nla.meta_add()
    except RuntimeError:
        return False
    finally:
        area.type = kind
    return any(s.type == "META" for track in owner.animation_data.nla_tracks for s in track.strips)


ANIMATION_FRAMES = (1, 10, 20)


def _keys(holder, attribute: str, values) -> None:
    for frame, value in values:
        setattr(holder, attribute, value)
        holder.keyframe_insert(attribute, frame=frame)


def _span(ob) -> list[float]:
    """Width and depth of the evaluated text (x and z extents), rounded."""
    import bpy

    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    mesh = geometry.mesh
    if not mesh or not len(mesh.vertices):
        return [0.0, 0.0]
    coords = [0.0] * (len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", coords)
    return [round(max(coords[a::3]) - min(coords[a::3]), 4) for a in (0, 2)]


def _readings(rigs, texts: dict, names: tuple, followers: dict) -> dict:
    """{what: values at ANIMATION_FRAMES}: the named inputs and the mesh span of every text, the followers' x."""
    import bpy

    found: dict[str, list] = {}
    for frame in ANIMATION_FRAMES:
        bpy.context.scene.frame_set(frame)
        for what, (ob, mod) in texts.items():
            values = [round(float(rigs.get_modifier_input(mod, name)), 4) for name in names] + _span(ob)
            found.setdefault(what, []).append(values)
        for what, follower in followers.items():
            found.setdefault(what, []).append([round(follower.location.x, 4)])
    return found


def _same_readings(where: str, before: dict, after: dict, errors: list[str]) -> None:
    for what, rows in before.items():
        for frame, row, new_row in zip(ANIMATION_FRAMES, rows, after.get(what, []), strict=True):
            if any(abs(a - b) > 1e-4 for a, b in zip(row, new_row, strict=True)):
                errors.append(f"{where}: {what} at frame {frame} read {row}, after the update {new_row}")


def _undo_back(where: str, errors: list[str], groups: list[str]) -> None:
    """One step of Undo after the update: the old groups are back under their names, no .old group is left."""
    import bpy

    if bpy.ops.ed.undo() != {"FINISHED"}:
        errors.append(f"{where}: Undo did not run")
        return
    for name in groups:
        tree = bpy.data.node_groups.get(name)
        if tree is None or tree.get(VERSION_KEY) == __version__:
            errors.append(f"{where}: after Undo, {name!r} is {tree and tree.get(VERSION_KEY)!r}")
    if any(tree.name.endswith(".old") for tree in bpy.data.node_groups):
        errors.append(f"{where}: after Undo, .old groups are left")


def check_animation(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """Keyframes and drivers on Easy Text inputs are carried over (order 2). Modifier texts: Size and Margin X
    keyed in the object's action, Stagger in an NLA strip, Margin X inside a meta strip, Stagger in an action
    without a user; a driver on Depth; two followers whose drivers read Margin X, by the modifier's name and by
    its index. A control-panel text: Size keyed on the panel, Margin X in an NLA strip of the panel (with a
    blend-in), Stagger in an action without a user, Depth driven, a follower that reads Margin X. The input
    values, the mesh and the followers read the same at three frames before and after; the paths of the actions
    without a user are rewritten; one step of Undo brings the old groups back. Margin X and Stagger are the
    inputs whose identifier and panel index moved between 3.0.4 and later versions; Size and Depth stayed."""
    import bpy

    update, rigs, _assets = _addon()
    names = ("Size", "Margin X", "Stagger", "Depth")
    keyed_inputs = {"keyed": ("Size", "Margin X"), "nla": ("Stagger",), "meta": ("Margin X",), "orphan": ("Stagger",)}

    def follower(name: str, source, data_path: str, id_type: str = "OBJECT"):
        empty = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(empty)
        driver = empty.driver_add("location", 0).driver
        driver.expression = "size"
        variable = driver.variables.new()
        variable.name = "size"
        variable.targets[0].id_type = id_type
        variable.targets[0].id = source
        variable.targets[0].data_path = data_path
        return empty

    def first_path(action) -> str:
        return action.layers[0].strips[0].channelbags[0].fcurves[0].data_path

    # --- modifier texts, all in one file
    where = f"{label}, animation, modifier"
    _start(old, [registry.MAIN], strip=strip)
    tree = bpy.data.node_groups[registry.MAIN]
    texts = {what: _text_object(what, tree) for what in keyed_inputs}
    for what, (_ob, mod) in texts.items():
        for name in keyed_inputs[what]:
            _keys(rigs.input_slot(mod, name), "value", ((1, 1.0), (20, 2.0)))
    keyed, keyed_mod = texts["keyed"]
    rigs.input_slot(keyed_mod, "Depth").driver_add("value").driver.expression = "frame / 100"
    for what in ("nla", "meta"):
        ob = texts[what][0]
        action = ob.animation_data.action
        clip = ob.animation_data.nla_tracks.new().strips.new("clip", 1, action)
        ob.animation_data.action = None
        if what == "meta" and not _meta_strip(ob, ob, clip):
            errors.append(f"{where}: no meta strip could be built headless")
    orphan_ob = texts["orphan"][0]
    orphan = orphan_ob.animation_data.action
    orphan.use_fake_user = True
    orphan_ob.animation_data_clear()
    orphan_path = first_path(orphan)
    margin_path = rigs.input_slot(keyed_mod, "Margin X").path_from_id("value")
    index_path = margin_path.replace(f'modifiers["{keyed_mod.name}"]', "modifiers[0]")
    if index_path == margin_path:
        errors.append(f"{where}: no index path could be made from {margin_path}")
    followers = {
        "follower by name": follower("by name", keyed, margin_path),
        "follower by index": follower("by index", keyed, index_path),
    }
    watched = {what: pair for what, pair in texts.items() if what != "orphan"}
    before = _readings(rigs, watched, names, followers)
    if before["keyed"][0] == before["keyed"][-1] or before["follower by name"][0] == before["follower by name"][-1]:
        errors.append(f"{where}: the texts do not animate before the update: {before}")
    bpy.ops.ed.undo_push(message="before the update")
    try:
        report = update.update_file(paths.BLEND_FILE)
    except update.UpdateError as exc:
        errors.append(f"{where}: {exc}")
        return
    bpy.ops.ed.undo_push(message="update")
    after = _readings(rigs, watched, names, followers)
    _same_readings(where, before, after, errors)
    expected = 8  # 5 keyed F-curves, the Depth driver, 2 follower targets
    if report["animated"] != expected:
        errors.append(f"{where}: {report['animated']} paths rewritten, expected {expected}")
    new_orphan_path = rigs.input_slot(texts["orphan"][1], "Stagger").path_from_id("value")
    if first_path(orphan) != new_orphan_path:
        errors.append(f"{where}: the action without a user reads {first_path(orphan)}, the input is {new_orphan_path}")
    strips = [s.type for s in texts["meta"][0].animation_data.nla_tracks[0].strips]
    if strips != ["META"]:
        errors.append(f"{where}: the meta strip became {strips}")
    _undo_back(where, errors, [registry.MAIN])
    keyed = bpy.data.objects["keyed"]
    back = _readings(rigs, {"keyed": (keyed, keyed.modifiers[0])}, names, {})
    _same_readings(f"{where}, after Undo", {"keyed": before["keyed"]}, back, errors)
    print(
        f"[update] {where}: Size, Margin X and Stagger keyed (action, NLA strip, meta strip, no user), Depth driven, "
        f"two followers: the same at frames {ANIMATION_FRAMES}, {report['animated']} paths rewritten "
        f"({orphan_path} -> {new_orphan_path}), Undo brings the old back"
    )

    # --- a control-panel text
    where = f"{label}, animation, control panel"
    _start(old, [registry.PANEL], strip=strip)
    panel = bpy.data.node_groups[registry.PANEL]
    ob, mod = _text_object("text", panel)
    # An input added in front of the animated ones, as a later version may do: every socket of the panel's
    # Mesh Generation node moves one index on, so the paths of the old file point one socket off in the new
    # tree. The update has to rewrite them by name (without the fix of order 22 the Depth driver kept its
    # index and drove Smooth Angle).
    old_mesh = bpy.data.node_groups[registry.MAIN.replace("ET Text Mesh", ".ET Mesh Generation")]
    depth_path = rigs.panel_socket(panel, "Depth").path_from_id("default_value")
    ahead = old_mesh.interface.new_socket("Moved Ahead", in_out="INPUT", socket_type="NodeSocketFloat")
    old_mesh.interface.move(ahead, 0)
    if rigs.panel_socket(panel, "Depth").path_from_id("default_value") == depth_path:
        errors.append(f"{where}: an input added in front did not move the panel's sockets ({depth_path})")
    _keys(rigs.panel_socket(panel, "Stagger"), "default_value", ((1, 1.0), (20, 3.0)))
    orphan = panel.animation_data.action
    orphan.use_fake_user = True
    panel.animation_data_clear()
    orphan_path = first_path(orphan)
    _keys(rigs.panel_socket(panel, "Margin X"), "default_value", ((1, 0.1), (20, 0.6)))
    data = panel.animation_data
    clip = data.nla_tracks.new().strips.new("clip", 1, data.action)
    clip.blend_in = 3.0
    clip.extrapolation = "HOLD"
    data.action = None
    _keys(rigs.panel_socket(panel, "Size"), "default_value", ((1, 1.0), (20, 2.0)))
    rigs.panel_socket(panel, "Depth").driver_add("default_value").driver.expression = "frame / 100"
    margin_path = rigs.panel_socket(panel, "Margin X").path_from_id("default_value")
    followers = {"follower": follower("follower", panel, margin_path, "NODETREE")}
    strip_props = (
        "frame_start",
        "frame_end",
        "blend_in",
        "blend_out",
        "extrapolation",
        "blend_type",
        "scale",
        "repeat",
    )
    strip_before = [getattr(clip, prop) for prop in strip_props]
    before = _readings(rigs, {"text": (ob, mod)}, names, followers)
    if before["text"][0] == before["text"][-1] or before["follower"][0] == before["follower"][-1]:
        errors.append(f"{where}: the text does not animate before the update: {before}")
    bpy.ops.ed.undo_push(message="before the update")
    try:
        report = update.update_file(paths.BLEND_FILE)
    except update.UpdateError as exc:
        errors.append(f"{where}: {exc}")
        return
    bpy.ops.ed.undo_push(message="update")
    fresh = bpy.data.node_groups[registry.PANEL]
    after = _readings(rigs, {"text": (ob, mod)}, names, followers)
    _same_readings(where, before, after, errors)
    expected = 5  # the Size and Margin X F-curves, the one without a user, the Depth driver, the follower
    if report["animated"] != expected:
        errors.append(f"{where}: {report['animated']} paths rewritten, expected {expected}")
    data = fresh.animation_data
    if data is None or data.action is None or len(data.nla_tracks) != 1 or len(data.drivers) != 1:
        errors.append(
            f"{where}: the new panel carries {data and (data.action, len(data.nla_tracks), len(data.drivers))}"
        )
    else:
        strip_after = [getattr(data.nla_tracks[0].strips[0], prop) for prop in strip_props]
        if strip_after != strip_before:
            errors.append(f"{where}: the NLA strip was {strip_before}, is {strip_after}")
    target = followers["follower"].animation_data.drivers[0].driver.variables[0].targets[0]
    if target.id != fresh:
        errors.append(f"{where}: the follower still reads {target.id}")
    new_orphan_path = rigs.panel_socket(fresh, "Stagger").path_from_id("default_value")
    if first_path(orphan) != new_orphan_path:
        errors.append(f"{where}: the action without a user reads {first_path(orphan)}, the input is {new_orphan_path}")
    moved = rigs.panel_socket(fresh, "Margin X").path_from_id("default_value")
    _undo_back(where, errors, [registry.PANEL])
    ob = bpy.data.objects["text"]
    back = _readings(rigs, {"text": (ob, ob.modifiers[0])}, names, {})
    _same_readings(f"{where}, after Undo", {"text": before["text"]}, back, errors)
    print(
        f"[update] {where}: Size keyed, Margin X in an NLA strip, Stagger in an action without a user, Depth driven, "
        f"a follower: the same at frames {ANIMATION_FRAMES}, {report['animated']} paths rewritten "
        f"(Margin X {margin_path} -> {moved}), Undo brings the old back"
    )


def check_stops(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """What the update cannot carry over stops it before anything changes; so does a file that is up to date."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, stops"

    def stopped(what: str, asset: pathlib.Path = paths.BLEND_FILE, *, names_in_message: tuple = ()) -> None:
        names = _names()
        try:
            update.update_file(asset)
        except update.UpdateError as exc:
            if _names() != names:
                errors.append(f"{where}: {what}: stopped, but the file changed")
            for name in names_in_message:
                if name not in str(exc):
                    errors.append(f"{where}: {what}: the message does not name {name!r}: {exc}")
            print(f"[update] {where}: {what}: {exc}")
        else:
            errors.append(f"{where}: {what}: the update ran")

    def text_on(group: str, asset: pathlib.Path = old, strip_stamp: bool = strip):
        _start(asset, [group], strip=strip_stamp)
        return _text_object("text", bpy.data.node_groups[group])

    # keyframes and drivers are carried since order 2 (check_animation); what stays a stop: an animated input whose
    # name the new version does not have, a meta strip on the control panel's animation
    _ob, mod = text_on(registry.MAIN)
    _rename_input(mod.node_group, "Size", "Width Scale")
    rigs.input_slot(mod, "Width Scale").keyframe_insert("value", frame=1)
    stopped("a keyframe on a modifier input whose name is gone", names_in_message=("Width Scale",))

    _ob, mod = text_on(registry.PANEL)
    _rename_input(next(n.node_tree for n in mod.node_group.nodes if n.name == "Text Settings"), "Size", "Width Scale")
    rigs.panel_socket(mod.node_group, "Width Scale").keyframe_insert("default_value", frame=1)
    stopped("a keyframe on the control panel's input whose name is gone", names_in_message=("Width Scale",))

    ob, mod = text_on(registry.PANEL)
    sock = rigs.panel_socket(mod.node_group, "Size")
    sock.keyframe_insert("default_value", frame=1)
    data = mod.node_group.animation_data
    strip_in_track = data.nla_tracks.new().strips.new("clip", 1, data.action)
    data.action = None
    if _meta_strip(ob, mod.node_group, strip_in_track):
        stopped("a meta strip on the control panel's animation", names_in_message=("meta",))
    else:
        print(f"[update] {where}: a meta strip on the control panel's animation: not built headless, case skipped")

    text_on(registry.MAIN)
    next(tree for tree in bpy.data.node_groups if tree.name.startswith("."))[VERSION_KEY] = "99.0.0"
    stopped("a group of a newer version")

    text_on(registry.MAIN)
    with tempfile.TemporaryDirectory() as folder:
        broken = pathlib.Path(folder) / "broken.blend"
        broken.write_bytes(paths.BLEND_FILE.read_bytes()[:4096])
        stopped("an asset file that cannot be read", broken)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    lookalike = bpy.data.node_groups.new(registry.MAIN, "GeometryNodeTree")
    _text_object("mine", lookalike)
    stopped("only a group of the user with an Easy Text name")

    text_on(registry.MAIN, paths.BLEND_FILE, False)
    stopped("groups of this version")


def check_picked_material(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """The user has removed the bundled front material and picked one of their own on the control panel. The
    other text must not get that material; the bundled one comes back with the new groups."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, picked material"
    _start(old, [registry.MAIN, registry.PANEL], strip=strip)
    front = bpy.data.materials.get("ET Front")
    if front is None:
        print(f"[update] {where}: skipped, this version has no ET Front")
        return
    bpy.data.materials.remove(front)
    panel_ob, panel_mod = _text_object("panel text", bpy.data.node_groups[registry.PANEL])
    plain_ob, plain_mod = _text_object("plain text", bpy.data.node_groups[registry.MAIN])
    brick = bpy.data.materials.new("Brick")
    rigs.panel_socket(panel_mod.node_group, "Front Material").default_value = brick
    before = _mesh(panel_ob, panel_mod)[3], _mesh(plain_ob, plain_mod)[3]

    report = update.update_file(paths.BLEND_FILE)
    after = _mesh(panel_ob, panel_mod)[3], _mesh(plain_ob, plain_mod)[3]
    if "Brick" not in before[0] or after[0] != before[0] or "Brick" in before[1] + after[1]:
        errors.append(f"{where}: materials of the two texts {before}, after the update {after}")
    if report["lost"] or brick.use_fake_user:
        errors.append(f"{where}: report {report['lost']}, Brick kept by a fake user: {brick.use_fake_user}")
    _file_state(errors, where)
    print(f"[update] {where}: panel text {after[0]}, the other text {after[1]}")


def _has_effect(where: str, old: pathlib.Path) -> bool:
    import bpy

    with bpy.data.libraries.load(str(old), link=False) as (source, _target):
        found = et_effects.NAME in source.node_groups
    if not found:
        print(f"[update] {where}: skipped, this version has no {et_effects.NAME}")
    return found


def _effect_text(old: pathlib.Path, *, strip: bool):
    """An empty file with a text that has an effect: (object, text modifier, effect modifier)."""
    import bpy

    _start(old, [registry.MAIN, et_effects.NAME], strip=strip)
    ob, mod = _text_object("text", bpy.data.node_groups[registry.MAIN])
    effect = ob.modifiers.new("Effect", "NODES")
    effect.node_group = bpy.data.node_groups[et_effects.NAME]
    return ob, mod, effect


def check_effect(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A text with an effect (ET Effect, a second modifier that also has inputs without a value: geometry and a
    closure), through the operator: it finishes, both modifiers are on the new groups with every value, a keyed
    and a driven input of the effect read as before, and the mesh is there. The modules inside the effect keep
    their plain names, also after a second update in the same session."""
    import bpy

    update, rigs, _assets = _addon()
    operator = importlib.import_module("easy_text.ops").EASYTEXT_OT_update_groups
    where = f"{label}, effect"
    if not _has_effect(where, old):
        return
    ob, mod, effect = _effect_text(old, strip=strip)
    origin = bpy.data.objects.new("origin", None)
    bpy.context.scene.collection.objects.link(origin)
    _set(rigs, mod, VALUES)
    plain = _mesh(ob, mod)[0]
    wanted = {**EFFECT_VALUES, "Origin": origin}
    done = _set(rigs, effect, wanted)
    if done != len(wanted) or _mesh(ob, effect)[0] <= plain:
        errors.append(f"{where}: {done} of {len(wanted)} values set, the effect adds nothing to {plain} vertices")
    _keys(rigs.input_slot(effect, "Strength"), "value", ((1, 0.4), (20, 0.9)))
    rigs.input_slot(effect, "Scale").driver_add("value").driver.expression = "0.05 + frame / 1000"
    moving, texts = ("Strength", "Scale"), {"effect": (ob, effect)}
    readings = _readings(rigs, texts, moving, {})
    before, mesh_before = [_modifier_values(m) for m in (mod, effect)], _mesh(ob, effect)

    bpy.utils.register_class(operator)
    try:
        result = bpy.ops.easytext.update_groups()
    except RuntimeError as exc:  # what the operator reports as an error
        errors.append(f"{where}: {str(exc).strip()}")
        return
    finally:
        bpy.utils.unregister_class(operator)
    if result != {"FINISHED"}:
        errors.append(f"{where}: the operator gave {result}")
    for used, name, values in zip((mod, effect), (registry.MAIN, et_effects.NAME), before, strict=True):
        if used.node_group.name != name or used.node_group.get(VERSION_KEY) != __version__:
            errors.append(f"{where}: {used.name} uses {used.node_group.name}")
        errors += [f"{where}: {used.name}: {line}" for line in _differences(values, _modifier_values(used))]
    mesh_after = _mesh(ob, effect)
    if mesh_after[0] == 0 or mesh_after[2] or (strip and mesh_after != mesh_before):
        errors.append(f"{where}: mesh {mesh_before} became {mesh_after}")
    after = _readings(rigs, texts, moving, {})
    if not strip:  # another version may build another mesh: compare the two inputs alone
        readings, after = ({what: [row[:2] for row in rows] for what, rows in r.items()} for r in (readings, after))
    _same_readings(where, readings, after, errors)
    _modules_once(errors, where)
    _file_state(errors, where)
    _strip_stamps()
    update.update_file(paths.BLEND_FILE)
    if _mesh(ob, effect) != mesh_after:
        errors.append(f"{where}: the second update made mesh {mesh_after} {_mesh(ob, effect)}")
    _modules_once(errors, f"{where}, second update")
    _file_state(errors, f"{where}, second update")
    print(
        f"[update] {where}: {result}, {len(before[0])} + {len(before[1])} inputs kept by name, "
        f"Strength keyed and Scale driven as before, mesh {mesh_before[0]} -> {mesh_after[0]} vertices"
    )


def _modules_once(errors: list[str], where: str) -> None:
    """Every module of ET Effect is in the file once, under its plain name."""
    import bpy

    modules = sorted(et_effects.OPERATORS.values())
    found = sorted(tree.name for tree in bpy.data.node_groups if COPY_NAME.sub("", tree.name) in modules)
    if found != modules:
        errors.append(f"{where}: the modules are {found}, expected {modules}")


def _whole(tree) -> tuple:
    """All of a group that an update could change: nodes, the ends of every link, the values of unlinked inputs."""
    nodes = sorted((node.name, node.bl_idname) for node in tree.nodes)
    links = sorted(
        (li.from_node.name, li.from_socket.identifier, li.to_node.name, li.to_socket.identifier) for li in tree.links
    )
    values = {
        (node.name, index): _norm(sock.default_value)
        for node in tree.nodes
        for index, sock in enumerate(node.inputs)
        if not sock.is_linked and hasattr(sock, "default_value")
    }
    return tree.name, tree.use_fake_user, nodes, links, values


def _inside(effect) -> dict:
    """{plain name: group} of the modules the effect's group stands on."""
    trees = [node.node_tree for node in effect.node_group.nodes if node.type == "GROUP" and node.node_tree is not None]
    return {name: tree for tree in trees if (name := COPY_NAME.sub("", tree.name)) in et_effects.OPERATORS.values()}


def check_module_in_use(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A node tree of the user uses the module FN Deform, and FN Displace has a fake user: both stay as they are,
    under their names. The effect stands on the new modules and works, after one update and after a second one."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, module in use"
    if not _has_effect(where, old):
        return
    ob, mod, effect = _effect_text(old, strip=strip)
    used, faked = (bpy.data.node_groups[et_effects.OPERATORS[name]] for name in ("Deform", "Displace"))
    own = bpy.data.node_groups.new("My tree", "GeometryNodeTree")
    own.use_fake_user = True
    node = own.nodes.new("GeometryNodeGroup")
    node.node_tree = used
    used_uid = used.session_uid
    faked.use_fake_user = True
    _set(rigs, mod, {"Text": "Update", "Line 1": "Update"})
    _set(rigs, effect, {"Effect": "Deform", "Strength": 0.8})
    mesh_before = _mesh(ob, effect)
    kept = {tree.session_uid: _whole(tree) for tree in (used, faked)}

    for run in ("first update", "second update"):
        here = f"{where}, {run}"
        report = update.update_file(paths.BLEND_FILE)
        now = {tree.session_uid: _whole(tree) for tree in bpy.data.node_groups if tree.session_uid in kept}
        errors += [f"{here}: the module in use {was[0]} changed" for uid, was in kept.items() if now.get(uid) != was]
        if node.node_tree is None or node.node_tree.session_uid != used_uid:
            errors.append(f"{here}: the user's tree uses {node.node_tree}")
        # the second update replaces the effect's new modules: the one in the user's tree is no longer among them
        expected = [own.name] if run == "first update" else []
        if report["kept"] != expected:
            errors.append(f"{here}: report {report['kept']}, expected {expected}")
        inside = _inside(effect)
        if len(inside) != len(et_effects.OPERATORS) or any(tree.session_uid in kept for tree in inside.values()):
            errors.append(f"{here}: the effect uses {sorted(tree.name for tree in inside.values())}")
        numbered = {name: tree.name for name, tree in inside.items() if tree.name != name}
        if sorted(numbered) != sorted(was[0] for was in kept.values()):
            errors.append(f"{here}: numbered modules {numbered}, expected one next to each module in use")
        mesh_after = _mesh(ob, effect)
        if mesh_after[0] == 0 or mesh_after[2] or (strip and mesh_after != mesh_before):
            errors.append(f"{here}: mesh {mesh_before} became {mesh_after}")
        _file_state(errors, here, panel_copies=tuple(numbered.values()))
        _strip_stamps()
    print(
        f"[update] {where}: {own.name!r} keeps {node.node_tree.name}, the fake user keeps {faked.name}, the effect "
        f"uses {', '.join(numbered.values())}, mesh {mesh_before[0]} -> {mesh_after[0]} vertices, after two updates"
    )


def check_module_names(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """Groups of the user that only have the name of a module, plain or with a number, and that nothing uses: the
    update does not touch them. The effect's own old module goes, whatever its name."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, module names"
    if not _has_effect(where, old):
        return
    ob, _mod, effect = _effect_text(old, strip=strip)
    _set(rigs, effect, {"Effect": "Deform", "Strength": 0.8})
    module = bpy.data.node_groups["FN Deform"]
    module.name = "FN Deform.005"
    module_uid = module.session_uid
    mine = {}
    for name in ("FN Deform", "FN Scatter.007"):
        tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
        tree.use_fake_user = False
        tree.nodes.new("GeometryNodeTransform").inputs["Scale"].default_value = (2.0, 3.0, 4.0)
        mine[name] = (tree.session_uid, _whole(tree))
    update.update_file(paths.BLEND_FILE)
    for name, (uid, was) in mine.items():
        tree = bpy.data.node_groups.get(name)
        if tree is None or tree.session_uid != uid or _whole(tree) != was:
            errors.append(f"{where}: the user's own group {name!r} was touched: {tree and len(tree.nodes)} nodes")
    inside = _inside(effect)
    uids = {tree.session_uid for tree in bpy.data.node_groups}
    if module_uid in uids or inside["FN Scatter"].name != "FN Scatter" or inside["FN Displace"].name != "FN Displace":
        errors.append(f"{where}: node groups {_names()['node_groups']}")
    mesh = _mesh(ob, effect)
    if mesh[0] == 0 or mesh[2]:
        errors.append(f"{where}: mesh {mesh}")
    _file_state(errors, where, panel_copies=("FN Scatter.007", inside["FN Deform"].name))
    print(f"[update] {where}: {sorted(mine)} of the user stay, the effect uses {inside['FN Deform'].name}")


def check_module_stops(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """Animation inside a module stops the update. A failure between the two renames of a module, and one right
    after the last rename, leave the file as it was, a pinned node editor included; without the failure that
    editor shows the new module."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, module stops"
    if not _has_effect(where, old):
        return

    def state() -> dict:
        groups = {t.session_uid: (t.users, _whole(t)) for t in bpy.data.node_groups}
        return {**_everything(), "whole groups": groups}

    def stopped(what: str, expected: tuple) -> None:
        before = state()
        try:
            update.update_file(paths.BLEND_FILE)
            errors.append(f"{where}, {what}: the update ran")
            return
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
        if not message.startswith("UpdateError: ") or any(text not in message for text in expected):
            errors.append(f"{where}, {what}: {message}, expected {expected}")
        after = state()
        changed = [key for key in before.keys() | after.keys() if before.get(key) != after.get(key)]
        if changed:
            errors.append(f"{where}, {what}: stopped, but the file changed: {changed}")
        print(f"[update] {where}, {what}: {message}")

    def value_input(tree):
        return next(s for n in tree.nodes for s in n.inputs if s.type == "VALUE" and not s.is_linked and s.enabled)

    for what, animate in (
        ("a keyframe", lambda sock: sock.keyframe_insert("default_value", frame=1)),
        ("a driver", lambda sock: sock.driver_add("default_value")),
    ):
        _effect_text(old, strip=strip)
        animate(value_input(bpy.data.node_groups["FN Deform"]))
        stopped(f"{what} inside a module", ("animation inside", "'FN Deform'"))

    def pinned_editor():
        """A node editor pinned on FN Deform, or None without a window (the bpy module)."""
        windows = bpy.context.window_manager.windows
        if not len(windows):
            return None
        area = windows[0].screen.areas[0]
        area.ui_type = "GeometryNodeTree"
        space = area.spaces.active
        space.pin = True
        space.node_tree = bpy.data.node_groups["FN Deform"]
        return space

    real = update._StepBack.set
    last = 2 * len(et_effects.OPERATORS)
    for rename in (1, last):  # the old module steps aside, the new one takes its name: two renames each
        _effect_text(old, strip=strip)
        space = pinned_editor()
        count = 0

        def staged(self, holder, attribute: str, value, _rename=rename) -> None:
            nonlocal count
            real(self, holder, attribute, value)
            count += attribute == "name"
            if count == _rename:
                raise ValueError("staged")

        update._StepBack.set = staged
        try:
            stopped(f"a failure after rename {rename} of {last}", ("staged",))
        finally:
            update._StepBack.set = real
        if space is not None and space.node_tree != bpy.data.node_groups["FN Deform"]:
            errors.append(f"{where}, rename {rename}: after the step back the editor shows {space.node_tree}")
    update.update_file(paths.BLEND_FILE)
    _modules_once(errors, where)
    if space is None:
        print(f"[update] {where}: no window here, the pinned node editor is not checked")
    elif space.node_tree != bpy.data.node_groups["FN Deform"]:
        errors.append(f"{where}: the pinned editor shows {space.node_tree}, not the new module")


def check_attribute_mode(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """An input that reads an attribute still does after the update, under its name, when its identifier moved; the
    input that has the identifier now keeps its value. Two inputs of the old group trade their names for that."""
    update, rigs, _assets = _addon()
    where = f"{label}, attribute mode"
    if not _has_effect(where, old):
        return
    _ob, mod, effect = _effect_text(old, strip=strip)
    pairs = ((mod, "Size", "Depth"), (effect, "Strength", "Scale"))
    for used, name, other in pairs:
        for was, now in ((name, "traded"), (other, name), ("traded", other)):
            _rename_input(used.node_group, was, now)
        slot = rigs.input_slot(used, name)
        slot.type, slot.attribute_name = "ATTRIBUTE", "mine"
    moved = {name: rigs.input_slot(used, name).path_from_id() for used, name, _other in pairs}
    report = update.update_file(paths.BLEND_FILE)
    for used, name, other in pairs:
        slot, other_slot = (rigs.input_slot(used, input_name) for input_name in (name, other))
        found = (slot.type, slot.attribute_name, other_slot.type, other_slot.attribute_name)
        if found != ("ATTRIBUTE", "mine", "VALUE", "") or slot.path_from_id() == moved[name]:
            errors.append(f"{where}: {name} and {other} of {used.name!r} read {found}, {slot.path_from_id()}")
    if report["lost"]:
        errors.append(f"{where}: lost {report['lost']}")
    print(f"[update] {where}: Size of the text and Strength of the effect read the attribute 'mine' as before")


def check_create(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A new text in a file with older groups: the add-on does not mix versions. After the update the new text
    shares the groups of the file, without copies."""
    import bpy

    update, _rigs, assets = _addon()
    where = f"{label}, new text"
    _start(old, [registry.MAIN], strip=strip)
    _text_object("text", bpy.data.node_groups[registry.MAIN])
    names = _names()
    try:
        assets.ensure_group(registry.PANEL)
        errors.append(f"{where}: the control panel of this version came in on top of the older groups")
    except assets.OtherVersion as exc:
        if _names() != names:
            errors.append(f"{where}: refused, but the file changed")
        print(f"[update] {where}: {exc}")

    update.update_file(paths.BLEND_FILE)
    groups = len(bpy.data.node_groups)
    panel = assets.ensure_group(registry.PANEL)
    ob, mod = _text_object("panel text", panel)
    mesh = _mesh(ob, mod)
    if mesh[0] == 0 or mesh[2]:
        errors.append(f"{where}: the new text on the control panel gives {mesh}")
    if len(bpy.data.node_groups) != groups + 1:
        errors.append(f"{where}: {groups} groups became {len(bpy.data.node_groups)}, expected one more (the panel)")
    _file_state(errors, where)
    print(f"[update] {where}: after the update the control panel shares the file's {groups} groups, {mesh[0]} vertices")


def _way(ob) -> tuple[float, list[float]]:
    """(length of the way, where the text is on it at each of MOTION_FRAMES): 1 = at its start, 0 = in place.
    Measured on the evaluated mesh as the mean of its vertices, along the way the text has at the first frame."""
    import bpy

    def centre() -> list[float]:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
        geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
        count = len(geometry.mesh.vertices) if geometry.mesh else 0
        if not count:
            raise ValueError("the text has no mesh")
        coords = [0.0] * (count * 3)
        geometry.mesh.vertices.foreach_get("co", coords)
        return [sum(coords[axis::3]) / count for axis in range(3)]

    scene = bpy.context.scene
    scene.frame_set(MOTION_REST)
    rest = centre()
    scene.frame_set(MOTION_FRAMES[0])
    way = [a - b for a, b in zip(centre(), rest, strict=True)]
    length = sum(x * x for x in way)
    if length < 1e-12:
        raise ValueError("the text does not move")
    found = []
    for frame in MOTION_FRAMES:
        scene.frame_set(frame)
        found.append(sum((a - b) * w for a, b, w in zip(centre(), rest, way, strict=True)) / length)
    return length**0.5, found


def _same_motion(where: str, option: str, before, after, errors: list[str]) -> float:
    """Compares two results of `_way`; returns the largest difference in parts of the way."""
    worst, frame = max((abs(a - b), frame) for a, b, frame in zip(after[1], before[1], MOTION_FRAMES, strict=True))
    if abs(after[0] - before[0]) > MOTION_TOLERANCE * before[0]:
        errors.append(f"{where}: {option}: the way was {before[0]:.4f} long, after the update {after[0]:.4f}")
    if worst > MOTION_TOLERANCE:
        index = MOTION_FRAMES.index(frame)
        errors.append(
            f"{where}: {option}: the text moves differently after the update, by {worst:.4f} of the way at "
            f"frame {frame} (before {before[1][index]:.4f}, after {after[1][index]:.4f})"
        )
    return worst


def check_motion(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """An animated text moves after the update as it did before, under every Easing option the old version has.
    The motion is measured on the mesh at a row of frames; the values alone cannot show a renamed option that
    is another curve."""
    import bpy

    update, rigs, _assets = _addon()
    where = f"{label}, motion"

    def options_of(mod) -> list[dict]:
        try:
            rigs.set_modifier_input(mod, "Easing", OLD_EASINGS[1])
        except TypeError:  # no such option: this version has the families
            return list(NEW_EASINGS)
        return [{"Easing": option} for option in OLD_EASINGS]

    def text(name: str, tree, options: dict):
        ob, mod = _text_object(name, tree)
        _set(rigs, mod, MOTION)
        for input_name, value in options.items():
            rigs.set_modifier_input(mod, input_name, value)
        return ob

    worst = 0.0
    # on the modifier: one text per option, all in one file
    _start(old, [registry.MAIN], strip=strip)
    tree = bpy.data.node_groups[registry.MAIN]
    probe, probe_mod = _text_object("probe", tree)
    cases = options_of(probe_mod)
    bpy.data.objects.remove(probe)
    texts = [(" + ".join(case.values()), text(f"text {index}", tree, case)) for index, case in enumerate(cases)]
    try:
        before = [_way(ob) for _option, ob in texts]
        update.update_file(paths.BLEND_FILE)
        for (option, ob), was in zip(texts, before, strict=True):
            worst = max(worst, _same_motion(f"{where}, modifier", option, was, _way(ob), errors))
    except (ValueError, update.UpdateError) as exc:
        errors.append(f"{where}, modifier: {exc}")
    # on the control panel: its values sit in the tree, so one file per option
    for case in cases:
        option = " + ".join(case.values())
        _start(old, [registry.PANEL], strip=strip)
        ob = text("text", bpy.data.node_groups[registry.PANEL], case)
        try:
            was = _way(ob)
            update.update_file(paths.BLEND_FILE)
            worst = max(worst, _same_motion(f"{where}, control panel", option, was, _way(ob), errors))
        except (ValueError, update.UpdateError) as exc:
            errors.append(f"{where}, control panel: {option}: {exc}")
    print(
        f"[update] {where}: {len(cases)} easing options ({', '.join(' + '.join(case.values()) for case in cases)}) "
        f"on the modifier and on the control panel, largest difference {worst:.5f} of the way"
    )


def _durations(mod) -> dict[str, tuple]:
    """{"animation" and "number": (owner, property)} of the two durations of a text, found by their places: up to
    3.0.30 both are named Duration, and on the modifier a name finds only the animation's."""
    if mod.node_group.name == registry.PANEL:
        nodes = mod.node_group.nodes
        number = next(sock for sock in nodes["Text Settings"].inputs if sock.name in ("Duration", "Number Duration"))
        return {
            "animation": (nodes["Animation"].inputs["Duration"], "default_value"),
            "number": (number, "default_value"),
        }
    return {
        "number" if item.parent.name == "Number" else "animation": (
            getattr(mod.properties.inputs, item.identifier),
            "value",
        )
        for item in mod.node_group.interface.items_tree
        if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.name in ("Duration", "Number Duration")
    }


def check_number(label: str, old: pathlib.Path, *, strip: bool, errors: list[str]) -> None:
    """A Number text counts after the update as it did before. Up to 3.0.30 a text on the modifier ran over the
    Duration of the animation, and its own did nothing: Number Duration takes that value, its keyframes and its
    driver, also where Source itself is keyed; keyframes on the one that did nothing stop the update. A text with
    Source Text keeps both, and so does the control panel, where each of the two always had its own effect."""
    import bpy

    update, rigs, _assets = _addon()
    frames = (6, 21, 50)
    counts = {"Source": "Number", "From": 0.0, "To": 100.0, "Start Frame": 1}

    def shown(ob, mod) -> list:
        found = []
        for frame in frames:
            bpy.context.scene.frame_set(frame)
            found.append((_mesh(ob, mod)[0], _span(ob)))
        return found

    def make(name: str, tree, values: dict):
        ob, mod = _text_object(name, tree)
        _set(rigs, mod, values)
        for what, value in (("number", 10), ("animation", 40)):
            setattr(*_durations(mod)[what], value)
        return ob, mod

    def read(mod) -> tuple:
        return tuple(getattr(*_durations(mod)[what]) for what in ("number", "animation"))

    def curves(ob) -> list[str]:
        """The paths of an object's F-curves and drivers."""
        data = ob.animation_data
        bags = data.action.layers[0].strips[0].channelbags if data and data.action else ()
        return [c.data_path for bag in bags for c in bag.fcurves] + [
            d.data_path for d in (data.drivers if data else ())
        ]

    # --- texts on the modifier, all in one file
    where = f"{label}, number, modifier"
    _start(old, [registry.MAIN], strip=strip)
    tree = bpy.data.node_groups[registry.MAIN]
    if "Source" not in tree[SOCKET_MAP_KEY]:
        print(f"[update] {where}: this version has no Number text")
        return
    crossed = "Number Duration" not in tree[SOCKET_MAP_KEY]  # the animation's Duration runs the number
    texts = {name: make(name, tree, counts) for name in ("counter", "keyed", "driven", "switched")}
    texts |= {name: make(name, tree, {**counts, "Source": "Text"}) for name in ("typed", "typed, keyed")}
    runs = "animation" if crossed else "number"  # what runs the number in the old file
    _keys(*_durations(texts["keyed"][1])[runs], ((1, 20), (30, 60)))
    owner, attribute = _durations(texts["driven"][1])[runs]
    owner.driver_add(attribute).driver.expression = "30 + frame / 2"
    _keys(rigs.input_slot(texts["switched"][1], "Source"), "value", ((1, "Number"), (50, "Text")))
    _keys(*_durations(texts["typed, keyed"][1])["number"], ((1, 20), (30, 60)))
    before = {name: shown(*text) for name, text in texts.items()}
    bpy.context.scene.frame_set(1)
    if len({str(row) for row in before["counter"]}) < 2 or before["counter"] == before["keyed"]:
        errors.append(f"{where}: the texts do not count before the update: {before}")
    paths_before = {name: curves(ob) for name, (ob, _mod) in texts.items()}

    if crossed:  # keyframes that never did anything must not start to run the number
        ob, mod = make("dead keys", tree, counts)
        _keys(*_durations(mod)["number"], ((1, 20), (30, 60)))
        names = _names()
        try:
            update.update_file(paths.BLEND_FILE)
            errors.append(f"{where}: keyframes on the Duration without effect did not stop the update")
            return
        except update.UpdateError as exc:
            if "dead keys" not in str(exc) or _names() != names:
                errors.append(f"{where}: stopped with {exc}, the file changed: {_names() != names}")
        action = ob.animation_data.action
        bpy.data.objects.remove(ob)
        bpy.data.actions.remove(action)
    show_new = update._show_new  # a failure after the curves are in: the step back takes them out

    def fail(*_args):
        raise RuntimeError("stopped by the check")

    update._show_new = fail
    try:
        update.update_file(paths.BLEND_FILE)
        errors.append(f"{where}: the update did not stop")
    except update.UpdateError:
        pass
    finally:
        update._show_new = show_new
    if {name: curves(ob) for name, (ob, _mod) in texts.items()} != paths_before or read(texts["counter"][1]) != (
        10,
        40,
    ):
        errors.append(f"{where}: the step back left other curves or values")

    try:
        report = update.update_file(paths.BLEND_FILE)
    except update.UpdateError as exc:
        errors.append(f"{where}: {exc}")
        return
    for name, text in texts.items():
        after = shown(*text)
        if after != before[name]:
            errors.append(f"{where}: {name} shows {after} at frames {frames}, before the update {before[name]}")
    bpy.context.scene.frame_set(1)
    want = {"counter": (40 if crossed else 10, 40), "switched": (40 if crossed else 10, 40), "typed": (10, 40)}
    found = {name: read(texts[name][1]) for name in want}
    if found != want or report["lost"]:
        errors.append(f"{where}: Number Duration and Duration are {found}, expected {want}; lost {report['lost']}")
    for name, whats in (("keyed", {"number", runs}), ("driven", {"number", runs}), ("typed, keyed", {"number"})):
        ob, mod = texts[name]
        slots = _durations(mod)
        expected = sorted(slots[what][0].path_from_id("value") for what in whats)
        if sorted(curves(ob)) != expected:
            errors.append(f"{where}: {name} animates {curves(ob)}, expected {expected}")
    print(
        f"[update] {where}: six texts the same at frames {frames}; 10 and 40 became Number Duration, Duration "
        f"{found['counter']} on a Number text and {found['typed']} on a typed one; keyframes, driver, keyed Source"
    )

    # --- a control-panel text: each duration had its own effect
    where = f"{label}, number, control panel"
    for source in ("Number", "Text"):
        _start(old, [registry.PANEL], strip=strip)
        ob, mod = make("text", bpy.data.node_groups[registry.PANEL], {**counts, "Source": source})
        was = shown(ob, mod)
        setattr(*_durations(mod)["animation"], 41)  # the evidence for the rule: this does not touch the number
        if shown(ob, mod) != was:
            errors.append(f"{where}: the animation's Duration changes the text before the update")
        setattr(*_durations(mod)["animation"], 40)
        report = update.update_file(paths.BLEND_FILE)
        if shown(ob, mod) != was or read(mod) != (10, 40) or report["lost"]:
            errors.append(
                f"{where}: Source {source}: {shown(ob, mod)} with Number Duration, Duration {read(mod)}, "
                f"before the update {was} with (10, 40); lost {report['lost']}"
            )
        print(f"[update] {where}: Source {source}: the same at frames {frames}, Number Duration, Duration {read(mod)}")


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
        for check in (
            check_modifier,
            check_panel,
            check_panel_copies,
            check_copies_left,
            check_own_tree,
            check_animation,
            check_stops,
            check_picked_material,
            check_effect,
            check_module_in_use,
            check_module_names,
            check_module_stops,
            check_attribute_mode,
            check_create,
            check_motion,
            check_number,
        ):
            check(label, path, strip=strip, errors=errors)
    if errors:
        print("[update] FAILED:\n  " + "\n  ".join(errors))
        return 1
    print(f"[update] OK ({len(sources)} old version(s), target {__version__})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
