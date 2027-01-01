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

- Keyframes and drivers that use Easy Text inputs are carried over: a modifier input is addressed by its socket
  identifier, a value of the control panel by node name and input index, and both move with the version. Each
  is mapped to the input name through the old group and back through the new one (`_Carry`); the control
  panel's animation data (action, NLA strips, drivers) moves to the new panel tree. An animated input whose
  name the new version does not have stops the update, as does a meta or transition strip on the control
  panel's animation (the API builds action clips only) and animation inside any other Easy Text group.
- A node tree of the user that contains Easy Text groups keeps the old groups, renamed with the suffix ".old".
- A numbered copy of the control panel ("Easy Text.001") that a text uses is updated like the panel itself: it
  gets its own copy of the new panel under its name. What the panel's animation functions do not carry exactly
  (`_animation_gap`) and what is in doubt (`_Carry.doubts`) stops the update for a copy.
- Other copies of Easy Text groups (a numbered name) are left as they are.
- Changes made inside the Easy Text groups themselves are replaced with the groups.
- A menu option that a version renamed is carried over through `RENAMED_OPTIONS` (the old option becomes the new
  one, with the companion inputs it needs); an option that is not in that table is lost and reported."""

from __future__ import annotations

import collections
import contextlib
import pathlib
import re
from collections.abc import Callable, Iterator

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
    """The update did not start or stepped back; the file is as it was."""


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


@contextlib.contextmanager
def _new_modifier(tree: bpy.types.NodeTree) -> Iterator[bpy.types.NodesModifier]:
    """A modifier with this group on an object of its own, gone afterwards."""
    mesh = bpy.data.meshes.new(".easytext update")
    ob = bpy.data.objects.new(".easytext update", mesh)
    try:
        mod = ob.modifiers.new("Easy Text", "NODES")
        mod.node_group = tree
        yield mod
    finally:
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(mesh)


def _fresh_values(tree: bpy.types.NodeTree) -> dict[str, tuple]:
    """The values a new modifier with this group starts with."""
    with _new_modifier(tree) as mod:
        return _modifier_values(mod)


def _menu_numbers(tree: bpy.types.NodeTree, key: tuple[str, str, int]) -> dict[int, str] | None:
    """{number: option} of a menu input on the panel's group nodes, None for an input that is no menu. Keyframes
    and drivers hold the number; only a modifier on the group itself lists the options."""
    sock = dict(_panel_sockets(tree)).get(key)
    if sock is None or sock.type != "MENU":
        return None
    with _new_modifier(sock.node.node_tree) as mod:
        slot = getattr(mod.properties.inputs, sock.identifier)
        return {item.value: item.identifier for item in slot.bl_rna.properties["value"].enum_items}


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
    """Every data-block once (`bpy.data` lists the objects under two names)."""
    seen: set[int] = set()
    for name in dir(bpy.data):
        collection = getattr(bpy.data, name, None)
        if isinstance(collection, bpy.types.bpy_prop_collection):
            for item in collection:
                if isinstance(item, bpy.types.ID) and item.session_uid not in seen:
                    seen.add(item.session_uid)
                    yield item


def _animation(owner: bpy.types.ID) -> Iterator[bpy.types.AnimData]:
    """The animation data of a data-block and of the node tree embedded in it (a material's, a world's)."""
    data = getattr(owner, "animation_data", None)
    if data is not None:
        yield data
    tree = getattr(owner, "node_tree", None)
    if tree is not None and getattr(tree, "is_embedded_data", False) and tree.animation_data is not None:
        yield tree.animation_data


_MODIFIER_ADDRESS = re.compile(r'(modifiers\[(?:"(?:[^"\\]|\\.)*"|\d+)\])(.*)', re.DOTALL)
_INPUT_DOTTED = re.compile(r"\.properties\.inputs\.(\w+)(\.\w+)")
_INPUT_KEYED = re.compile(r'\["(\w+)"\]')
_KEY_SUFFIXES = ("_attribute_name", "_use_attribute")
_NODE_INPUT = re.compile(r'nodes\["((?:[^"\\]|\\.)*)"\]\.inputs\[(\d+)\](\..+)', re.DOTALL)
_STRIP_PROPS = (  # copied onto a new NLA strip, in this order (the frame range last: scale and repeat move it)
    "action_slot",
    "action_frame_start",
    "action_frame_end",
    "use_sync_length",
    "repeat",
    "scale",
    "frame_start",
    "frame_end",
    "blend_in",
    "blend_out",
    "blend_type",
    "extrapolation",
    "influence",
    "use_animated_influence",
    "use_animated_time",
    "use_animated_time_cyclic",
    "strip_time",
    "use_reverse",
    "mute",
    "select",
)
_TRACK_PROPS = ("name", "mute", "lock", "select", "is_solo")
_NO_EFFECT = {  # properties of animation data that do not change what it plays
    "name",
    "select",
    "lock",
    "use_pin",
    "last_slot_identifier",
    "action_tweak_storage",
    "action_slot_handle_tweak_storage",
}
_BY_NUMBER = re.compile(r"\[\s*-?\d")  # a collection item addressed by its place, which a version can move


def _modifier_path(path: str) -> tuple[str, str, Callable[[str], str]] | None:
    """(address, identifier, rebuild) for a path that addresses one input of a Geometry Nodes modifier, where
    `rebuild(identifier)` is the same path for another identifier. Both forms of 5.2 are read:
    `modifiers["Easy Text"].properties.inputs.Socket_7.value` (also `.use_attribute`, `.attribute_name`) and the
    ID-property form `modifiers["Easy Text"]["Socket_7"]` (also `"Socket_7_use_attribute"`,
    `"Socket_7_attribute_name"`); the modifier is given by name or by index. None for any other path."""
    head = _MODIFIER_ADDRESS.fullmatch(path)
    if head is None:
        return None
    address, rest = head.groups()
    dotted = _INPUT_DOTTED.fullmatch(rest)
    if dotted is not None:
        tail = dotted.group(2)
        return address, dotted.group(1), lambda identifier: f"{address}.properties.inputs.{identifier}{tail}"
    keyed = _INPUT_KEYED.fullmatch(rest)
    if keyed is not None:
        key = keyed.group(1)
        suffix = next((s for s in _KEY_SUFFIXES if key.endswith(s)), "")
        return address, key[: len(key) - len(suffix)], lambda identifier: f'{address}["{identifier}{suffix}"]'
    return None


def _modifier_at(ob: bpy.types.Object, address: str):
    """The modifier of `ob` that the `modifiers[...]` part of a path names, or None."""
    inner = address[len("modifiers[") : -1]
    if inner.isdigit():
        return ob.modifiers[int(inner)] if int(inner) < len(ob.modifiers) else None
    return ob.modifiers.get(bpy.utils.unescape_identifier(inner[1:-1]))


def _node_input_path(path: str) -> tuple[str, int, Callable[[str, int], str]] | None:
    """(node name, input index, rebuild) for a path to an input of a node in a node tree
    (`nodes["Text Settings"].inputs[5].default_value`), else None."""
    found = _NODE_INPUT.fullmatch(path)
    if found is None:
        return None
    tail = found.group(3)
    return (
        bpy.utils.unescape_identifier(found.group(1)),
        int(found.group(2)),
        lambda node, index: f'nodes["{bpy.utils.escape_identifier(node)}"].inputs[{index}]{tail}',
    )


def _panel_positions(tree: bpy.types.NodeTree) -> dict[tuple[str, int], tuple[str, str, int]]:
    """{(node name, input index): key of `_panel_sockets`} for every input of the panel's group nodes: the index
    is what a path uses, the key is what the values are carried by."""
    found = {}
    for node in tree.nodes:
        if node.type != "GROUP" or node.node_tree is None:
            continue
        seen: dict[str, int] = {}
        for index, sock in enumerate(node.inputs):
            occurrence = seen.get(sock.name, 0)
            seen[sock.name] = occurrence + 1
            found[(node.name, index)] = (node.name, sock.name, occurrence)
    return found


def _slot_users(channelbag) -> list[bpy.types.ID]:
    slot = getattr(channelbag, "slot", None)
    return list(slot.users()) if slot is not None else []


def _panel_links(tree: bpy.types.NodeTree) -> set[tuple[str, str, str]]:
    """{(source node, target node, target input)} of a control-panel tree."""
    return {(link.from_node.name, link.to_node.name, link.to_socket.name) for link in tree.links}


class _Carry:
    """Keyframes and drivers that use Easy Text inputs: noted before the groups are replaced (`__init__`), checked
    against the new groups once they are in (`missing`, `doubts`), rewritten after the values are back (`carry`);
    `restore` takes the rewriting back.

    Every F-curve of the file is read, wherever its action is (assigned, in an NLA strip, inside a meta strip,
    without a user), and every driver (on an input, or reading one through a variable). A modifier path is
    attributed to the Easy Text modifiers it fits among the slot's users, or among all of them when the slot has
    none; the paths of a control panel (the original and its copies in `old`) are attributed to the panel trees
    that use the slot, or to the original when it has no user. What cannot be carried goes to `stops`."""

    def __init__(self, mods: list, old: list[bpy.types.NodeTree]):
        self.mods = mods
        self.old_uids = {tree.session_uid for tree in old}
        self.panels = {tree.session_uid: tree for tree in old if assets.base_name(tree) == assets.PANEL_GROUP}
        self.original = next((tree for tree in old if tree.name == assets.PANEL_GROUP), None)
        self.copies = {uid for uid, tree in self.panels.items() if tree != self.original}
        # the file's own control panel when it is up to date already and only copies of it are replaced
        staying = bpy.data.node_groups.get(assets.PANEL_GROUP)
        self.original_stays = self.original is None and staying is not None and built(staying)
        self.labels = {
            uid: "the control panel" if uid not in self.copies else f"the control panel copy {tree.name!r}"
            for uid, tree in self.panels.items()
        }
        self.names_of = {  # old group -> {identifier: input name}
            tree.session_uid: {identifier: name for name, identifier in (tree.get(rigs.SOCKET_MAP_KEY) or {}).items()}
            for tree in old
        }
        self.positions = {uid: _panel_positions(tree) for uid, tree in self.panels.items()}
        self.needs: dict[int, set[str]] = collections.defaultdict(set)  # old group -> input names to find again
        self.panel_keys: dict[int, set[tuple[str, str, int]]] = collections.defaultdict(set)  # by panel
        self.stops: list[str] = []
        self.paths: list = []  # (holder, old group, input name, rebuild): F-curves and driver targets on modifiers
        self.panel_paths: list = []  # (holder, panels, key, rebuild): F-curves and driver targets on panels
        self.panel_pointers: list = []  # (driver target, panel): they point at a panel with another path
        self.panel_drivers: list = []  # (driver F-curve on an old panel, panel, key or None, rebuild or None)
        self.shared: list = []  # (F-curve, key, rebuild, text): its slot also animates a tree that stays
        self.loose: list = []  # (F-curve, key, rebuild, text): no user, and the original panel is not replaced
        self.undo: list = []  # (holder, attribute, value) before `carry`

        for action in bpy.data.actions:
            for layer in action.layers:
                for strip in layer.strips:
                    for channelbag in getattr(strip, "channelbags", ()):
                        users = _slot_users(channelbag)
                        for fcurve in channelbag.fcurves:
                            self._note(fcurve, fcurve.data_path, users, f"action {action.name!r}")
        for owner in _all_ids():
            for data in _animation(owner):
                for fcurve in data.drivers:
                    if owner.session_uid in self.old_uids:
                        if owner.session_uid in self.panels:
                            uid = owner.session_uid
                            parsed = _node_input_path(fcurve.data_path)
                            if parsed is not None and (parsed[0], parsed[1]) in self.positions[uid]:
                                key = self.positions[uid][(parsed[0], parsed[1])]
                                self.panel_keys[uid].add(key)
                                self.panel_drivers.append((fcurve, uid, key, parsed[2]))
                            else:
                                self.panel_drivers.append((fcurve, uid, None, None))
                        else:
                            self.stops.append(f"a driver inside the Easy Text group {owner.name!r}")
                    else:
                        self._note(fcurve, fcurve.data_path, [owner], f"driver on {owner.name!r}")
                    for variable in fcurve.driver.variables:
                        for target in variable.targets:
                            source = target.id
                            if source is None:
                                continue
                            if source.session_uid in self.old_uids:
                                if source.session_uid not in self.panels:
                                    self.stops.append(f"a driver on {owner.name!r} reads the group {source.name!r}")
                                elif not self._note_panel(target, target.data_path, [source], ""):
                                    self.panel_pointers.append((target, source.session_uid))
                            else:
                                self._note(target, target.data_path, [source], f"driver on {owner.name!r}")
                                self._note_through(source, target.data_path, owner)
        for tree in old:
            data = tree.animation_data
            if data is None:
                continue
            if tree.session_uid not in self.panels:
                if data.action is not None or len(data.nla_tracks) or len(data.drivers):
                    self.stops.append(f"animation inside the Easy Text group {tree.name!r}")
                continue
            label = self.labels[tree.session_uid]
            for track in data.nla_tracks:
                for strip in track.strips:
                    if strip.type != "CLIP":
                        self.stops.append(
                            f"the {strip.type.lower()} strip {strip.name!r} on {label}'s animation "
                            f"(only action strips can be rebuilt: split it in the NLA editor first)"
                        )
            kept = self._panel_kept(tree)
            if kept:
                self.stops.append(f"{label}'s animation while {', '.join(kept)} still uses the old control panel")
        self.stops = sorted(set(self.stops))

    def _panel_kept(self, panel: bpy.types.NodeTree) -> list[str]:
        """Users of an old panel tree that the update leaves on it (a node tree of the user): the texts move to
        the new tree, and so do the drivers that read the panel."""
        uid = panel.session_uid
        moving = {ob.session_uid for ob, _mod in self.mods}
        moving |= {
            holder.id_data.session_uid
            for holder, panels, _key, _rebuild in self.panel_paths
            if uid in panels and hasattr(holder, "id_data")
        }
        moving |= {target.id_data.session_uid for target, pointed in self.panel_pointers if pointed == uid}
        users = bpy.data.user_map(subset=[panel])[panel]
        return sorted(
            user.name
            for user in users
            if not isinstance(user, _UI_USERS)
            and user.session_uid not in self.old_uids
            and user.session_uid not in moving
        )

    def _note(self, holder, path: str, users: list, what: str) -> None:
        """A path on an object: noted when it addresses an input of an Easy Text modifier of a user (or of any
        text when the action has no user); when a panel is among the users, as a panel path."""
        if self._note_panel(holder, path, users, what):
            return  # a panel's own paths; an action without a user is read as the panel's when its path fits
        parsed = _modifier_path(path)
        if parsed is None:
            return
        address, identifier, rebuild = parsed
        hits = {}  # old group -> input name, over the modifiers the path fits
        for ob, mod in self.mods:
            if (users and ob not in users) or _modifier_at(ob, address) != mod:
                continue
            name = self.names_of[mod.node_group.session_uid].get(identifier)
            if name is not None:
                hits[mod.node_group.session_uid] = name
        if not hits:
            return
        if len(hits) > 1:
            self.stops.append(f"{what} animates {identifier} of texts that use different Easy Text groups")
            return
        ((uid, name),) = hits.items()
        self.needs[uid].add(name)
        self.paths.append((holder, uid, name, rebuild))

    def _note_panel(self, holder, path: str, users: list, what: str) -> bool:
        """A path that addresses an input of the panels among `users`. Panels that share an action slot (a copy
        keeps the slot of its original) share the F-curve: it is noted once, for all of them."""
        parsed = _node_input_path(path)
        if parsed is None:
            return False
        if users:
            panels = [uid for uid, tree in self.panels.items() if tree in users]
        else:
            panels = [self.original.session_uid] if self.original is not None else list(self.panels)
        keys = {self.positions[uid].get((parsed[0], parsed[1])) for uid in panels}
        if not keys or keys == {None}:
            return False
        if len(keys) > 1:
            named = ", ".join(sorted(self.panels[uid].name for uid in panels))
            self.stops.append(f"{what} animates different inputs of the control panels {named}")
            return True
        (key,) = keys
        if not users and self.original_stays:
            self.loose.append((holder, key, parsed[2], what))
            return True
        staying = [
            user.name
            for user in users
            if isinstance(user, bpy.types.NodeTree)
            and user.session_uid not in self.panels
            and (parsed[0], parsed[1]) in _panel_positions(user)
        ]
        if staying:
            self.shared.append((holder, key, parsed[2], f"{what} also animates {', '.join(staying)}, which stays"))
        for uid in panels:
            self.panel_keys[uid].add(key)
        self.panel_paths.append((holder, panels, key, parsed[2]))
        return True

    def _note_through(self, source: bpy.types.ID, path: str, owner: bpy.types.ID) -> None:
        """A driver that reads a panel copy through the text object (`modifiers[...].node_group...`) stops."""
        head = _MODIFIER_ADDRESS.fullmatch(path)
        if head is None or not isinstance(source, bpy.types.Object) or not head.group(2).startswith(".node_group."):
            return
        mod = _modifier_at(source, head.group(1))
        group = getattr(mod, "node_group", None)
        if group is not None and group.session_uid in self.copies:
            self.stops.append(f"a driver on {owner.name!r} reads {self.labels[group.session_uid]} through {path}")

    def missing(
        self, new: dict[str, bpy.types.NodeTree], names: dict[int, str], template: bpy.types.NodeTree | None
    ) -> list[str]:
        """The animated inputs the new groups do not have (`template`: the new control panel). A group the new
        version lacks keeps its old tree, so its animation stays as it is."""
        gone = []
        for uid, wanted in self.needs.items():
            tree = new.get(names[uid])
            if tree is None:
                continue
            fresh = tree.get(rigs.SOCKET_MAP_KEY) or {}
            gone += [f"{name!r} of {names[uid]}" for name in sorted(wanted) if name not in fresh]
        if template is not None:
            keys = set(_panel_positions(template).values())
            for uid, wanted in self.panel_keys.items():
                gone += [f"{name!r} of {node} on {self.labels[uid]}" for node, name, _n in sorted(wanted - keys)]
        return gone

    def doubts(self, template: bpy.types.NodeTree | None) -> list[str]:
        """What would go wrong without a word, known only with the new control panel at hand: an F-curve that has
        to move and also animates a tree that stays; on a copy, which is right as long as it is left alone, also
        a keyed or driven menu whose options have other numbers, a driver that reads it by the place of a node,
        and nodes or links of the user inside it."""
        if template is None:
            return []
        index_of = {key: index for (_node, index), key in _panel_positions(template).items()}
        found = [
            text
            for fcurve, key, rebuild, text in self.shared
            if key in index_of and rebuild(key[0], index_of[key]) != fcurve.data_path
        ]
        links = _panel_links(template)
        for uid in self.copies:
            tree, label = self.panels[uid], self.labels[uid]
            for key in sorted(self.panel_keys[uid]):
                before = _menu_numbers(tree, key)
                if before is None:
                    continue
                after = _menu_numbers(template, key) or {}
                if not before or any(after.get(number) != option for number, option in before.items()):
                    found.append(f"keyframes or drivers on the menu {key[1]!r} of {label}, whose options changed")
            own = sorted({node for link in _panel_links(tree) - links for node in link[:2]})
            if own:
                found.append(f"links of your own in {label} (at {', '.join(own)})")
        for target, uid in self.panel_pointers:
            if uid in self.copies and _BY_NUMBER.search(re.sub(r"\[\d+\]$", "", target.data_path)):
                found.append(
                    f"a driver on {target.id_data.name!r} reads {self.labels[uid]} by number: {target.data_path}"
                )
        return sorted(set(found))

    def _set(self, holder, attribute: str, value) -> None:
        self.undo.append((holder, attribute, getattr(holder, attribute)))
        setattr(holder, attribute, value)

    def restore(self) -> None:
        for holder, attribute, value in reversed(self.undo):
            setattr(holder, attribute, value)
        self.undo.clear()

    def carry(self, new: dict[str, bpy.types.NodeTree], names: dict[int, str]) -> tuple[int, list[str]]:
        """Rewrite every noted path for the new groups and move the animation data of every control panel onto its
        new tree. Returns how many paths were rewritten and the actions without a user that were left alone."""
        count = 0
        for holder, uid, name, rebuild in self.paths:
            tree = new.get(names[uid])
            identifier = (tree.get(rigs.SOCKET_MAP_KEY) or {}).get(name) if tree is not None else None
            if identifier is not None:
                self._set(holder, "data_path", rebuild(identifier))
                count += 1
        fresh = {uid: new[names[uid]] for uid in self.panels if names[uid] in new}
        if not fresh:
            return count, []
        # every new panel is the same tree, so one table serves the original and its copies
        index_of = {key: index for (_node, index), key in _panel_positions(next(iter(fresh.values()))).items()}
        for holder, panels, key, rebuild in self.panel_paths:
            if key in index_of:
                self._set(holder, "data_path", rebuild(key[0], index_of[key]))
                count += 1
            if isinstance(holder, bpy.types.DriverTarget):
                self._set(holder, "id", fresh[panels[0]])
        for target, uid in self.panel_pointers:
            self._set(target, "id", fresh[uid])
        for uid, tree in fresh.items():
            rewritten = [
                (fcurve, rebuild(key[0], index_of[key]))
                for fcurve, owner, key, rebuild in self.panel_drivers
                if owner == uid and key in index_of and rebuild is not None
            ]
            count += len(rewritten)
            _move_animation(self.panels[uid], tree, rewritten)
            if uid in self.copies:
                gap = _animation_gap(self.panels[uid], tree)
                if gap:
                    raise UpdateError(
                        f"Not carried over by the update: the animation of {self.labels[uid]} ({', '.join(gap)})"
                    )
        left = {
            f"{what} (no user)"
            for fcurve, key, rebuild, what in self.loose
            if key not in index_of or rebuild(key[0], index_of[key]) != fcurve.data_path
        }
        return count, sorted(left)


def _move_animation(source_tree: bpy.types.NodeTree, target_tree: bpy.types.NodeTree, paths: list) -> None:
    """The animation data of one node tree onto another: the action with its slot, the NLA tracks with their
    action strips, the drivers (`paths`: pairs of a driver and its new data path)."""
    source = source_tree.animation_data
    if source is None:
        return
    target = target_tree.animation_data_create()
    if source.action is not None:
        target.action = source.action
        if source.action_slot is not None:
            target.action_slot = source.action_slot
    for attr in ("action_extrapolation", "action_blend_type", "action_influence"):
        setattr(target, attr, getattr(source, attr))
    for track in source.nla_tracks:
        new_track = target.nla_tracks.new()
        for prop in _TRACK_PROPS:
            setattr(new_track, prop, getattr(track, prop))
        for strip in track.strips:
            new_strip = new_track.strips.new(strip.name, int(strip.frame_start), strip.action)
            new_strip.frame_end = max(new_strip.frame_end, strip.frame_end)  # room for the range before scaling
            for prop in _STRIP_PROPS:
                setattr(new_strip, prop, getattr(strip, prop))
    for driver in source.drivers:
        copy = target.drivers.from_existing(src_driver=driver)
        for known, path in paths:  # compared as Blender data: a second look at a driver is another Python object
            if known == driver:
                copy.data_path = path
    target_tree.update_tag()


def _settings(item) -> dict[str, object]:
    """The writable settings of animation data, a track or a strip that change what it plays."""
    return {
        prop.identifier: getattr(item, prop.identifier)
        for prop in item.bl_rna.properties
        if prop.type != "COLLECTION" and not prop.is_readonly and prop.identifier not in _NO_EFFECT
    }


def _curves(strip: bpy.types.NlaStrip) -> list[tuple]:
    """What an NLA strip has of its own on top of its action: F-modifiers, keyed influence and time."""
    found = [("modifier", modifier.type) for modifier in strip.modifiers]
    for fcurve in strip.fcurves:
        points = [tuple(point.co) for point in fcurve.keyframe_points]
        if points or len(fcurve.modifiers):
            found.append((fcurve.data_path, points, [modifier.type for modifier in fcurve.modifiers]))
    return found


def _animation_gap(source_tree: bpy.types.NodeTree, target_tree: bpy.types.NodeTree) -> list[str]:
    """What `_move_animation` did not bring over exactly, by name."""
    source, target = source_tree.animation_data, target_tree.animation_data
    if source is None:
        return []

    def differing(old, new) -> list[str]:
        before, after = _settings(old), _settings(new)
        return [
            name
            for name, value in before.items()
            if (abs(value - after[name]) > 1e-4 if isinstance(value, float) else value != after[name])
        ]

    gap = differing(source, target)
    if len(source.drivers) != len(target.drivers):
        gap.append("drivers")
    if [len(track.strips) for track in source.nla_tracks] != [len(track.strips) for track in target.nla_tracks]:
        return [*gap, "NLA tracks"]
    for track, new_track in zip(source.nla_tracks, target.nla_tracks, strict=True):
        gap += [f"track {track.name!r}: {name}" for name in differing(track, new_track)]
        for strip, new_strip in zip(track.strips, new_track.strips, strict=True):
            gap += [f"strip {strip.name!r}: {name}" for name in differing(strip, new_strip)]
            if _curves(strip) != _curves(new_strip):
                gap.append(f"strip {strip.name!r}: modifiers or keyed influence and time")
    return gap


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


def _leftovers(copies: list[bpy.types.NodeTree]) -> list[bpy.types.NodeTree]:
    """The ".old" groups of an earlier update that panel copies still stand on: they go with the old copies."""
    found: list[bpy.types.NodeTree] = []
    todo = list(copies)
    while todo:
        for node in todo.pop().nodes:
            tree = node.node_tree if node.type == "GROUP" else None
            if tree is not None and tree not in found and built(tree) and assets.base_name(tree).endswith(OLD_SUFFIX):
                found.append(tree)
                todo.append(tree)
    return found


def _modifier_state(mod: bpy.types.NodesModifier) -> list[tuple[str, str, dict[str, object]]]:
    """Every setting a modifier has for its group (inputs, outputs, panels), to write it back after a step back."""
    found = []
    for kind in ("inputs", "outputs", "panels"):
        slots = getattr(mod.properties, kind)
        for prop in slots.bl_rna.properties:
            if prop.type != "POINTER" or prop.identifier == "rna_type":
                continue
            slot = getattr(slots, prop.identifier)
            settings = {
                item.identifier: _plain(getattr(slot, item.identifier))
                for item in slot.bl_rna.properties
                if not item.is_readonly and item.type != "COLLECTION"
            }
            found.append((kind, prop.identifier, settings))
    return found


class _StepBack:
    """Takes an update back while the old groups are still there: what it has changed in the file's own data is
    put back, what came in goes."""

    def __init__(self, mods: list, old: list[bpy.types.NodeTree], known: dict[str, set[int]], carry: _Carry):
        self.old = [(tree, tree.name) for tree in old]
        self.modifiers = [(mod, mod.node_group, _modifier_state(mod)) for _ob, mod in mods]
        self.digests = [(text, text.get(assets.DIGEST_KEY)) for text in bpy.data.texts]
        self.known = known
        self.carry = carry
        self.settings: list = []  # (holder, attribute, value)

    def set(self, holder, attribute: str, value) -> None:
        """Change a setting of the file's own data, remembered for the step back."""
        self.settings.append((holder, attribute, getattr(holder, attribute)))
        setattr(holder, attribute, value)

    def run(self) -> None:
        self.carry.restore()
        for holder, attribute, value in reversed(self.settings):
            setattr(holder, attribute, value)
        for mod, tree, state in self.modifiers:
            if mod.node_group == tree:
                continue
            mod.node_group = tree
            for kind, identifier, settings in state:
                slot = getattr(getattr(mod.properties, kind), identifier)
                for name, value in settings.items():
                    setattr(slot, name, value)
            mod.id_data.update_tag()
        for text, digest in self.digests:
            if digest is None and assets.DIGEST_KEY in text:
                del text[assets.DIGEST_KEY]
            elif digest is not None:
                text[assets.DIGEST_KEY] = digest
        bpy.data.batch_remove(assets.arrivals("node_groups", self.known))
        for kind in ("materials", "fonts", "texts"):
            bpy.data.batch_remove([item for item in assets.arrivals(kind, self.known) if item.users == 0])
        for tree, name in self.old:
            tree.name = name


