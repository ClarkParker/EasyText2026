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
  panel's animation data (action, NLA tracks and strips with their keyed influence and time, the NLA switches,
  drivers) is rebuilt on the new panel tree before the texts move, so a strip that cannot be placed stops the
  update while the file is still as it was. What stops the update instead (each named in the message): an
  animated input whose name the new version does not have; keyframes or a driver on a menu input (its options
  are numbers that a version may renumber); an action whose slot a text shares with one that keeps its group
  (a numbered copy, a group of the user), because one path cannot fit both; a linked action or driver; a path
  on the control panel that is not an input of one of its nodes; a meta or transition strip, Tweak Mode or an
  F-curve modifier on a strip of the control panel's animation; animation inside any other Easy Text group.
- A node tree of the user that contains Easy Text groups keeps the old groups, renamed with the suffix ".old".
- Copies of Easy Text groups (a numbered name) are left as they are.
- Changes made inside the Easy Text groups themselves are replaced with the groups.
- A menu option that a version renamed is carried over through `RENAMED_OPTIONS` (the old option becomes the new
  one, with the companion inputs it needs); an option that is not in that table is lost and reported."""

from __future__ import annotations

import collections
import math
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
_INPUT_DOTTED = re.compile(r"\.properties\.inputs\.(\w+)(\.\w+(?:\[\d+\])?)")  # the tail may pick a component
_INPUT_KEYED = re.compile(r'\["(\w+)"\](\[\d+\])?')
_KEY_SUFFIXES = ("_attribute_name", "_use_attribute")
_NODE_INPUT = re.compile(r'nodes\[("(?:[^"\\]|\\.)*"|\d+)\]\.inputs\[(\d+)\](\..+)', re.DOTALL)
_MENU_SOCKET = "NodeSocketMenu"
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
_TRACK_PROPS = ("name", "mute", "lock", "select")  # solo is set once all tracks are there: setting it clears the others
_KEYFRAME_PROPS = (  # handle types first: a type of AUTO would overwrite the handles that follow
    "handle_left_type",
    "handle_right_type",
    "interpolation",
    "easing",
    "back",
    "amplitude",
    "period",
    "type",
    "co",
    "handle_left",
    "handle_right",
)
_FCURVE_PROPS = ("extrapolation", "mute", "hide", "lock", "color_mode", "color", "auto_smoothing")


def _modifier_path(path: str) -> tuple[str, str, Callable[[str], str]] | None:
    """(address, identifier, rebuild) for a path that addresses one input of a Geometry Nodes modifier, where
    `rebuild(identifier)` is the same path for another identifier. Both forms of 5.2 are read:
    `modifiers["Easy Text"].properties.inputs.Socket_7.value` (also `.use_attribute`, `.attribute_name`, one
    component as `.value[1]`) and the ID-property form `modifiers["Easy Text"]["Socket_7"]` (also
    `"Socket_7_use_attribute"`, `"Socket_7_attribute_name"`, a component as `["Socket_7"][1]`); the modifier
    is given by name or by index. None for any other path."""
    head = _MODIFIER_ADDRESS.fullmatch(path)
    if head is None:
        return None
    address, rest = head.groups()
    parsed = _input_path(rest)
    if parsed is None:
        return None
    identifier, rebuild = parsed
    return address, identifier, lambda new_identifier: address + rebuild(new_identifier)


def _input_path(rest: str) -> tuple[str, Callable[[str], str]] | None:
    """(identifier, rebuild) for what follows the `modifiers[...]` part of a path to one input, else None."""
    dotted = _INPUT_DOTTED.fullmatch(rest)
    if dotted is not None:
        tail = dotted.group(2)
        return dotted.group(1), lambda identifier: f".properties.inputs.{identifier}{tail}"
    keyed = _INPUT_KEYED.fullmatch(rest)
    if keyed is not None:
        key, component = keyed.group(1), keyed.group(2) or ""
        suffix = next((s for s in _KEY_SUFFIXES if key.endswith(s)), "")
        return key[: len(key) - len(suffix)], lambda identifier: f'["{identifier}{suffix}"]{component}'
    return None


def _looks_like_input(rest: str) -> bool:
    """True for what follows `modifiers[...]` when it reaches into the modifier's inputs in a form that
    `_input_path` does not read (a sliced vector, a nested property): carrying it blind would be a guess."""
    return rest.startswith((".properties", '["'))


def _linked(holder) -> bpy.types.Library | None:
    """The library of the data-block that holds an F-curve or a driver target, if it is linked."""
    return getattr(getattr(holder, "id_data", None), "library", None)


def _modifier_at(ob: bpy.types.Object, address: str):
    """The modifier of `ob` that the `modifiers[...]` part of a path names, or None."""
    inner = address[len("modifiers[") : -1]
    if inner.isdigit():
        return ob.modifiers[int(inner)] if int(inner) < len(ob.modifiers) else None
    return ob.modifiers.get(bpy.utils.unescape_identifier(inner[1:-1]))


def _node_input_path(path: str, tree: bpy.types.NodeTree | None = None) -> tuple[str, int, Callable] | None:
    """(node name, input index, rebuild) for a path to an input of a node in a node tree
    (`nodes["Text Settings"].inputs[5].default_value`; a node given by index, `nodes[3]`, is looked up in
    `tree` and rebuilt by name), else None."""
    found = _NODE_INPUT.fullmatch(path)
    if found is None:
        return None
    node, index, tail = found.groups()
    if node.isdigit():
        if tree is None or int(node) >= len(tree.nodes):
            return None
        name = tree.nodes[int(node)].name
    else:
        name = bpy.utils.unescape_identifier(node[1:-1])
    return name, int(index), lambda node, index: f'nodes["{bpy.utils.escape_identifier(node)}"].inputs[{index}]{tail}'


def _menu_inputs(tree: bpy.types.NodeTree) -> set[str]:
    """The names of a group's menu inputs."""
    return {
        item.name
        for item in tree.interface.items_tree
        if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.socket_type == _MENU_SOCKET
    }


