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
- An older numbered copy of the control panel ("Easy Text.001") that a text uses is updated like the panel
  itself: it gets its own copy of the new panel under its name. What the panel's animation functions do not carry
  exactly (`_animation_gap`) and what is in doubt (`_Carry.doubts`) stops the update for a copy. A copy whose
  nodes or links the user changed (`_edits`) is left as it is and named in the report.
- Panels that share an action part when their paths part: a tree that stays keeps the action as it is, the
  moving one gets its own copy of it (`_Carry._rewrite_actions`).
- Other copies of Easy Text groups (a numbered name) are left as they are.
- The modules inside the Easy Text groups ("FN Deform") carry no socket map. They are the groups of the bundled
  names that the replaced groups stand on (`_old_modules`): an old one that nothing uses any more goes and the new
  one takes its name; one that the user's own trees use, or that has a fake user, stays as it is, next to the new
  one under a number. Animation inside one stops the update. A group that only has the name of a module is the
  user's and is not touched.
- Changes made inside the Easy Text groups themselves are replaced with the groups.
- A menu option that a version renamed is carried over through `RENAMED_OPTIONS` (the old option becomes the new
  one, with the companion inputs it needs); an option that is not in that table is lost and reported.
- The input Number Duration was named Duration up to 3.0.30, like the one of the animation, and is found by its
  place in the old groups (`_input_names`). On ET Text Mesh the animation's Duration ran the number then, so there a
  Number text takes its value, keyframes and driver for Number Duration too (`_Carry.counting`): it counts as it
  did. Keyframes or a driver on the input that did nothing stop the update. On the control panel each of the two
  had its own effect: both are carried as they are."""

from __future__ import annotations

import collections
import contextlib
import pathlib
import re
from collections.abc import Callable, Iterator

import bpy

from . import assets, freeze, rigs
from .assets import VERSION_KEY, addon_version, built, group_version, is_outdated

__all__ = [
    "OLD_SUFFIX",
    "RENAMED_OPTIONS",
    "VERSION_KEY",
    "NotRestored",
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


NUMBER_DURATION = "Number Duration"


class UpdateError(RuntimeError):
    """The update did not start or stepped back; the file is as it was."""


class NotRestored(RuntimeError):
    """The update stopped and the step back could not put everything back: only Undo brings the file back."""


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


def _input_names(tree: bpy.types.NodeTree) -> dict[str, str]:
    """{input name: identifier} of an Easy Text group, by the names of this version. Up to 3.0.30 the Duration of
    the number, next to Start Frame, had the name of the animation's."""
    names = dict(tree.get(rigs.SOCKET_MAP_KEY) or {})
    if NUMBER_DURATION in names:
        return names
    for item in tree.interface.items_tree:
        if item.item_type != "SOCKET" or item.in_out != "INPUT" or item.name != "Duration" or item.parent is None:
            continue
        if any(other.item_type == "SOCKET" and other.name == "Start Frame" for other in item.parent.interface_items):
            if names.get("Duration") == item.identifier:
                del names["Duration"]
            names[NUMBER_DURATION] = item.identifier
    return names


def _animation_ran_number(tree: bpy.types.NodeTree) -> bool:
    """True for an ET Text Mesh that has both inputs under the one name: the animation's fed the number too."""
    names = _input_names(tree)
    return {"Duration", NUMBER_DURATION} <= names.keys() and NUMBER_DURATION not in tree[rigs.SOCKET_MAP_KEY]


def _socket_names(node: bpy.types.Node) -> list[str]:
    """The names of a group node's inputs, by the names of this version."""
    number = _input_names(node.node_tree).get(NUMBER_DURATION)
    return [NUMBER_DURATION if sock.identifier == number else sock.name for sock in node.inputs]


_SLOT_SOURCE = ("type", "attribute_name", "layer_name")  # where an input reads from: its value, an attribute, a layer


def _modifier_values(mod: bpy.types.NodesModifier) -> dict[str, tuple]:
    """{input name: (value, {setting of _SLOT_SOURCE: its value})} of a modifier, by the logical names of its group.
    Geometry and closure inputs (ET Effect has them) are slots without a value: there is nothing to carry."""
    found = {}
    for name, identifier in _input_names(mod.node_group).items():
        slot = getattr(mod.properties.inputs, identifier, None)
        if hasattr(slot, "value"):
            source = {setting: getattr(slot, setting) for setting in _SLOT_SOURCE if hasattr(slot, setting)}
            found[name] = (_plain(slot.value), source)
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