def update_file(asset: pathlib.Path | str | None = None) -> dict:
    """Replace the Easy Text node groups of the open file with the ones in `asset` (the bundled file by default).

    Returns a report: `version`, `groups` (how many were replaced), `panel_copies` (the names of the control
    panel's copies that were updated with them), `carried` (values carried over), `animated`
    (F-curve and driver paths rewritten), `lost` (what could not be carried over), `kept` (what still uses old
    groups), `notes` (old notes kept as texts) and `copies` (older copies of Easy Text groups, left as they are).
    Raises `UpdateError` with the file as it was: before the first change, or after a step back."""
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
    numbered = [tree for tree in ours if tree.name not in asset_names and assets.base_name(tree) in asset_names]
    in_use = {
        mod.node_group.session_uid
        for ob in bpy.data.objects
        if ob.library is None
        for mod in ob.modifiers
        if mod.type == "NODES" and mod.node_group is not None
    }
    variants = [  # the control panel's copies that texts use: updated like the panel itself
        tree for tree in numbered if assets.base_name(tree) == assets.PANEL_GROUP and tree.session_uid in in_use
    ]
    copies = sorted(tree.name for tree in numbered if is_outdated(tree) and tree not in variants)
    left = f" (copies left as they are: {', '.join(copies)})" if copies else ""
    if not variants and all(tree.name.startswith(".") for tree in old):
        raise UpdateError("This file has no Easy Text node groups of its own" + left)
    newest = max((group_version(tree) for tree in old + variants), key=assets.version_key)
    if assets.version_key(newest) > assets.version_key(addon_version()):
        raise UpdateError(f"This file has node groups of Easy Text {newest}: install that version of the add-on")
    if not any(is_outdated(tree) for tree in old):  # the file's own groups stay, also under their users
        old = []
        variants = [tree for tree in variants if is_outdated(tree)]
        if not variants:
            raise UpToDate("The Easy Text node groups of this file are up to date" + left)
    top = sorted(tree.name for tree in old if not tree.name.startswith("."))
    panel_copies = sorted(tree.name for tree in variants)
    spare = bool(variants) and assets.PANEL_GROUP not in top  # the new panel comes in for the copies only
    replaced, old = old, old + variants
    names = {tree.session_uid: tree.name for tree in old}
    old_uids = set(names)
    mods = [
        (ob, mod)
        for ob in bpy.data.objects
        if ob.library is None
        for mod in ob.modifiers
        if mod.type == "NODES" and mod.node_group is not None and mod.node_group.session_uid in old_uids
    ]
    carry = _Carry(mods, old)
    if carry.stops:
        raise UpdateError(f"Not carried over by the update: {'; '.join(carry.stops)}")

    modifier_values = [(ob, mod, names[mod.node_group.session_uid], _modifier_values(mod)) for ob, mod in mods]
    panel_values = {names[uid]: _panel_values(tree) for uid, tree in carry.panels.items()}
    places = {names[tree.session_uid]: _material_places(tree) for tree in old}
    fake_users = {names[tree.session_uid]: tree.use_fake_user for tree in old}
    known = assets.known_ids()
    back = _StepBack(mods, old, known, carry)
    notes = []  # texts that only the old groups show
    for text in bpy.data.texts:
        users = _used_by(text)
        if users and all(user.session_uid in old_uids for user in users):
            notes.append(text)

    # The old groups step aside, so the new ones come in under their own names.
    for tree in old:
        tree.name += OLD_SUFFIX
    wanted = [*top, assets.PANEL_GROUP] if spare else top
    try:
        with bpy.data.libraries.load(str(asset), link=False) as (_source, target):
            target.node_groups = list(wanted)  # the names in it give way to the groups
    except Exception as exc:
        for tree in old:
            tree.name = names[tree.session_uid]
        raise UpdateError(f"Could not read {asset.name}: {exc}") from exc
    try:
        template = dict(zip(wanted, target.node_groups, strict=True)).get(assets.PANEL_GROUP)
        if spare:
            template.name = ".easytext new panel"  # out of the way of the names the copies take
            if not replaced:
                assets._share_groups(known)
        new = {}
        for tree in replaced:
            name = names[tree.session_uid]
            fresh = bpy.data.node_groups.get(name)
            if fresh is not None and fresh.session_uid not in known["node_groups"]:
                fresh.use_fake_user = fake_users[name]
                new[name] = fresh
            else:  # the new version has no such group: the old one keeps its name
                tree.name = name

        gone = carry.missing(new, names, template)
        if gone:
            raise UpdateError(
                f"Keyframes or drivers animate inputs that Easy Text {addon_version()} does not have: {', '.join(gone)}"
            )
        doubts = carry.doubts(template)
        if doubts:
            raise UpdateError(f"Not carried over by the update: {'; '.join(doubts)}")

        # A copy has no vote on the bundled materials: one picked on many copies is still a picked one.
        _keep_materials(places, new, known)
        assets.keep_own_data(known)
        for tree in variants:
            name = names[tree.session_uid]
            new[name] = template.copy()
            new[name].name = name
            new[name].use_fake_user = fake_users[name]
        if spare:
            bpy.data.node_groups.remove(template)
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
        for name, values in panel_values.items():
            if name not in new:
                continue
            count, missing = _apply_panel(new[name], values)
            carried += count
            lost += missing if name == assets.PANEL_GROUP else [f"{name}: {item}" for item in missing]
        animated, loose = carry.carry(new, names)
        lost += loose

        # With the values back: a material of the old groups that has no place any more stays in the file.
        in_place = {material for tree in new.values() for material in _material_places(tree).values()}
        for _ob, mod, name, _values in modifier_values:
            if name in new:
                in_place |= {v for v, _attribute in _modifier_values(mod).values() if isinstance(v, bpy.types.Material)}
        for material in {material for name in new for material in places[name].values()}:
            if material is not None and material not in in_place:
                back.set(material, "use_fake_user", True)
                lost.append(f"material {material.name}")

        window_manager = bpy.context.window_manager
        for window in window_manager.windows if window_manager is not None else ():
            for area in window.screen.areas:
                space = area.spaces.active
                if area.type == "NODE_EDITOR" and space.pin and space.node_tree is not None:
                    name = names.get(space.node_tree.session_uid)
                    if name in new:  # a pinned editor would keep showing the old group
                        back.set(space, "node_tree", new[name])
        going = old + [tree for tree in _leftovers(variants) if tree not in old]
    except Exception as exc:  # the new groups step out again: the file is as it was
        back.run()
        if isinstance(exc, UpdateError):
            raise
        raise UpdateError(f"The update stopped, the file is as it was: {str(exc).strip()}") from exc

    needed, kept = _still_needed(going)
    bpy.data.batch_remove([tree for tree in going if tree.session_uid not in needed])
    if spare:  # bundled materials that only the new panel itself used, before the copies took their own
        bpy.data.batch_remove([item for item in assets.arrivals("materials", known) if item.users == 0])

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
        "groups": len(new) - len(panel_copies),
        "panel_copies": panel_copies,
        "carried": carried,
        "animated": animated,
        "lost": lost,
        "kept": kept,
        "notes": kept_notes,
        "copies": copies,
    }