def _panel_menus(tree: bpy.types.NodeTree) -> set[tuple[str, str, int]]:
    """The keys of `_panel_positions` whose socket is a menu."""
    found = set()
    for node in tree.nodes:
        if node.type != "GROUP" or node.node_tree is None:
            continue
        seen: dict[str, int] = {}
        for sock in node.inputs:
            occurrence = seen.get(sock.name, 0)
            seen[sock.name] = occurrence + 1
            if sock.bl_idname == _MENU_SOCKET:
                found.add((node.name, sock.name, occurrence))
    return found


def _holds_group(user: bpy.types.ID, tree: bpy.types.NodeTree) -> bool:
    """True when `user` has `tree` as a node group: in a group node of its node tree, or in a modifier. A
    driver that only reads the tree does not count."""
    inner = user if isinstance(user, bpy.types.NodeTree) else getattr(user, "node_tree", None)
    nodes = inner.nodes if inner is not None else ()
    if any(getattr(node, "node_tree", None) == tree for node in nodes):
        return True
    return any(getattr(mod, "node_group", None) == tree for mod in getattr(user, "modifiers", ()))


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


class _Carry:
    """Keyframes and drivers that use Easy Text inputs: noted before the groups are replaced (`__init__`), checked
    against the new groups once they are in (`missing`), rewritten after the values are back (`carry`).

    Every F-curve of the file is read, wherever its action is (assigned, in an NLA strip, inside a meta strip,
    without a user), and every driver (on an input, or reading one through a variable). A modifier path is
    attributed to the Easy Text modifiers it fits among the slot's users, or among all of them when the slot has
    none; the control panel's paths are attributed to the panel tree. What cannot be carried goes to `stops`."""

    def __init__(self, mods: list, old: list[bpy.types.NodeTree]):
        self.mods = mods
        self.old_uids = {tree.session_uid for tree in old}
        self.panel = next((tree for tree in old if tree.name == assets.PANEL_GROUP), None)
        self.names_of = {  # old group -> {identifier: input name}
            tree.session_uid: {identifier: name for name, identifier in (tree.get(rigs.SOCKET_MAP_KEY) or {}).items()}
            for tree in old
        }
        self.positions = _panel_positions(self.panel) if self.panel is not None else {}
        self.menus = {tree.session_uid: _menu_inputs(tree) for tree in old}  # old group -> its menu inputs
        self.panel_menus = _panel_menus(self.panel) if self.panel is not None else set()
        self.needs: dict[int, set[str]] = collections.defaultdict(set)  # old group -> input names to find again
        self.panel_keys: set[tuple[str, str, int]] = set()
        self.stops: list[str] = []
        self.paths: list = []  # (holder, old group, input name, rebuild): F-curves and driver targets on modifiers
        self.panel_paths: list = []  # (holder, key, rebuild): F-curves and driver targets on the panel
        self.panel_drivers: list = []  # (driver F-curve on the old panel, key, rebuild)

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
                    what = f"a driver on {owner.name!r}"
                    if owner.session_uid in self.old_uids:
                        if owner == self.panel:
                            parsed = _node_input_path(fcurve.data_path, self.panel)
                            key = self.positions.get((parsed[0], parsed[1])) if parsed is not None else None
                            if key is None:
                                self.stops.append(
                                    f"a driver on the control panel's {fcurve.data_path!r} (only an input of one of "
                                    f"the panel's nodes can be carried over)"
                                )
                            elif key in self.panel_menus:
                                self.stops.append(self._menu_stop(what, f"{key[1]!r} of {key[0]}"))
                            else:
                                self.panel_keys.add(key)
                                self.panel_drivers.append((fcurve, key, parsed[2]))
                        else:
                            self.stops.append(f"a driver inside the Easy Text group {owner.name!r}")
                    else:
                        self._note(fcurve, fcurve.data_path, [owner], what)
                    for variable in fcurve.driver.variables:
                        for target in variable.targets:
                            source = target.id
                            if source is None:
                                continue
                            if source.session_uid in self.old_uids:
                                if source != self.panel:
                                    self.stops.append(f"{what} reads the group {source.name!r}")
                                else:
                                    self._note_panel(target, target.data_path, what, certain=True)
                            else:
                                self._note(target, target.data_path, [source], what)
        for tree in old:
            data = tree.animation_data
            if data is None:
                continue
            if tree != self.panel:
                if data.action is not None or len(data.nla_tracks) or len(data.drivers):
                    self.stops.append(f"animation inside the Easy Text group {tree.name!r}")
                continue
            if data.use_tweak_mode:
                self.stops.append("the control panel's animation is in Tweak Mode (leave it in the NLA editor first)")
            for track in data.nla_tracks:
                for strip in track.strips:
                    if strip.type != "CLIP":
                        self.stops.append(
                            f"the {strip.type.lower()} strip {strip.name!r} on the control panel's animation "
                            f"(only action strips can be rebuilt: split it in the NLA editor first)"
                        )
                    elif strip.action is None:
                        self.stops.append(f"the strip {strip.name!r} on the control panel's animation has no action")
                    elif any(fcurve.modifiers for fcurve in strip.fcurves):
                        self.stops.append(
                            f"an F-curve modifier on the influence or time of the strip {strip.name!r} on the "
                            f"control panel's animation"
                        )
        self.kept_uids: set[int] = set()
        if self.panel is not None:
            kept = self._panel_kept()
            if kept and self.panel.animation_data is not None:
                self.stops.append(
                    f"the control panel's animation while {', '.join(kept)} still uses the old control panel"
                )
        self.stops = sorted(set(self.stops))

    def _panel_kept(self) -> list[str]:
        """Users of the old panel tree that the update leaves on it: a node tree of the user with a group node
        on the panel, a linked object with a modifier on it. The texts move to the new tree, and a driver that
        only reads the panel moves with it; a user's tree that holds the panel is kept even when it also has
        such a driver, and its drivers keep reading the old panel."""
        moving = {ob.session_uid for ob, _mod in self.mods}
        users = bpy.data.user_map(subset=[self.panel])[self.panel]
        self.kept_uids = {
            user.session_uid
            for user in users
            if not isinstance(user, _UI_USERS)
            and user.session_uid not in self.old_uids
            and user.session_uid not in moving
            and _holds_group(user, self.panel)
        }
        return sorted(user.name for user in users if user.session_uid in self.kept_uids)

    @staticmethod
    def _menu_stop(what: str, which: str) -> str:
        return (
            f"{what} keys the menu input {which} (a menu option is stored as a number that a version may change: "
            f"remove the keyframes or the driver and set the option after the update)"
        )

    def _note(self, holder, path: str, users: list, what: str) -> None:
        """A path on an object: noted when it addresses an input of an Easy Text modifier of a user (or of any
        text when the action has no user); when the panel is among the users, as a panel path. A stop when the
        path cannot be carried: it is linked, it reaches into the inputs in a form the update does not read, it
        keys a menu, or the same F-curve also serves a text that keeps its group."""
        if self.panel is not None and (not users or self.panel in users):
            if self._note_panel(holder, path, what, certain=self.panel in users):
                return  # the panel's own paths; an action without a user is read as the panel's when its path fits
        head = _MODIFIER_ADDRESS.fullmatch(path)
        if head is None:
            return
        address, rest = head.groups()
        texts = [(ob, mod) for ob, mod in self.mods if (not users or ob in users) and _modifier_at(ob, address) == mod]
        if not texts:
            return
        parsed = _input_path(rest)
        if parsed is None:
            if _looks_like_input(rest):
                self.stops.append(f"{what} uses the path {path!r}, which the update cannot read")
            return
        identifier, rebuild = parsed
        hits = {}  # old group -> input name, over the modifiers the path fits
        for _ob, mod in texts:
            name = self.names_of[mod.node_group.session_uid].get(identifier)
            if name is not None:
                hits[mod.node_group.session_uid] = name
        if not hits:
            return
        library = _linked(holder)
        if library is not None:
            self.stops.append(f"{what} is linked from {library.filepath!r} (make it local first)")
            return
        for user in users:  # the same F-curve on a text that keeps its group: one path cannot fit both
            if not isinstance(user, bpy.types.Object) or any(user == ob for ob, _mod in texts):
                continue
            other = _modifier_at(user, address)
            group = getattr(other, "node_group", None)
            if group is not None and group.session_uid not in self.old_uids:
                self.stops.append(
                    f"{what} animates {identifier} of {user.name!r} too, whose group {group.name!r} is not updated "
                    f"(give that text its own action)"
                )
                return
        if len(hits) > 1:
            self.stops.append(f"{what} animates {identifier} of texts that use different Easy Text groups")
            return
        ((uid, name),) = hits.items()
        if name in self.menus.get(uid, ()) and not isinstance(holder, bpy.types.DriverTarget):
            self.stops.append(self._menu_stop(what, f"{name!r} of {texts[0][0].name}"))
            return
        self.needs[uid].add(name)
        self.paths.append((holder, uid, name, lambda identifier, _r=rebuild: address + _r(identifier)))

    def _note_panel(self, holder, path: str, what: str, *, certain: bool) -> bool:
        """A path on the control panel. True when it was taken (noted or made a stop); False when it does not
        read as the panel's and `certain` is not set (an action without a user may belong to anything)."""
        parsed = _node_input_path(path, self.panel)
        key = self.positions.get((parsed[0], parsed[1])) if parsed is not None else None
        if key is None:
            if certain:
                self.stops.append(
                    f"{what} uses the path {path!r} on the control panel (only an input of one of the panel's nodes "
                    f"can be carried over)"
                )
            return certain
        if key in self.panel_menus and not isinstance(holder, bpy.types.DriverTarget):
            self.stops.append(self._menu_stop(what, f"{key[1]!r} of {key[0]} on the control panel"))
            return True
        library = _linked(holder)
        if library is not None:
            self.stops.append(f"{what} is linked from {library.filepath!r} (make it local first)")
            return True
        self.panel_keys.add(key)
        self.panel_paths.append((holder, key, parsed[2]))
        return True

    def missing(self, new: dict[str, bpy.types.NodeTree], names: dict[int, str]) -> list[str]:
        """The animated inputs the new groups do not have. A group the new version lacks keeps its old tree, so
        its animation stays as it is."""
        gone = []
        for uid, wanted in self.needs.items():
            tree = new.get(names[uid])
            if tree is None:
                continue
            fresh = tree.get(rigs.SOCKET_MAP_KEY) or {}
            gone += [f"{name!r} of {names[uid]}" for name in sorted(wanted) if name not in fresh]
        if self.panel_keys and assets.PANEL_GROUP in new:
            keys = set(_panel_positions(new[assets.PANEL_GROUP]).values())
            gone += [f"{name!r} of {node} on the control panel" for node, name, _n in sorted(self.panel_keys - keys)]
        return gone

    def move_panel_animation(self, new: dict[str, bpy.types.NodeTree]) -> int:
        """The control panel's animation data, rebuilt on the new panel tree with its drivers on their new
        paths. Runs while the texts still use the old groups: what can refuse here (the placement of an NLA
        strip) refuses before the file has changed. Returns how many driver paths were rewritten."""
        panel = new.get(assets.PANEL_GROUP) if self.panel is not None else None
        if panel is None or self.panel.animation_data is None:
            return 0
        index_of = {key: index for (_node, index), key in _panel_positions(panel).items()}
        rewritten = {}  # (data path, array index) of a driver on the old panel -> its path on the new one
        for fcurve, key, rebuild in self.panel_drivers:
            if key in index_of:
                rewritten[(fcurve.data_path, fcurve.array_index)] = rebuild(key[0], index_of[key])
        _move_animation(self.panel, panel, rewritten)
        return len(rewritten)

    def carry(self, new: dict[str, bpy.types.NodeTree], names: dict[int, str]) -> int:
        """Rewrite every noted path for the new groups and point the drivers that read the control panel at the
        new panel tree. Nothing here can refuse. Returns how many paths were rewritten."""
        count = 0
        for holder, uid, name, rebuild in self.paths:
            tree = new.get(names[uid])
            identifier = (tree.get(rigs.SOCKET_MAP_KEY) or {}).get(name) if tree is not None else None
            if identifier is not None:
                holder.data_path = rebuild(identifier)
                count += 1
        panel = new.get(assets.PANEL_GROUP) if self.panel is not None else None
        if panel is None:
            return count
        index_of = {key: index for (_node, index), key in _panel_positions(panel).items()}
        for holder, key, rebuild in self.panel_paths:
            if isinstance(holder, bpy.types.DriverTarget):
                if holder.id_data.session_uid in self.kept_uids:
                    continue  # its owner keeps the old panel: it goes on reading that one
                holder.id = panel
            if key in index_of:
                holder.data_path = rebuild(key[0], index_of[key])
                count += 1
        return count


