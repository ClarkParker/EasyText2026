"""Bring the Easy Text node groups of the open file to the version of the installed add-on.

A file keeps the node groups it was made with. `update_file` replaces them with the groups of the bundled asset
file and keeps what the user has set:

- A text on ET Text Mesh has its values on the modifier. They are carried over by input name, because the socket
  identifiers move whenever a version adds an input (a plain swap of the group would shuffle the values).
- A text on the Easy Text control panel has its values on the panel's group nodes. They are carried over by node
  name and input name.
- The file's own materials, fonts and note texts stay; copies that come in with the new groups are mapped onto
  them.

Everything that can stop the update is checked before the first change: `UpdateError` means the file is as it
was. Limits, each a stop or a report, never a silent loss:

- Keyframes or drivers on Easy Text inputs are not carried over yet: the update does not start.
- A node tree of the user that contains Easy Text groups keeps the old groups, renamed with the suffix ".old".
- Changes made inside the Easy Text groups themselves are replaced with the groups.

Every built group carries the version that built it in the ID property `et_version` (since 3.0.6); a group
without it is older."""

from __future__ import annotations

import functools
import pathlib
import re
import tomllib
from collections.abc import Iterator

import bpy

from . import assets, rigs

VERSION_KEY = "et_version"  # ID property on every built group: the version that built it
OLD_SUFFIX = ".old"
_COPY_SUFFIX = re.compile(r"\.\d{3}$")  # the number Blender adds to a name that is taken
_UI_USERS = (bpy.types.Screen, bpy.types.WorkSpace, bpy.types.WindowManager)


class UpdateError(RuntimeError):
    """The update did not start; nothing in the file was changed."""


class UpToDate(UpdateError):
    """Nothing to do: the groups of the file are the ones of this add-on."""


@functools.cache
def addon_version() -> str:
    """The version of this add-on, from its manifest (the node assets are built with the same number)."""
    with open(pathlib.Path(__file__).parent / "blender_manifest.toml", "rb") as fh:
        return tomllib.load(fh)["version"]


def _key(version: str) -> tuple[int, ...]:
    try:
        return tuple(int(part) for part in version.split("."))
    except ValueError:
        return ()


def group_version(tree: bpy.types.NodeTree) -> str | None:
    """The version that built a group, or None for a group from before 3.0.6."""
    stamp = tree.get(VERSION_KEY)
    return stamp if isinstance(stamp, str) else None


def is_outdated(tree: bpy.types.NodeTree) -> bool:
    """True if an older version than this add-on built the group."""
    stamp = group_version(tree)
    return stamp is None or _key(stamp) < _key(addon_version())


# ---------------------------------------------------------------------------------------------- values


def _plain(value):
    """A value that outlives the socket it was read from (vectors and colours become tuples)."""
    if value is None or isinstance(value, bpy.types.ID | str | bool | int | float):
        return value
    try:
        return tuple(value)
    except TypeError:
        return value


def _modifier_values(mod: bpy.types.NodesModifier) -> dict[str, tuple]:
    """{input name: (value, attribute name)} of a modifier, by the logical names of its group."""
    found = {}
    for name, identifier in (mod.node_group.get(rigs.SOCKET_MAP_KEY) or {}).items():
        slot = getattr(mod.properties.inputs, identifier, None)
        if slot is not None:
            found[name] = (_plain(slot.value), getattr(slot, "attribute_name", None))
    return found


def _fresh_values(tree: bpy.types.NodeTree) -> dict[str, tuple]:
    """The values a new modifier with this group starts with."""
    mesh = bpy.data.meshes.new(".easytext update")
    ob = bpy.data.objects.new(".easytext update", mesh)
    try:
        mod = ob.modifiers.new("Easy Text", "NODES")
        mod.node_group = tree
        return _modifier_values(mod)
    finally:
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(mesh)


def _set_slot(slot, value, attribute_name) -> None:
    slot.value = value
    if attribute_name is not None and hasattr(slot, "attribute_name"):
        slot.attribute_name = attribute_name


def _apply_modifier(mod: bpy.types.NodesModifier, old: dict[str, tuple], fresh: dict[str, tuple]) -> tuple[int, list]:
    """Write the old values onto the modifier's new group by name; inputs the old group did not have start at
    their defaults. Returns the number of values carried over and the ones that could not be."""
    carried, lost = 0, []
    names = mod.node_group.get(rigs.SOCKET_MAP_KEY) or {}
    for name, identifier in names.items():
        slot = getattr(mod.properties.inputs, identifier, None)
        if slot is None:
            continue
        if name in old:
            try:
                _set_slot(slot, *old[name])
                carried += 1
                continue
            except (TypeError, ValueError, AttributeError):  # the type changed or a menu option is gone
                lost.append(name)
        if name in fresh:
            _set_slot(slot, *fresh[name])
    lost += [name for name in old if name not in names]
    return carried, lost