def _set_slot(slot, value, source: dict[str, str]) -> None:
    """Raises if the input cannot read from there any more (an attribute, for an input that takes one value)."""
    slot.value = value
    for setting, name in source.items():
        if hasattr(slot, setting):
            setattr(slot, setting, name)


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
            value, source = old[name]
            renamed = _renamed(name, value)
            if renamed is not None:
                value, with_values = renamed
                companions.update(with_values)
            try:
                _set_slot(slot, value, source)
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
        for name, sock in zip(_socket_names(node), node.inputs, strict=True):
            occurrence = seen.get(name, 0)
            seen[name] = occurrence + 1
            if not sock.is_linked and hasattr(sock, "default_value"):
                yield (node.name, name, occurrence), sock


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
        for index, name in enumerate(_socket_names(node)):
            occurrence = seen.get(name, 0)
            seen[name] = occurrence + 1
            found[(node.name, index)] = (node.name, name, occurrence)
    return found


def _slot_users(channelbag) -> list[bpy.types.ID]:
    slot = getattr(channelbag, "slot", None)
    return list(slot.users()) if slot is not None else []


_NUMBERED_OR_OLD = re.compile(r"(\.old|\.\d{3})+$")


def _links(tree: bpy.types.NodeTree) -> dict[tuple, str]:
    """{link: the node it goes to}, each link by the names of its nodes and sockets."""
    return {
        (li.from_node.name, li.from_socket.name, li.to_node.name, li.to_socket.name, li.is_muted): li.to_node.name
        for li in tree.links
    }


def _content(tree: bpy.types.NodeTree) -> tuple:
    """What a node group computes, to compare two groups of one version: nodes with their own settings and
    values, links, and the same of the groups inside. Data-blocks count by name without number."""

    def plain(value):
        return (type(value).__name__, assets.base_name(value)) if isinstance(value, bpy.types.ID) else _plain(value)

    nodes = []
    for node in tree.nodes:
        settings = [
            (prop.identifier, plain(getattr(node, prop.identifier)))
            for prop in node.bl_rna.properties
            if prop.identifier not in bpy.types.Node.bl_rna.properties
            and prop.type in {"BOOLEAN", "INT", "FLOAT", "STRING", "ENUM"}
        ]
        values = [
            (sock.identifier, plain(sock.default_value))
            for sock in node.inputs
            if not sock.is_linked and hasattr(sock, "default_value")
        ]
        inner = _content(node.node_tree) if node.type == "GROUP" and node.node_tree is not None else None
        nodes.append((node.name, node.bl_idname, node.mute, settings, values, inner))
    return sorted(nodes, key=lambda item: item[0]), sorted(_links(tree))


def _edits(tree: bpy.types.NodeTree, template: bpy.types.NodeTree) -> list[str]:
    """What the user changed in the structure of a control-panel copy, compared with a control panel. Every
    version up to now has the same nodes and links in its panel, `update_check.check_panel_copies` fails for a
    version that has not."""
    own = {node.name: node for node in tree.nodes}
    built_in = {node.name: node for node in template.nodes}
    found = [f"node {name!r} added" for name in sorted(own.keys() - built_in.keys())]
    found += [f"node {name!r} removed" for name in sorted(built_in.keys() - own.keys())]
    links, built_links = _links(tree), _links(template)
    found += [f"link into {name!r} added" for name in sorted({links[key] for key in links.keys() - built_links.keys()})]
    found += [
        f"link into {name!r} removed"
        for name in sorted({built_links[key] for key in built_links.keys() - links.keys()} & own.keys())
    ]
    for name in sorted(own.keys() & built_in.keys()):
        node, reference = own[name], built_in[name]
        if node.bl_idname != reference.bl_idname:
            found.append(f"node {name!r} is another node")
            continue
        if node.mute != reference.mute:
            found.append(f"node {name!r} is {'muted' if node.mute else 'not muted'}")
        if node.type != "GROUP":
            continue
        group = node.node_tree
        if group is None or not built(group):
            same = False
        else:
            same = _NUMBERED_OR_OLD.sub("", group.name) == _NUMBERED_OR_OLD.sub("", reference.node_tree.name)
            # a numbered group is a second append of the same version, or a copy the user changed
            peer = bpy.data.node_groups.get(assets.base_name(group))
            if same and peer is not None and peer != group and group_version(peer) == group_version(group):
                same = _content(peer) == _content(group)
        if not same:
            found.append(f"node {name!r} uses {group.name if group is not None else 'no group'!r}")
    return found


