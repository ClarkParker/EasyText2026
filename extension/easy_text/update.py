"""Bring the Easy Text node groups of the open file to the version of the installed add-on.

A file keeps the node groups it was made with. `update_file` replaces them with the groups of the bundled asset
file and keeps what the user has set:

- A text on ET Text Mesh has its values on the modifier. They are carried over by input name, because the socket
  identifiers move whenever a version adds an input (a plain swap of the group would shuffle the values).
- A text on the Easy Text control panel has its values on the panel's group nodes. They are carried over by node
  name and input name.
- The file's own materials stay in their places, also under a new name; its fonts stay.
- A note text stays if the user wrote into it: the new note takes its name and the old one is kept as a text
  with the suffix ".old". A note from before 3.0.6 carries no digest of its wording and is kept the same way.

Only groups that the Easy Text build made are replaced (they carry the socket map), and only under the names
the build gave them. Everything that can stop the update is checked before the first change: `UpdateError`
means the file is as it was. Limits, each a stop or a line in the report, never a silent loss:

- Keyframes or drivers that use Easy Text inputs are not carried over yet: the update does not start.
- A node tree of the user that contains Easy Text groups keeps the old groups, renamed with the suffix ".old".
- Copies of Easy Text groups (a numbered name) are left as they are.
- Changes made inside the Easy Text groups themselves are replaced with the groups.
- A menu option that a version renamed is carried over through `RENAMED_OPTIONS` (the old option becomes the new
  one, with the companion inputs it needs); an option that is not in that table is lost and reported."""

from __future__ import annotations

import collections
import pathlib
from collections.abc import Iterator

import bpy

from . import assets, rigs
from .assets import VERSION_KEY, addon_version, built, group_version, is_outdated

__all__ = [
    "OLD_SUFFIX",
    "RENAMED_OPTIONS",
    "VERSION_KEY",
    "UpToDate",
    "UpdateError",
    "addon_version",
    "built",
    "group_version",
    "is_outdated",
    "update_file",
]

OLD_SUFFIX = ".old"
_UI_USERS = (bpy.types.Screen, bpy.types.WorkSpace, bpy.types.WindowManager)
# {input name: {old option: (new option, {companion input: its value})}}: menu options that a version renamed
RENAMED_OPTIONS: dict[str, dict[str, tuple[str, dict[str, object]]]] = {
    "Easing": {  # the animation engine (after 3.0.7): the old curves are Quad and Back with a direction
        "Ease In": ("Quad", {"Ease Direction": "In"}),
        "Ease Out": ("Quad", {"Ease Direction": "Out"}),
        "Ease In-Out": ("Smooth", {"Ease Direction": "In-Out"}),  # the old curve was a smoothstep
        "Overshoot": ("Back", {"Ease Direction": "Out"}),
    },
}


class UpdateError(RuntimeError):
    """The update did not start; nothing in the file was changed."""


class UpToDate(UpdateError):
    """Nothing to do: the groups of the file are the ones of this add-on."""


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


def _renamed(name: str, value) -> tuple[object, dict[str, object]] | None:
    """(new option, companion values) when `value` of the menu input `name` was renamed by a later version."""
    if not isinstance(value, str):
        return None
    return RENAMED_OPTIONS.get(name, {}).get(value)


def _set_slot(slot, value, attribute_name) -> None:
    slot.value = value
    if attribute_name is not None and hasattr(slot, "attribute_name"):
        slot.attribute_name = attribute_name


def _apply_modifier(mod: bpy.types.NodesModifier, old: dict[str, tuple], fresh: dict[str, tuple]) -> tuple[int, list]:
    """Write the old values onto the modifier's new group by name; inputs the old group did not have start at
    their defaults. Returns the number of values carried over and the ones that could not be."""
    carried, lost, companions = 0, [], {}
    names = mod.node_group.get(rigs.SOCKET_MAP_KEY) or {}
    for name, identifier in names.items():
        slot = getattr(mod.properties.inputs, identifier, None)
        if slot is None:
            continue
        if name in old:
            value, attribute_name = old[name]
            renamed = _renamed(name, value)
            if renamed is not None:
                value, with_values = renamed
                companions.update(with_values)
            try:
                _set_slot(slot, value, attribute_name)
                carried += 1
                continue
            except (TypeError, ValueError, AttributeError):  # the type changed or a menu option is gone
                lost.append(name)
        if name in fresh:
            _set_slot(slot, *fresh[name])
    for name, value in companions.items():  # the inputs a renamed option needs, e.g. the direction of a curve
        slot = getattr(mod.properties.inputs, names.get(name, ""), None)
        if slot is not None and name not in old:
            slot.value = value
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
    carried, left, companions = 0, dict(old), {}
    sockets = dict(_panel_sockets(tree))
    for key, sock in sockets.items():
        if key not in left:
            continue  # new in this version: the panel's own default stays
        kind, value = left[key]
        if kind != sock.type:
            continue
        renamed = _renamed(key[1], value)
        if renamed is not None:
            value, with_values = renamed
            companions.update({(key[0], name, 0): new_value for name, new_value in with_values.items()})
        try:
            sock.default_value = value
        except (TypeError, ValueError, AttributeError):  # a menu option that no longer exists
            continue
        carried += 1
        del left[key]
    for key, value in companions.items():
        if key in sockets and key not in old:
            sockets[key].default_value = value
    return carried, [f"{node}: {name}" for node, name, _occurrence in left]