def _panel_sockets(tree: bpy.types.NodeTree) -> Iterator[tuple[tuple[str, str, int], bpy.types.NodeSocket]]:
    """((node name, input name, occurrence), socket) for every input of the panel's group nodes that holds a
    value of its own."""
    for node in tree.nodes:
        if node.type != "GROUP" or node.node_tree is None:
            continue
        seen: dict[str, int] = {}
        for sock in node.inputs:
            occurrence = seen.get(sock.name, 0)
            seen[sock.name] = occurrence + 1
            if not sock.is_linked and hasattr(sock, "default_value"):
                yield (node.name, sock.name, occurrence), sock


def _panel_values(tree: bpy.types.NodeTree) -> dict[tuple[str, str, int], tuple]:
    return {key: (sock.type, _plain(sock.default_value)) for key, sock in _panel_sockets(tree)}


def _apply_panel(tree: bpy.types.NodeTree, old: dict[tuple[str, str, int], tuple]) -> tuple[int, list]:
    carried, left = 0, dict(old)
    for key, sock in _panel_sockets(tree):
        if key not in left:
            continue  # new in this version: the panel's own default stays
        kind, value = left[key]
        if kind != sock.type:
            continue
        try:
            sock.default_value = value
        except (TypeError, ValueError, AttributeError):  # a menu option that no longer exists
            continue
        carried += 1
        del left[key]
    return carried, [f"{node}: {name}" for node, name, _occurrence in left]


# ---------------------------------------------------------------------------------------------- checks


def _fcurves(animation_data) -> Iterator[bpy.types.FCurve]:
    """Every F-curve the animation of an ID uses: its action, its NLA strips and its drivers."""
    if animation_data is None:
        return
    actions = [animation_data.action]
    actions += [strip.action for track in animation_data.nla_tracks for strip in track.strips]
    for action in actions:
        if action is None:
            continue
        for layer in action.layers:
            for strip in layer.strips:
                for channelbag in getattr(strip, "channelbags", ()):
                    yield from channelbag.fcurves
    yield from animation_data.drivers


def _animated(mods: list, old: list[bpy.types.NodeTree]) -> list[str]:
    """Names of the objects and groups with keyframes or drivers on Easy Text inputs."""
    found = []
    for ob, mod in mods:
        prefix = f'modifiers["{bpy.utils.escape_identifier(mod.name)}"].properties.inputs.'
        if any(fc.data_path.startswith(prefix) for fc in _fcurves(ob.animation_data)):
            found.append(ob.name)
    found += [tree.name for tree in old if next(_fcurves(tree.animation_data), None) is not None]
    return sorted(set(found))


# ---------------------------------------------------------------------------------------------- update


def _new_ids(collection, known: set[int]) -> list[bpy.types.ID]:
    return [item for item in collection if item.session_uid not in known]


def _keep_own(collection, known: set[int], same) -> None:
    """Map the copies that came in with the new groups onto the file's own data-blocks and remove the copies.
    `same(copy, own)` decides whether a data-block of the file takes the place of a copy."""
    own_ids = [item for item in collection if item.session_uid in known]
    for copy in _new_ids(collection, known):
        own = next((item for item in own_ids if same(copy, item)), None)
        if own is not None:
            copy.user_remap(own)
            collection.remove(copy)


def _same_name(copy: bpy.types.ID, own: bpy.types.ID) -> bool:
    return own.name == _COPY_SUFFIX.sub("", copy.name)


def _same_font(copy: bpy.types.VectorFont, own: bpy.types.VectorFont) -> bool:
    if copy.filepath == "<builtin>" or own.filepath == "<builtin>":
        return copy.filepath == own.filepath
    return bpy.path.abspath(copy.filepath) == bpy.path.abspath(own.filepath)


def _same_text(copy: bpy.types.Text, own: bpy.types.Text) -> bool:
    return _same_name(copy, own) and copy.as_string() == own.as_string()


def _used_by(item: bpy.types.ID) -> list[bpy.types.ID]:
    """The data-blocks that use `item`, without the interface (an open editor is no reason to keep something)."""
    return [user for user in bpy.data.user_map(subset=[item])[item] if not isinstance(user, _UI_USERS)]


def _still_needed(old: list[bpy.types.NodeTree]) -> tuple[set[int], list[str]]:
    """The old groups that something outside of them still uses (with what they depend on), and those users."""
    old_uids = {tree.session_uid for tree in old}
    users = bpy.data.user_map(subset=old)
    outside = {
        tree.session_uid: [u for u in users[tree] if not isinstance(u, _UI_USERS) and u.session_uid not in old_uids]
        for tree in old
    }
    needed: set[int] = set()
    todo = [tree for tree in old if outside[tree.session_uid]]
    while todo:
        tree = todo.pop()
        if tree.session_uid in needed:
            continue
        needed.add(tree.session_uid)
        todo += [dep for dep in old if any(user.session_uid == tree.session_uid for user in users[dep])]
    return needed, sorted({user.name for found in outside.values() for user in found})