def _animated(tree: bpy.types.NodeTree) -> bool:
    data = tree.animation_data
    return data is not None and bool(data.action is not None or len(data.nla_tracks) or len(data.drivers))


class _Carry:
    """Keyframes and drivers that use Easy Text inputs: noted before the groups are replaced (`__init__`), checked
    against the new groups once they are in (`missing`, `doubts`), rewritten after the values are back (`carry`);
    `undo` and `actions` tell the step back what that changed and added.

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
        self.slots: dict[tuple[int, int], dict] = {}  # (action, slot handle) -> the slot that animates panels
        self.labels = {
            uid: "the control panel" if uid not in self.copies else f"the control panel copy {tree.name!r}"
            for uid, tree in self.panels.items()
        }
        self.names_of = {  # old group -> {identifier: input name}
            tree.session_uid: {identifier: name for name, identifier in _input_names(tree).items()} for tree in old
        }
        self.positions = {uid: _panel_positions(tree) for uid, tree in self.panels.items()}
        self.needs: dict[int, set[str]] = collections.defaultdict(set)  # old group -> input names to find again
        self.panel_keys: dict[int, set[tuple[str, str, int]]] = collections.defaultdict(set)  # by panel
        self.stops: list[str] = []
        self.paths: list = []  # (holder, old group, input name, rebuild): F-curves and driver targets on modifiers
        self.panel_paths: list = []  # (holder, panel, key, rebuild): driver targets, F-curves without a user
        self.panel_pointers: list = []  # (driver target, panel): they point at a panel with another path
        self.panel_drivers: list = []  # (driver F-curve on an old panel, panel, key or None, rebuild or None)
        self.loose: list = []  # (F-curve, key or None, rebuild, text): no user, and no panel it surely belongs to
        self.number_curves: list = []  # (F-curve or driver, input name, its modifiers, old group, rebuild)
        self.added: list = []  # (collection, F-curve or driver) that `share_durations` made
        self.undo: list = []  # (holder, attribute, value) before `carry`
        self.actions: list[bpy.types.Action] = []  # the copies of actions that `carry` made

        for action in bpy.data.actions:
            for layer in action.layers:
                for strip in layer.strips:
                    for channelbag in getattr(strip, "channelbags", ()):
                        users = _slot_users(channelbag)
                        if any(user.session_uid in self.panels for user in users):
                            self._note_slot(action, channelbag, users)
                            continue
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
                                elif not self._note_panel(target, target.data_path, source.session_uid):
                                    self.panel_pointers.append((target, source.session_uid))
                            else:
                                self._note(target, target.data_path, [source], f"driver on {owner.name!r}")
                                self._note_through(source, target.data_path, owner)
        for tree in old:
            data = tree.animation_data
            if data is None:
                continue
            if tree.session_uid not in self.panels:
                if _animated(tree):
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
        # the texts whose number runs, now or by keyframes on Source, over the Duration of the animation
        by_source = [mod for _curve, name, found, *_rest in self.number_curves if name == "Source" for mod in found]
        self.counting = [
            mod
            for _ob, mod in mods
            if _animation_ran_number(mod.node_group)
            and (mod in by_source or _modifier_values(mod)["Source"][0] == "Number")
        ]
        self.stops += [
            f"keyframes or a driver on the Duration in the panel Number of {mod.id_data.name!r}, which had no effect "
            "(delete them first)"
            for _curve, name, curve_mods, *_rest in self.number_curves
            if name == NUMBER_DURATION
            for mod in curve_mods
            if mod in self.counting
        ]
        self.stops = sorted(set(self.stops))

    def values(self, mod: bpy.types.NodesModifier) -> dict[str, tuple]:
        """The values of an old modifier that give the same text on the new group."""
        found = _modifier_values(mod)
        if mod in self.counting:
            found[NUMBER_DURATION] = found["Duration"]
        return found

    def _panel_kept(self, panel: bpy.types.NodeTree) -> list[str]:
        """Users of an old panel tree that the update leaves on it (a node tree of the user): the texts move to
        the new tree, and so do the drivers that read the panel."""
        uid = panel.session_uid
        moving = {ob.session_uid for ob, _mod in self.mods}
        moving |= {
            holder.id_data.session_uid
            for holder, panel_uid, _key, _rebuild in self.panel_paths
            if uid == panel_uid and hasattr(holder, "id_data")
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
        text when the action has no user)."""
        if not users and self._note_loose(holder, path, what):
            return  # an action without a user is read as the panel's when its path fits
        parsed = _modifier_path(path)
        if parsed is None:
            return
        address, identifier, rebuild = parsed
        hits, hit_mods = {}, []  # old group -> input name, over the modifiers the path fits
        for ob, mod in self.mods:
            if (users and ob not in users) or _modifier_at(ob, address) != mod:
                continue
            name = self.names_of[mod.node_group.session_uid].get(identifier)
            if name is not None:
                hits[mod.node_group.session_uid] = name
                hit_mods.append(mod)
        if not hits:
            return
        if len(hits) > 1:
            self.stops.append(f"{what} animates {identifier} of texts that use different Easy Text groups")
            return
        ((uid, name),) = hits.items()
        self.needs[uid].add(name)
        self.paths.append((holder, uid, name, rebuild))
        # an action without a user plays nothing: it says nothing about a text and its keyframes stay as they are
        if users and isinstance(holder, bpy.types.FCurve) and name in ("Source", "Duration", NUMBER_DURATION):
            self.number_curves.append((holder, name, hit_mods, uid, rebuild))

    def _note_slot(self, action: bpy.types.Action, channelbag, users: list) -> None:
        """An action slot that animates panels. A copy of a panel keeps the slot of its original, so several panels
        may use it, also of several versions, next to trees that stay."""
        slot = self.slots.setdefault(
            (action.session_uid, channelbag.slot.handle),
            {
                "action": action,
                "panels": [uid for uid, tree in self.panels.items() if tree in users],  # the original first
                "stays": any(user.session_uid not in self.panels for user in users),
                "curves": [],
            },
        )
        for fcurve in channelbag.fcurves:
            parsed = _node_input_path(fcurve.data_path)
            slot["curves"].append((fcurve, parsed))
            for uid in slot["panels"]:
                key = self.positions[uid].get(parsed[:2]) if parsed is not None else None
                if key is not None:
                    self.panel_keys[uid].add(key)

    def _note_loose(self, holder, path: str, what: str) -> bool:
        """The F-curve of an action without a user: it is the original panel's when its path fits; without the
        original among the replaced, it is the copies' if they agree and no up-to-date panel could own it."""
        parsed = _node_input_path(path)
        if parsed is None:
            return False
        panels = [self.original.session_uid] if self.original is not None else list(self.panels)
        keys = {self.positions[uid].get(parsed[:2]) for uid in panels}
        if not keys or keys == {None}:
            return False
        key = keys.pop() if len(keys) == 1 else None
        if key is None or self.original_stays:
            self.loose.append((holder, key, parsed[2], what))
        else:
            self.panel_keys[panels[0]].add(key)
            self.panel_paths.append((holder, panels[0], key, parsed[2]))
        return True

    def _note_panel(self, target: bpy.types.DriverTarget, path: str, uid: int) -> bool:
        """A driver that reads an input of a panel."""
        parsed = _node_input_path(path)
        key = self.positions[uid].get(parsed[:2]) if parsed is not None else None
        if key is None:
            return False
        self.panel_keys[uid].add(key)
        self.panel_paths.append((target, uid, key, parsed[2]))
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
        """What would go wrong on a copy without a word, where it is right as long as the copy is left alone: a
        driver that reads a menu whose options have other numbers now (a menu socket itself takes no keyframe and
        no driver), or that reads the copy by the place of a node."""
        if template is None:
            return []
        found = []
        for target, uid, key, _rebuild in self.panel_paths:
            if uid not in self.copies or not isinstance(target, bpy.types.DriverTarget):
                continue
            before = _menu_numbers(self.panels[uid], key)
            if before is None:
                continue
            after = _menu_numbers(template, key) or {}
            if not before or any(after.get(number) != option for number, option in before.items()):
                found.append(f"a driver that reads the menu {key[1]!r} of {self.labels[uid]}, whose options changed")
        for target, uid in self.panel_pointers:
            if uid in self.copies and _BY_NUMBER.search(re.sub(r"\[\d+\]$", "", target.data_path)):
                found.append(
                    f"a driver on {target.id_data.name!r} reads {self.labels[uid]} by number: {target.data_path}"
                )
        return sorted(set(found))

    def _set(self, holder, attribute: str, value) -> None:
        self.undo.append((holder, attribute, getattr(holder, attribute)))
        setattr(holder, attribute, value)

    def _rewrite_actions(self, moving: set[int], index_of: dict) -> tuple[int, dict[int, dict]]:
        """The F-curves of the panels in `moving`, for their new trees. A slot is rewritten in place when all its
        users move and agree on the new paths. Where they do not, a tree that stays (or needs no change, else the
        original) keeps the action, and every other group of panels that agree gets a copy of the action with that
        slot. Returns how many F-curves were carried and {panel: {(action, slot handle): its own action}}."""
        count, own = 0, {uid: {} for uid in moving}
        positions = {(key[0], index) for key, index in index_of.items()}
        for (action_uid, handle), slot in self.slots.items():
            curves = slot["curves"]
            as_is = tuple((fcurve.data_path, fcurve.mute) for fcurve, _parsed in curves)
            plans: dict[tuple, list[int]] = {}  # (new path, mute) of every F-curve -> the panels that need it
            for uid in slot["panels"]:
                plan, keyed = [], 0
                for (_fcurve, parsed), (path, mute) in zip(curves, as_is, strict=True):
                    key = self.positions[uid].get(parsed[:2]) if parsed is not None else None
                    if key in index_of:
                        path = parsed[2](key[0], index_of[key])
                        keyed += 1
                    elif key is None and parsed is not None and uid in self.copies and parsed[:2] in positions:
                        mute = True  # it reached no input of this copy and would reach one of the new tree
                    plan.append((path, mute))
                if uid not in moving:
                    plan = list(as_is)
                if tuple(plan) not in plans:
                    count += keyed
                plans.setdefault(tuple(plan), []).append(uid)
            taken = slot["stays"] or as_is in plans
            for plan, uids in plans.items():
                if plan == as_is:
                    continue
                if not taken:
                    taken = True
                    for (fcurve, _parsed), (path, mute) in zip(curves, plan, strict=True):
                        self._set(fcurve, "data_path", path)
                        if fcurve.mute != mute:
                            self._set(fcurve, "mute", mute)
                    continue
                copy = self._own_action(slot["action"], handle, plan)
                for uid in uids:
                    own[uid][(action_uid, handle)] = copy
        return count, own

    def _own_action(self, action: bpy.types.Action, handle: int, plan: tuple) -> bpy.types.Action:
        """A copy of an action with one slot, its F-curves set to `plan`."""
        copy = action.copy()
        self.actions.append(copy)
        for slot in list(copy.slots):
            if slot.handle != handle:
                copy.slots.remove(slot)
        curves = [
            fcurve
            for layer in copy.layers
            for strip in layer.strips
            for channelbag in getattr(strip, "channelbags", ())
            if channelbag.slot_handle == handle
            for fcurve in channelbag.fcurves
        ]
        for fcurve, (path, mute) in zip(curves, plan, strict=True):
            fcurve.data_path, fcurve.mute = path, mute
        return copy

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
        keyed, own = self._rewrite_actions(set(fresh), index_of)
        count += keyed
        for holder, uid, key, rebuild in self.panel_paths:
            if uid not in fresh:
                continue
            if key in index_of:
                self._set(holder, "data_path", rebuild(key[0], index_of[key]))
                count += 1
            if isinstance(holder, bpy.types.DriverTarget):
                self._set(holder, "id", fresh[uid])
        for target, uid in self.panel_pointers:
            if uid in fresh:
                self._set(target, "id", fresh[uid])
        for uid, tree in fresh.items():
            rewritten = [
                (fcurve, rebuild(key[0], index_of[key]))
                for fcurve, owner, key, rebuild in self.panel_drivers
                if owner == uid and key in index_of and rebuild is not None
            ]
            count += len(rewritten)
            _move_animation(self.panels[uid], tree, rewritten, own[uid])
            if uid in self.copies:
                gap = _animation_gap(self.panels[uid], tree, own[uid])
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

    def share_durations(self, new: dict[str, bpy.types.NodeTree], names: dict[int, str]) -> None:
        """After `carry`: what animates the Duration of a counting text animates its Number Duration too."""
        for curve, name, mods, uid, rebuild in self.number_curves:
            if name != "Duration" or names[uid] not in new or not any(mod in self.counting for mod in mods):
                continue
            path, owner = rebuild(new[names[uid]][rigs.SOCKET_MAP_KEY][NUMBER_DURATION]), curve.id_data
            if isinstance(owner, bpy.types.Action):
                curves = next(
                    channelbag.fcurves
                    for layer in owner.layers
                    for strip in layer.strips
                    for channelbag in getattr(strip, "channelbags", ())
                    if any(item == curve for item in channelbag.fcurves)
                )
                copy = curves.new_from_fcurve(curve, data_path=path)
            else:
                curves = owner.animation_data.drivers
                copy = curves.from_existing(src_driver=curve)
                copy.data_path = path
            self.added.append((curves, copy))