# ---------------------------------------------------------------------------------------------- materials


def _material_places(tree: bpy.types.NodeTree) -> dict[tuple, bpy.types.Material | None]:
    """{place: material or None} for every place in a group that can name a material: the defaults of its inputs
    and the material inputs of its nodes that hold a value of their own."""
    found: dict[tuple, bpy.types.Material | None] = {}
    seen: dict[str, int] = {}
    for item in tree.interface.items_tree:
        if item.item_type != "SOCKET" or item.in_out != "INPUT" or item.socket_type != "NodeSocketMaterial":
            continue
        occurrence = seen.get(item.name, 0)
        seen[item.name] = occurrence + 1
        found[("input", item.name, occurrence)] = item.default_value
    for node in tree.nodes:
        seen = {}
        for sock in node.inputs:
            occurrence = seen.get(sock.name, 0)
            seen[sock.name] = occurrence + 1
            if sock.type == "MATERIAL" and not sock.is_linked:
                found[(node.name, sock.name, occurrence)] = sock.default_value
    return found


def _keep_materials(before: dict[str, dict], new: dict[str, bpy.types.NodeTree], known: dict[str, set[int]]) -> None:
    """A material of the file stays in its place, whatever its name is now: the copy that a new group brings for
    that place gives way to it. The file's material must have held more than half of the places the old groups
    had for the copy, empty ones included: one that the user picked on a single node (a value, carried over
    later) does not become the default of all."""
    votes: dict[bpy.types.Material, collections.Counter] = {}
    for name, tree in new.items():
        old_places = before.get(name, {})
        for place, copy in _material_places(tree).items():
            if copy is None or copy.session_uid in known["materials"] or place not in old_places:
                continue
            votes.setdefault(copy, collections.Counter())[old_places[place]] += 1
    for copy, owners in votes.items():
        own, count = owners.most_common(1)[0]
        if own is not None and 2 * count > sum(owners.values()):
            copy.user_remap(own)
            bpy.data.materials.remove(copy)


# ---------------------------------------------------------------------------------------------- checks


def _all_ids() -> Iterator[bpy.types.ID]:
    for name in dir(bpy.data):
        collection = getattr(bpy.data, name, None)
        if isinstance(collection, bpy.types.bpy_prop_collection):
            yield from collection


def _animation(owner: bpy.types.ID) -> Iterator[bpy.types.AnimData]:
    """The animation data of a data-block and of the node tree embedded in it (a material's, a world's)."""
    data = getattr(owner, "animation_data", None)
    if data is not None:
        yield data
    tree = getattr(owner, "node_tree", None)
    if tree is not None and getattr(tree, "is_embedded_data", False) and tree.animation_data is not None:
        yield tree.animation_data


def _animated(mods: list, old: list[bpy.types.NodeTree]) -> list[str]:
    """What animates Easy Text inputs or reads them: the names of the objects, groups and actions."""
    found: set[str] = set()
    old_uids = {tree.session_uid for tree in old}
    paths: dict[int, list[str]] = {}  # object -> the data paths of the inputs of its Easy Text modifiers
    for ob, mod in mods:
        by_name = f'modifiers["{bpy.utils.escape_identifier(mod.name)}"]'
        by_index = f"modifiers[{list(ob.modifiers).index(mod)}]"
        paths.setdefault(ob.session_uid, []).extend(
            address + rest for address in (by_name, by_index) for rest in (".properties.", "[")
        )
    every_path = tuple({path for group in paths.values() for path in group})

    # Keyframes, in every action of the file: one in an NLA strip or without a user would animate other inputs
    # the next time it plays.
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for channelbag in getattr(strip, "channelbags", ()):
                    hits = [f.data_path for f in channelbag.fcurves if f.data_path.startswith(every_path)]
                    if not hits:
                        continue
                    slot = getattr(channelbag, "slot", None)
                    users = list(slot.users()) if slot is not None else []
                    mine = [
                        user.name
                        for user in users
                        if any(hit.startswith(tuple(paths.get(user.session_uid, ()))) for hit in hits)
                    ]
                    if mine or not users:  # users that are all other objects: a modifier of theirs, same name
                        found.update(mine or [f"action {action.name}"])
    for tree in old:  # the values of the control panel are animated on the group itself
        data = tree.animation_data
        if data is not None and (data.action is not None or len(data.nla_tracks) or len(data.drivers)):
            found.add(tree.name)

    # Drivers, anywhere in the file: on an Easy Text input, or reading one.
    for owner in _all_ids():
        for data in _animation(owner):
            for fcurve in data.drivers:
                if fcurve.data_path.startswith(tuple(paths.get(owner.session_uid, ()))):
                    found.add(owner.name)
                for variable in fcurve.driver.variables:
                    for target in variable.targets:
                        source = target.id
                        if source is None:
                            continue
                        if source.session_uid in old_uids or any(
                            path in target.data_path for path in paths.get(source.session_uid, ())
                        ):
                            found.add(owner.name)
    return sorted(found)