def _copy_fcurve(source: bpy.types.FCurve, target: bpy.types.FCurve) -> None:
    """The keyframes and settings of one F-curve onto another (an NLA strip's influence or time curve)."""
    for prop in _FCURVE_PROPS:
        setattr(target, prop, getattr(source, prop))
    points = target.keyframe_points
    points.clear()
    points.add(len(source.keyframe_points))
    for before, after in zip(source.keyframe_points, points, strict=True):
        for prop in _KEYFRAME_PROPS:
            setattr(after, prop, getattr(before, prop))
    target.update()


def _move_animation(source_tree: bpy.types.NodeTree, target_tree: bpy.types.NodeTree, paths: dict) -> None:
    """The animation data of one node tree onto another: the action with its slot, the NLA switches, the tracks
    with their action strips (with keyed influence and time), the solo track, the drivers (`paths` gives a
    driver's new data path by its old data path and array index). A strip is made at the whole frame at or
    after its start, where the strip before it leaves room, and then moved to its exact frames; the API takes
    whole frames only, and rounding down could land on the strip before."""
    source = source_tree.animation_data
    if source is None:
        return
    target = target_tree.animation_data_create()
    if source.action is not None:
        target.action = source.action
        if source.action_slot is not None:
            target.action_slot = source.action_slot
    for attr in ("action_extrapolation", "action_blend_type", "action_influence", "use_nla", "use_pin"):
        setattr(target, attr, getattr(source, attr))
    solo = None
    for track in source.nla_tracks:
        new_track = target.nla_tracks.new()
        for prop in _TRACK_PROPS:
            setattr(new_track, prop, getattr(track, prop))
        if track.is_solo:
            solo = new_track
        for strip in track.strips:
            new_strip = new_track.strips.new(strip.name, math.ceil(strip.frame_start), strip.action)
            new_strip.frame_end = max(new_strip.frame_end, strip.frame_end)  # room for the range before scaling
            for prop in _STRIP_PROPS:
                setattr(new_strip, prop, getattr(strip, prop))
            for fcurve in strip.fcurves:  # made by Blender when the influence or time was switched to animated
                copy = new_strip.fcurves.find(fcurve.data_path, index=fcurve.array_index)
                if copy is not None:
                    _copy_fcurve(fcurve, copy)
    if solo is not None:
        solo.is_solo = True
    for driver in source.drivers:
        copy = target.drivers.from_existing(src_driver=driver)
        new_path = paths.get((driver.data_path, driver.array_index))
        if new_path is not None:
            copy.data_path = new_path
    target_tree.update_tag()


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

    Returns a report: `version`, `groups` (how many were replaced), `carried` (values carried over), `animated`
    (F-curve and driver paths rewritten), `lost` (what could not be carried over), `kept` (what still uses old
    groups), `notes` (old notes kept as texts) and `copies` (older copies of Easy Text groups, left as they are).
    Raises `UpdateError` before anything is changed."""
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
    carry = _Carry(mods, old)
    if carry.stops:
        raise UpdateError(f"Not carried over by the update: {'; '.join(carry.stops)}")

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

    def step_out() -> None:  # the new groups step out again: the file is as it was
        bpy.data.batch_remove(assets.arrivals("node_groups", known))
        for kind in ("materials", "fonts", "texts"):
            bpy.data.batch_remove([item for item in assets.arrivals(kind, known) if item.users == 0])
        for tree in old:
            tree.name = names[tree.session_uid]

    try:
        with bpy.data.libraries.load(str(asset), link=False) as (_source, target):
            target.node_groups = top
    except Exception as exc:
        step_out()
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

    gone = carry.missing(new, names)
    if gone:
        step_out()
        raise UpdateError(
            f"Keyframes or drivers animate inputs that Easy Text {addon_version()} does not have: {', '.join(gone)}"
        )
    try:
        animated = carry.move_panel_animation(new)
    except Exception as exc:  # a strip that found no room, a value the API refused: nothing has changed yet
        step_out()
        raise UpdateError(f"The control panel's animation could not be rebuilt on the new panel: {exc}") from exc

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
    animated += carry.carry(new, names)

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
        "animated": animated,
        "lost": lost,
        "kept": kept,
        "notes": kept_notes,
        "copies": copies,
    }