def _action_for(data, own: dict) -> tuple[bpy.types.Action | None, bpy.types.ActionSlot | None]:
    """(action, slot) that animation data or an NLA strip gets on the new tree: what it has, or the tree's own
    copy of it (`own`: {(action, slot handle): copy})."""
    action, slot = data.action, data.action_slot
    copy = own.get((action.session_uid, slot.handle)) if action is not None and slot is not None else None
    if copy is None:
        return action, slot
    return copy, next(item for item in copy.slots if item.handle == slot.handle)


def _move_animation(source_tree: bpy.types.NodeTree, target_tree: bpy.types.NodeTree, paths: list, own: dict) -> None:
    """The animation data of one node tree onto another: the action with its slot, the NLA tracks with their
    action strips, the drivers (`paths`: pairs of a driver and its new data path; `own`: see `_action_for`)."""
    source = source_tree.animation_data
    if source is None:
        return
    target = target_tree.animation_data_create()
    action, slot = _action_for(source, own)
    if action is not None:
        target.action = action
        if slot is not None:
            target.action_slot = slot
    for attr in ("action_extrapolation", "action_blend_type", "action_influence"):
        setattr(target, attr, getattr(source, attr))
    for track in source.nla_tracks:
        new_track = target.nla_tracks.new()
        for prop in _TRACK_PROPS:
            setattr(new_track, prop, getattr(track, prop))
        for strip in track.strips:
            action, slot = _action_for(strip, own)
            new_strip = new_track.strips.new(strip.name, int(strip.frame_start), action)
            new_strip.frame_end = max(new_strip.frame_end, strip.frame_end)  # room for the range before scaling
            for prop in _STRIP_PROPS:
                setattr(new_strip, prop, slot if prop == "action_slot" else getattr(strip, prop))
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