# ---------------------------------------------------------------------------------------------- update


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


def _unedited(note: bpy.types.Text) -> bool:
    """True if a note still has the wording it was built with. A note from before 3.0.6 carries no digest: it
    cannot be told from one the user wrote into."""
    return note.get(assets.DIGEST_KEY) == assets.digest(note)


def update_file(asset: pathlib.Path | str | None = None) -> dict:
    """Replace the Easy Text node groups of the open file with the ones in `asset` (the bundled file by default).

    Returns a report: `version`, `groups` (how many were replaced), `carried` (values carried over), `lost`
    (what could not be carried over), `kept` (what still uses old groups), `notes` (old notes kept as texts)
    and `copies` (older copies of Easy Text groups, left as they are). Raises `UpdateError` before anything is
    changed."""
    libraries = {library.session_uid for library in bpy.data.libraries}
    try:
        return _update(pathlib.Path(asset or assets.ASSET_FILE))
    finally:
        assets.drop_libraries(libraries)


def _update(asset: pathlib.Path) -> dict:
    if not asset.exists():
        raise UpdateError(f"Easy Text asset file missing: {asset}")
    try:
        with bpy.data.libraries.load(str(asset), link=False) as (source, _target):
            asset_names = set(source.node_groups)
    except (OSError, RuntimeError) as exc:
        raise UpdateError(f"Could not read {asset.name}: {exc}") from exc

    ours = [tree for tree in bpy.data.node_groups if built(tree)]
    old = [tree for tree in ours if tree.name in asset_names]
    copies = sorted(
        tree.name
        for tree in ours
        if tree.name not in asset_names and assets.base_name(tree) in asset_names and is_outdated(tree)
    )
    left = f" (copies left as they are: {', '.join(copies)})" if copies else ""
    names = {tree.session_uid: tree.name for tree in old}
    top = sorted(name for name in names.values() if not name.startswith("."))
    if not top:
        raise UpdateError("This file has no Easy Text node groups of its own" + left)
    newest = max((group_version(tree) for tree in old), key=assets.version_key)
    if assets.version_key(newest) > assets.version_key(addon_version()):
        raise UpdateError(f"This file has node groups of Easy Text {newest}: install that version of the add-on")
    if not any(is_outdated(tree) for tree in old):
        raise UpToDate("The Easy Text node groups of this file are up to date" + left)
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
        raise UpdateError(
            f"Keyframes or drivers use Easy Text inputs, which is not carried over yet: {', '.join(animated)}"
        )

    modifier_values = [(ob, mod, names[mod.node_group.session_uid], _modifier_values(mod)) for ob, mod in mods]
    panel = next((tree for tree in old if tree.name == assets.PANEL_GROUP), None)
    panel_values = _panel_values(panel) if panel is not None else {}
    places = {names[tree.session_uid]: _material_places(tree) for tree in old}
    fake_users = {names[tree.session_uid]: tree.use_fake_user for tree in old}
    known = assets.known_ids()
    notes = []  # texts that only the old groups show
    for text in bpy.data.texts:
        users = _used_by(text)
        if users and all(user.session_uid in old_uids for user in users):
            notes.append(text)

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
        name = names[tree.session_uid]
        fresh = bpy.data.node_groups.get(name)
        if fresh is not None and fresh.session_uid not in known["node_groups"]:
            fresh.use_fake_user = fake_users[name]
            new[name] = fresh
        else:  # the new version has no such group: the old one keeps its name
            tree.name = name

    _keep_materials(places, new, known)
    assets.keep_own_data(known)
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

    # With the values back: a material of the old groups that has no place any more stays in the file.
    in_place = {material for tree in new.values() for material in _material_places(tree).values()}
    for _ob, mod, name, _values in modifier_values:
        if name in new:
            in_place |= {v for v, _attribute in _modifier_values(mod).values() if isinstance(v, bpy.types.Material)}
    for material in {material for name in new for material in places[name].values()}:
        if material is not None and material not in in_place:
            material.use_fake_user = True
            lost.append(f"material {material.name}")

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

    kept_notes = []
    incoming = assets.arrivals("texts", known)
    for note in notes:
        if _used_by(note):
            continue  # an old group that stays still shows it
        name = note.name
        successor = next((text for text in incoming if text.name != name and assets.base_name(text) == name), None)
        if _unedited(note):
            bpy.data.texts.remove(note)
        else:  # the user's words, or a note from before 3.0.6: it stays as a text
            if successor is not None:
                note.name = name + OLD_SUFFIX
            note.use_fake_user = True
            kept_notes.append(note.name)
        if successor is not None:
            successor.name = name
    return {
        "version": addon_version(),
        "groups": len(new),
        "carried": carried,
        "lost": lost,
        "kept": kept,
        "notes": kept_notes,
        "copies": copies,
    }