def update_file(asset: pathlib.Path | str | None = None) -> dict:
    """Replace the Easy Text node groups of the open file with the ones in `asset` (the bundled file by default).

    Returns a report: `version`, `groups` (how many were replaced), `carried` (values carried over), `lost`
    (values that could not be carried over) and `kept` (what still uses old groups). Raises `UpdateError`
    before anything is changed."""
    libraries = {library.session_uid for library in bpy.data.libraries}
    try:
        return _update(pathlib.Path(asset or assets.ASSET_FILE))
    finally:
        for library in _new_ids(bpy.data.libraries, libraries):
            if not library.users_id:  # reading the asset file leaves an empty library entry behind
                bpy.data.libraries.remove(library)


def _update(asset: pathlib.Path) -> dict:
    if not asset.exists():
        raise UpdateError(f"Easy Text asset file missing: {asset}")
    with bpy.data.libraries.load(str(asset), link=False) as (source, _target):
        asset_names = set(source.node_groups)

    def is_ours(tree: bpy.types.NodeTree) -> bool:
        return tree.library is None and tree.override_library is None and tree.name in asset_names

    old = [tree for tree in bpy.data.node_groups if is_ours(tree)]
    names = {tree.session_uid: tree.name for tree in old}
    top = sorted(name for name in names.values() if not name.startswith("."))
    if not top:
        raise UpdateError("This file has no Easy Text node groups of its own")
    if not any(is_outdated(tree) for tree in old):
        raise UpToDate("The Easy Text node groups of this file are up to date")
    old_uids = set(names)
    mods = [
        (ob, mod)
        for ob in bpy.data.objects
        if ob.library is None
        for mod in ob.modifiers
        if mod.type == "NODES" and mod.node_group is not None and mod.node_group.session_uid in old_uids
    ]
    animated = _animated(mods, old)
    if animated:
        raise UpdateError(f"Keyframes or drivers on Easy Text inputs are not carried over yet: {', '.join(animated)}")

    modifier_values = [(ob, mod, names[mod.node_group.session_uid], _modifier_values(mod)) for ob, mod in mods]
    panel = next((tree for tree in old if tree.name == assets.PANEL_GROUP), None)
    panel_values = _panel_values(panel) if panel is not None else {}
    known = {
        kind: {item.session_uid for item in getattr(bpy.data, kind)}
        for kind in ("node_groups", "materials", "fonts", "texts")
    }
    notes = set()  # note texts that only the old groups show: theirs to replace
    for text in bpy.data.texts:
        users = _used_by(text)
        if users and all(user.session_uid in old_uids for user in users):
            notes.add(text.session_uid)

    # The old groups step aside, so the new ones come in under their own names.
    for tree in old:
        tree.name += OLD_SUFFIX
    try:
        with bpy.data.libraries.load(str(asset), link=False) as (_source, target):
            target.node_groups = top
    except Exception as exc:
        for tree in old:
            tree.name = names[tree.session_uid]
        raise UpdateError(f"Could not read {asset.name}: {exc}") from exc
    new = {}
    for tree in old:
        fresh = bpy.data.node_groups.get(names[tree.session_uid])
        if fresh is not None and fresh.session_uid not in known["node_groups"]:
            new[names[tree.session_uid]] = fresh
        else:  # the new version has no such group: the old one keeps its name
            tree.name = names[tree.session_uid]

    # The file's own materials, fonts and note texts stay.
    _keep_own(bpy.data.materials, known["materials"], _same_name)
    _keep_own(bpy.data.fonts, known["fonts"], _same_font)
    _keep_own(bpy.data.texts, known["texts"], _same_text)

    carried, lost = 0, []
    fresh_values: dict[str, dict] = {}
    for ob, mod, name, values in modifier_values:
        if name not in new:
            continue
        mod.node_group = new[name]
        if name not in fresh_values:
            fresh_values[name] = _fresh_values(new[name])
        count, missing = _apply_modifier(mod, values, fresh_values[name])
        carried += count
        lost += [f"{ob.name}: {item}" for item in missing]
        ob.update_tag()
    if assets.PANEL_GROUP in new:
        count, missing = _apply_panel(new[assets.PANEL_GROUP], panel_values)
        carried += count
        lost += missing

    window_manager = bpy.context.window_manager
    for window in window_manager.windows if window_manager is not None else ():
        for area in window.screen.areas:
            space = area.spaces.active
            if area.type == "NODE_EDITOR" and space.pin and space.node_tree is not None:
                name = names.get(space.node_tree.session_uid)
                if name in new:  # a pinned editor would keep showing the old group
                    space.node_tree = new[name]

    needed, kept = _still_needed(old)
    bpy.data.batch_remove([tree for tree in old if tree.session_uid not in needed])
    for copy in _new_ids(bpy.data.texts, known["texts"]):  # a note with a new wording takes the old note's name
        name = _COPY_SUFFIX.sub("", copy.name)
        note = bpy.data.texts.get(name)
        if note is not None and note.session_uid in notes and not _used_by(note):
            bpy.data.texts.remove(note)
            copy.name = name
    return {"version": addon_version(), "groups": len(new), "carried": carried, "lost": lost, "kept": kept}