def _animation_gap(source_tree: bpy.types.NodeTree, target_tree: bpy.types.NodeTree, own: dict) -> list[str]:
    """What `_move_animation` did not bring over exactly, by name."""
    source, target = source_tree.animation_data, target_tree.animation_data
    if source is None:
        return []

    def differing(old, new) -> list[str]:
        before, after = _settings(old), _settings(new)
        if "action" in before:
            before["action"], before["action_slot"] = _action_for(old, own)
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
    """The old groups that something outside of them still uses (with what they depend on), and those users. A fake
    user keeps a module; an Easy Text group has one from the append, so there it says nothing."""
    old_uids = {tree.session_uid for tree in old}
    users = bpy.data.user_map(subset=old)
    outside = {
        tree.session_uid: [u for u in users[tree] if not isinstance(u, _UI_USERS) and u.session_uid not in old_uids]
        for tree in old
    }
    needed: set[int] = set()
    todo = [tree for tree in old if outside[tree.session_uid] or (tree.use_fake_user and not built(tree))]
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


def _old_modules(old: list[bpy.types.NodeTree], bundled: set[str]) -> list[bpy.types.NodeTree]:
    """The modules the groups in `old` stand on, directly or through each other: local groups without a socket map
    under a bundled name, also with a number. The name alone is not enough: a group they do not use is the user's."""
    found: list[bpy.types.NodeTree] = []
    seen = {tree.session_uid for tree in old}
    todo = list(old)
    while todo:
        for node in todo.pop().nodes:
            tree = node.node_tree if node.type == "GROUP" else None
            if tree is None or tree.session_uid in seen:
                continue
            seen.add(tree.session_uid)
            if built(tree):
                todo.append(tree)
            elif tree.library is None and tree.override_library is None and assets.base_name(tree) in bundled:
                found.append(tree)
                todo.append(tree)
    return found


def _show_new(back: _StepBack, successors: dict[int, bpy.types.NodeTree]) -> None:
    """A pinned node editor would keep showing an old group, or nothing once that is removed: it shows the new one.
    `successors`: {session id of the old group: the new group}."""
    window_manager = bpy.context.window_manager
    for window in window_manager.windows if window_manager is not None else ():
        for area in window.screen.areas:
            space = area.spaces.active
            if area.type == "NODE_EDITOR" and space.pin and space.node_tree is not None:
                successor = successors.get(space.node_tree.session_uid)
                if successor is not None:
                    back.set(space, "node_tree", successor)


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

    def run(self) -> list[str]:
        """Put everything back; one write that fails does not keep the others from it. Returns what failed."""
        failed = []

        def attempt(what: str, step: Callable, *args) -> None:
            try:
                step(*args)
            except Exception as exc:
                failed.append(what)
                print(f"[Easy Text] step back: {what}: {exc}")

        def write(holder, attribute: str, value) -> None:
            if _plain(getattr(holder, attribute)) != value:
                setattr(holder, attribute, value)

        def write_slot(mod, kind: str, identifier: str, name: str, value) -> None:
            write(getattr(getattr(mod.properties, kind), identifier), name, value)

        def write_digest(text, digest) -> None:
            if digest is not None:
                text[assets.DIGEST_KEY] = digest
            elif assets.DIGEST_KEY in text:
                del text[assets.DIGEST_KEY]

        for curves, curve in self.carry.added:
            attempt("the animation of Number Duration", curves.remove, curve)
        for holder, attribute, value in [*reversed(self.carry.undo), *reversed(self.settings)]:
            attempt(attribute, write, holder, attribute, value)
        for mod, tree, state in self.modifiers:
            if mod.node_group == tree:
                continue
            owner = mod.id_data.name
            attempt(f"the group of {owner!r}", write, mod, "node_group", tree)
            labels = {identifier: name for name, identifier in _input_names(tree).items()}
            for kind, identifier, settings in state:
                for name, value in settings.items():
                    what = f"{labels.get(identifier, identifier)} of {owner!r}"
                    attempt(what, write_slot, mod, kind, identifier, name, value)
            mod.id_data.update_tag()
        for text, digest in self.digests:
            attempt(f"note {text.name!r}", write_digest, text, digest)
        attempt("the new groups", lambda: bpy.data.batch_remove(assets.arrivals("node_groups", self.known)))
        attempt("the copies of actions", lambda: bpy.data.batch_remove(self.carry.actions))
        for kind in ("materials", "fonts", "texts"):
            unused = [item for item in assets.arrivals(kind, self.known) if item.users == 0]
            attempt(f"new {kind}", bpy.data.batch_remove, unused)
        for tree, name in self.old:
            attempt(f"the name of {name!r}", write, tree, "name", name)
        return failed


def _panel_edits(asset: pathlib.Path, panels: list[bpy.types.NodeTree]) -> dict[str, list[str]]:
    """{name: changes} of the control-panel copies whose structure the user changed. The panel of `asset` comes in
    to compare them with and goes again."""
    if not panels:
        return {}
    known = assets.known_ids()
    try:
        with bpy.data.libraries.load(str(asset), link=False) as (_source, target):
            target.node_groups = [assets.PANEL_GROUP]
        found = {tree.name: _edits(tree, target.node_groups[0]) for tree in panels}
    except (OSError, RuntimeError) as exc:
        raise UpdateError(f"Could not read {asset.name}: {exc}") from exc
    finally:
        bpy.data.batch_remove([item for kind in assets.KINDS for item in assets.arrivals(kind, known)])
    return {name: edits for name, edits in found.items() if edits}


def update_file(asset: pathlib.Path | str | None = None) -> dict:
    """Replace the Easy Text node groups of the open file with the ones in `asset` (the bundled file by default).

    Returns a report: `version`, `groups` (how many were replaced), `panel_copies` (the names of the control
    panel's copies that were updated with them), `carried` (values carried over), `animated`
    (F-curve and driver paths rewritten), `lost` (what could not be carried over), `kept` (what still uses old
    groups), `notes` (old notes kept as texts), `copies` (copies of Easy Text groups of another version, left as
    they are), `edited_copies` (those of them whose nodes or links the user changed, with the changes) and
    `released` (how many frozen texts were released).
    Raises `UpdateError` with the file as it was: before the first change, or after a step back. Raises
    `NotRestored` when the step back could not put everything back."""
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
    panels = [tree for tree in numbered if assets.base_name(tree) == assets.PANEL_GROUP and tree.session_uid in in_use]
    newer = [tree for tree in panels if assets.version_key(group_version(tree)) > assets.version_key(addon_version())]
    # An outdated copy of the control panel that texts use is updated like the panel itself, unless it was edited.
    variants = [tree for tree in panels if is_outdated(tree)]
    edits = _panel_edits(asset, variants)
    variants = [tree for tree in variants if tree.name not in edits]
    edited_copies = [f"{name}: {', '.join(found)}" for name, found in sorted(edits.items())]
    copies = sorted(tree.name for tree in numbered if (is_outdated(tree) and tree not in variants) or tree in newer)
    left = f" (copies left as they are: {', '.join(copies)})" if copies else ""
    if edited_copies:
        left += f" (edited: {'; '.join(edited_copies)})"
    if not variants and all(tree.name.startswith(".") for tree in old):
        raise UpdateError("This file has no Easy Text node groups of its own" + left)
    newest = max((group_version(tree) for tree in old + variants), key=assets.version_key)
    if assets.version_key(newest) > assets.version_key(addon_version()):
        raise UpdateError(f"This file has node groups of Easy Text {newest}: install that version of the add-on")
    if not any(is_outdated(tree) for tree in old):  # the file's own groups stay, also under their users
        old = []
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
    modules = _old_modules(old, asset_names)
    stops = carry.stops + [f"animation inside the Easy Text group {tree.name!r}" for tree in modules if _animated(tree)]
    if stops:
        raise UpdateError(f"Not carried over by the update: {'; '.join(stops)}")

    modifier_values = [(ob, mod, names[mod.node_group.session_uid], carry.values(mod)) for ob, mod in mods]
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

    wanted = [*top, assets.PANEL_GROUP] if spare else top
    released = freeze.release_all(old)  # a bake of the old groups would not follow the new ones
    try:
        for tree in old:  # they step aside, so the new ones come in under their own names
            tree.name += OLD_SUFFIX
        try:
            with bpy.data.libraries.load(str(asset), link=False) as (_source, target):
                target.node_groups = list(wanted)  # the names in it give way to the groups
        except Exception as exc:
            raise UpdateError(f"Could not read {asset.name}: {exc}") from exc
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
        carry.share_durations(new, names)
        lost += loose

        # With the values back: a material of the old groups that has no place any more stays in the file.
        in_place = {material for tree in new.values() for material in _material_places(tree).values()}
        for _ob, mod, name, _values in modifier_values:
            if name in new:
                in_place |= {v for v, _source in _modifier_values(mod).values() if isinstance(v, bpy.types.Material)}
        for material in {material for name in new for material in places[name].values()}:
            if material is not None and material not in in_place:
                back.set(material, "use_fake_user", True)
                lost.append(f"material {material.name}")

        going = old + [tree for tree in _leftovers(variants) if tree not in old]
        arrived = {assets.base_name(tree): tree for tree in assets.arrivals("node_groups", known) if not built(tree)}
        modules = [tree for tree in modules if assets.base_name(tree) in arrived]
        going += modules
        needed, kept = _still_needed(going)
        modules = [tree for tree in modules if tree.session_uid not in needed]
        successors = {uid: new[name] for uid, name in names.items() if name in new}
        successors |= {tree.session_uid: arrived[assets.base_name(tree)] for tree in modules}
        _show_new(back, successors)
        for tree in modules:
            name = tree.name
            if name in arrived:  # the old module goes, the new one takes its name
                back.set(tree, "name", name + OLD_SUFFIX)
                back.set(arrived[name], "name", name)
    except Exception as exc:  # the new groups step out again: the file is as it was
        failed = back.run()
        if failed:
            more = " ..." if len(failed) > 5 else ""
            raise NotRestored(
                f"{str(exc).strip()}; the file was not fully restored: {', '.join(failed[:5])}{more}"
            ) from exc
        if isinstance(exc, UpdateError):
            raise
        raise UpdateError(f"The update stopped, the file is as it was: {str(exc).strip()}") from exc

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
        "edited_copies": edited_copies,
        "released": released,
    }
