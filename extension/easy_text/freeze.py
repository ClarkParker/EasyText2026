"""Freeze for playback: the finished still mesh of a text, baked, so that a frame costs its animation only.

`.ET Mesh Generation` ends in a Bake node, "Freeze". Not baked it hands the mesh on. Freeze bakes it still and
packed into the file, and Blender then computes nothing in front of it. Everything that moves sits behind it, in
`.ET Animation`, and stays live.

A bake does not follow its inputs. So the text carries a signature of everything the still mesh is made from:
the nodes in front of the Freeze node with their values and links, the inputs of the modifier that reach them,
the groups inside, and the content of the fonts and objects they name. A handler compares it after every change
and deletes the bake when it differs; an input of the animation does not reach the Freeze node and so never
counts. As the bake of the levels, this runs in a timer, because a handler must not change data itself; without
a window there are no timers, and it runs at once.

What moves in front of the Freeze node cannot be frozen: a Number text, an input with keyframes or a driver, a
profile object with animation or modifiers, a node of the user that reads the scene."""

from __future__ import annotations

import contextlib
import hashlib
import re
import threading
import traceback

import bpy
import numpy as np
from bpy.app.handlers import persistent

from . import assets, levels, rigs

KEY = "et_freeze"  # on a frozen text: the signature of what its bake was made from
NODE, NODE_GROUP = "Freeze", ".ET Mesh Generation"
CLOCK, CLOCK_GROUP = "GeometryNodeInputSceneTime", ".ET Text Source"  # its counter runs with Source on Number only
RELEASED = "Easy Text: freeze released, the text changed"
# Nodes of the user in front of the Freeze node that only compute with their inputs. Any other geometry node may
# read something that changes without a change of the text (the time, an object, the camera).
PURE = ("FunctionNode", "ShaderNode", "NodeReroute", "NodeGroupInput", "NodeGroupOutput", "NodeFrame")
PURE_GEOMETRY = {"GeometryNodeGroup", "GeometryNodeSwitch", "GeometryNodeMenuSwitch", "GeometryNodeIndexSwitch"}
SCALARS = {"BOOLEAN", "INT", "FLOAT", "STRING", "ENUM"}
NO_CONTENT = re.compile(r"active|texspace|use_auto_texspace|show_|select")  # settings that change no geometry


# ---------------------------------------------------------------------------------------------- the bake
def _bakes(mod) -> list:
    """The bakes of the Freeze nodes of a text, found by their node. One, unless the user doubled the node."""
    found = []
    for bake in mod.bakes:
        node = bake.node
        if node is not None and node.name == NODE and node.id_data.name.startswith(NODE_GROUP):
            found.append(bake)  # also in a copy of the group (".001") or an old one (".old")
    return found


def frozen(mod) -> bool:
    """True when the still mesh comes from a bake. RNA has no such property; a baked text always names its
    materials in the bake, and deleting the bake empties that list."""
    return any(len(bake.data_blocks) for bake in _bakes(mod))


def _delete(ob, mod) -> None:
    """Delete the bakes. The operator takes any text by its session id, but its poll wants an active object that
    is not hidden: a hidden text borrows an empty for that."""
    spare = bpy.data.objects.new(".easytext freeze", None) if ob.hide_viewport else None
    active = spare or ob
    try:
        with bpy.context.temp_override(object=active, active_object=active):
            for bake_id in [bake.bake_id for bake in _bakes(mod)]:
                bpy.ops.object.geometry_node_bake_delete_single(
                    "EXEC_DEFAULT", session_uid=ob.session_uid, modifier_name=mod.name, bake_id=bake_id
                )
    finally:
        if spare is not None:
            bpy.data.objects.remove(spare)


# ---------------------------------------------------------------------------------------------- the still part
def _holds(tree, targets: set[int]) -> bool:
    return tree.session_uid in targets or any(
        node.type == "GROUP" and node.node_tree is not None and _holds(node.node_tree, targets) for node in tree.nodes
    )


def _idle(node) -> set[str]:
    """The inputs of Text Source that do nothing while its Source is Text, and a frozen text has no other Source: the
    rest of its panel Number. They must not count, because in ET Text Mesh the input Duration of the animation is
    wired to the Duration of the number too."""
    if node.type != "GROUP" or node.node_tree is None or not node.node_tree.name.startswith(CLOCK_GROUP):
        return set()
    return {
        item.identifier
        for item in node.node_tree.interface.items_tree
        if item.item_type == "SOCKET" and item.name != "Source" and "Number" in item.parent.name
    }


def _still_part(mod) -> tuple[list, list, set[str]]:
    """What the Freeze node gets its mesh from, in the group of the modifier: the nodes, the links between them and
    the identifiers of the group inputs that feed them."""
    tree = mod.node_group
    targets = {bake.node.id_data.session_uid for bake in _bakes(mod)}
    into: dict[str, list] = {}
    for link in tree.links:
        into.setdefault(link.to_node.name, []).append(link)
    groups = [node for node in tree.nodes if node.type == "GROUP" and node.node_tree is not None]
    queue = [node for node in groups if node.node_tree.session_uid in targets]
    queue = queue or [node for node in groups if _holds(node.node_tree, targets)]  # the user grouped the nodes
    nodes = {node.name: node for node in queue}
    links, inputs = [], set()
    while queue:
        node = queue.pop()
        idle = _idle(node)
        for link in into.get(node.name, ()):
            if link.to_socket.identifier in idle:
                continue
            links.append(link)
            source = link.from_node
            if source.type == "GROUP_INPUT":
                inputs.add(link.from_socket.identifier)
            elif source.name not in nodes:
                nodes[source.name] = source
                queue.append(source)
    return list(nodes.values()), links, inputs


def _input_name(tree, identifier: str) -> str:
    for item in tree.interface.items_tree:
        if item.item_type == "SOCKET" and item.identifier == identifier:
            return item.name
    return identifier


def _objects(mod, nodes, inputs) -> dict[str, bpy.types.Object]:
    """The objects that the still part names, by the input that holds them. The outlines of the levels are not
    among them: the add-on writes those itself."""
    found = {}
    for identifier in inputs:
        value = getattr(getattr(mod.properties.inputs, identifier, None), "value", None)
        if isinstance(value, bpy.types.Object):
            found[_input_name(mod.node_group, identifier)] = value
    for node in nodes:
        for sock in node.inputs:
            value = None if sock.is_linked else getattr(sock, "default_value", None)
            if isinstance(value, bpy.types.Object):
                found[sock.name] = value
    return {name: ob for name, ob in found.items() if not levels._ours(ob)}


def _animated_input(ob, mod, nodes, inputs) -> str | None:
    """The name of an input of the still part that keyframes or a driver write, if there is one."""
    start = f'modifiers["{bpy.utils.escape_identifier(mod.name)}"]'
    for path in assets.animated_paths(ob):
        if path.startswith(start):
            for identifier in inputs.intersection(re.findall(r"\w+", path[len(start) :])):
                return _input_name(mod.node_group, identifier)
    for path in assets.animated_paths(mod.node_group):
        for node in nodes:
            start = f'nodes["{bpy.utils.escape_identifier(node.name)}"]'
            if path.startswith(start):
                number = re.match(r"\.inputs\[(\d+)\]", path[len(start) :])
                sock = node.inputs[int(number[1])] if number else None
                if sock is None or sock.identifier not in _idle(node):
                    return node.name if sock is None else sock.name
    return None


def moves(ob, mod) -> str | None:
    """Why the still part of this text changes by itself, so that a bake would be wrong; None when it is still."""
    try:
        source = rigs.get_modifier_input(mod, "Source")
    except KeyError:  # wired on the control panel: it can be anything
        source = None
    if source != "Text":
        return "Source is Number: the text itself runs" if source else "Source is wired in the node editor"
    nodes, _links, inputs = _still_part(mod)
    name = _animated_input(ob, mod, nodes, inputs)
    if name is not None:
        return f"{name} is animated"
    for node in nodes:
        if not node.bl_idname.startswith(PURE) and node.bl_idname not in PURE_GEOMETRY:
            return f"The node {node.label or node.name} reads the scene"
    for name, item in _objects(mod, nodes, inputs).items():
        if item.mode == "EDIT":  # its data is written when edit mode ends, and the text shows every step
            return f"{name}: {item.name} is in edit mode"
        keys = getattr(item.data, "shape_keys", None)
        paths = [path for path in assets.animated_paths(item) if "[" in path]  # its place does not count
        if item.modifiers or keys is not None or paths or (item.data and assets.animated_paths(item.data)):
            return f"{name}: {item.name} has modifiers, shape keys or animation"
    return None


def refusal(ob, mod) -> str | None:
    """Why this text cannot be frozen, in a few words; None when it can."""
    if not _bakes(mod):
        return "Update the node groups first"
    if not levels.editable(ob):
        return "This text is linked from another file"
    if ob.hide_viewport or not mod.show_viewport:
        return "The text is hidden in the viewport"
    return moves(ob, mod)


# ---------------------------------------------------------------------------------------------- the signature
_settings: dict[str, list[str]] = {}  # RNA type -> its settings that count
_groups: dict[int, tuple[str, bool]] = {}  # session id of a node group -> (its digest, a clock of the user inside)


def _scalars(item, base=None) -> list[tuple]:
    """The writable plain settings of `item`, without those that the type `base` has too."""
    kind = item.bl_rna.identifier
    if kind not in _settings:
        _settings[kind] = [
            prop.identifier
            for prop in item.bl_rna.properties
            if prop.type in SCALARS
            and not prop.is_readonly
            and (base is None or prop.identifier not in base.bl_rna.properties)
            and not NO_CONTENT.match(prop.identifier)
        ]
    return [(name, _value(getattr(item, name))) for name in _settings[kind]]


def _array(items, attribute: str, width: int) -> bytes:
    values = np.empty(len(items) * width, dtype=np.float32)
    items.foreach_get(attribute, values)
    return hashlib.sha1(values.tobytes()).digest()


def _shape(ob) -> tuple:
    """The geometry of an object without modifiers, as it is stored; its name and its place do not count."""
    data = ob.data
    if ob.type == "MESH":
        corners = np.empty(len(data.edges) * 2, dtype=np.int32)
        data.edges.foreach_get("vertices", corners)
        outlines = data.get(levels.SIGNATURE_KEY)  # on the helper of the levels: which letter a point belongs to
        return _array(data.vertices, "co", 3), hashlib.sha1(corners.tobytes()).digest(), outlines
    if ob.type == "CURVES":
        attributes = [(a.name, _array(a.data, "vector", 3)) for a in data.attributes if a.data_type == "FLOAT_VECTOR"]
        return attributes, [curve.points_length for curve in data.curves]
    splines = []
    for spline in getattr(data, "splines", ()):
        bezier = spline.type == "BEZIER"
        parts = ("co", "handle_left", "handle_right") if bezier else ("co",)
        points = spline.bezier_points if bezier else spline.points
        splines.append((_scalars(spline), [_array(points, p, 3 if bezier else 4) for p in parts]))
    return ob.type, _scalars(data, bpy.types.ID) if data is not None else None, splines


def _value(value):
    """A value as text that is the same in every session. Data-blocks count by name, objects by their geometry."""
    if value is None or isinstance(value, str | bool | int | float):
        return value
    if isinstance(value, bpy.types.Object):
        return _shape(value)
    if isinstance(value, bpy.types.ID):
        file = value.library.filepath if value.library is not None else None
        return type(value).__name__, value.name, file, getattr(value, "filepath", None)
    try:
        return tuple(value)
    except TypeError:
        return type(value).__name__


def _node(node) -> tuple:
    curves, idle = [], _idle(node)
    if hasattr(node, "mapping") and hasattr(node.mapping, "curves"):
        curves = [[(*point.location, point.handle_type) for point in curve.points] for curve in node.mapping.curves]
    if hasattr(node, "color_ramp"):
        curves = [(stop.position, *stop.color) for stop in node.color_ramp.elements]
    return (
        node.name,
        node.bl_idname,
        node.mute,
        _scalars(node, bpy.types.Node),
        [
            (sock.identifier, _value(sock.default_value))
            for sock in node.inputs
            if not sock.is_linked and hasattr(sock, "default_value") and sock.identifier not in idle
        ],
        curves,
        _group(node.node_tree)[0] if node.type == "GROUP" and node.node_tree is not None else None,
    )


def _link(link) -> tuple:
    return (
        link.from_node.name,
        link.from_socket.identifier,
        link.to_node.name,
        link.to_socket.identifier,
        link.is_muted,
    )


def _digest(*content) -> str:
    return hashlib.sha1(repr(content).encode()).hexdigest()


def _group(tree) -> tuple[str, bool]:
    """(digest of everything a node group computes, whether a clock that the build did not put there runs in it)"""
    found = _groups.get(tree.session_uid)
    if found is None:
        inner = [_group(node.node_tree) for node in tree.nodes if node.type == "GROUP" and node.node_tree is not None]
        clock = assets.base_name(tree) != CLOCK_GROUP and any(node.bl_idname == CLOCK for node in tree.nodes)
        moving = clock or assets.animated_paths(tree) or any(running for _content, running in inner)
        content = _digest(sorted(map(_node, tree.nodes), key=lambda node: node[0]), sorted(map(_link, tree.links)))
        found = _groups[tree.session_uid] = (content, bool(moving))
    return found


def signature(mod) -> str:
    """One string for everything the still mesh depends on; equal signatures give equal meshes."""
    nodes, links, inputs = _still_part(mod)
    values = []
    for identifier in sorted(inputs):
        slot = getattr(mod.properties.inputs, identifier, None)
        source = [getattr(slot, name, None) for name in ("type", "attribute_name", "layer_name")]
        values.append((identifier, _value(getattr(slot, "value", None)), source))
    version = assets.group_version(mod.node_group)
    return _digest(version, values, sorted(map(_node, nodes), key=lambda node: node[0]), sorted(map(_link, links)))


def _runs_inside(mod) -> bool:
    nodes, _links, _inputs = _still_part(mod)
    return any(_group(node.node_tree)[1] for node in nodes if node.type == "GROUP" and node.node_tree is not None)


# ---------------------------------------------------------------------------------------------- freeze, release
def freeze(context, ob, mod) -> str | None:
    """Bake the still mesh of a text at the current frame. Returns why not, with nothing baked, or None."""
    _groups.clear()
    reason = refusal(ob, mod)
    if reason is None and _runs_inside(mod):
        reason = "A node group of this text is animated"
    if reason is not None:
        return reason
    depsgraph = context.evaluated_depsgraph_get()
    depsgraph.update()
    levels.refresh(ob, depsgraph)  # the outlines as of now: the bake holds them
    stamp = signature(mod)
    with context.temp_override(object=ob, active_object=ob):
        for bake in _bakes(mod):
            bake.bake_mode, bake.bake_target = "STILL", "PACKED"
            bpy.ops.object.geometry_node_bake_single(  # EXEC: done when it returns; INVOKE would start a job
                "EXEC_DEFAULT", session_uid=ob.session_uid, modifier_name=mod.name, bake_id=bake.bake_id
            )
    if not frozen(mod):
        _delete(ob, mod)
        return "There are no letters to freeze"
    ob[KEY] = stamp
    return None


def release(ob, mod) -> bool:
    """Delete the bake and the signature: the text is computed again. True when the text was frozen."""
    was = mod is not None and frozen(mod)
    if was:
        _delete(ob, mod)
    if KEY in ob:
        del ob[KEY]
    return was


def release_all(trees) -> int:
    """Release every text whose modifier uses one of `trees`; returns how many were frozen."""
    return sum(
        release(ob, mod)
        for ob in bpy.data.objects
        if ob.library is None
        for mod in [assets.text_modifier(ob)]
        if mod is not None and mod.node_group in trees
    )


def outdated(ob, mod) -> bool:
    """True when the bake of a frozen text no longer shows what the text is."""
    return moves(ob, mod) is not None or _runs_inside(mod) or signature(mod) != ob[KEY]


# ---------------------------------------------------------------------------------------------- handlers
_pending: set[int] = set()  # session ids: a linked text can have the name of a local one
_busy = False  # releasing a text updates the depsgraph, which calls the handler again


def _texts() -> list:
    """The texts that carry a signature and can be written."""
    return [ob for ob in bpy.data.objects if KEY in ob and ob.library is None]


def _release_outdated(uids: set[int]) -> int:
    count = 0
    for ob in _texts():
        if ob.session_uid not in uids:
            continue
        mod = assets.text_modifier(ob)
        try:
            if mod is None or not frozen(mod):
                del ob[KEY]  # the modifier or its bake went another way
            elif outdated(ob, mod):
                count += release(ob, mod)
        except Exception:  # the timer must not raise into Blender; an old text is worse than a slow one
            traceback.print_exc()
            with contextlib.suppress(Exception):  # the next text has its turn in any case
                count += release(ob, mod)
    return count


def _release_pending():
    """Timer: release the texts the handlers noted, if they changed."""
    global _busy
    if bpy.app.is_job_running("RENDER"):
        return 1.0  # the texts stay: one changed during a render is released after it
    uids = set(_pending)
    _pending.clear()
    _busy = True
    try:
        released = _release_outdated(uids)
    finally:
        _busy = False
    if released:
        if bpy.app.background:
            print(RELEASED)
        else:
            window = bpy.context.window or bpy.context.window_manager.windows[0]
            with bpy.context.temp_override(window=window):
                bpy.ops.easytext.freeze_released("INVOKE_DEFAULT")
    return None


def _note(texts) -> None:
    _pending.update(ob.session_uid for ob in texts)
    if not _pending or _busy:
        return
    if bpy.app.background:
        _release_pending()
    elif not bpy.app.timers.is_registered(_release_pending):
        bpy.app.timers.register(_release_pending, first_interval=0.0)


@persistent
def _on_update(_scene, depsgraph) -> None:
    """A change of a font, an object or a node group updates the texts that use it too, so the texts among the
    updates are enough. A text that is hidden or in another scene is not in this depsgraph: it is always looked at."""
    if depsgraph.mode != "VIEWPORT" or _busy:
        return
    texts = _texts()
    if not texts:
        _groups.clear()
        return
    updated = {update.id.original.session_uid for update in depsgraph.updates}
    for uid in updated:  # a change inside a group lists the groups around it too
        _groups.pop(uid, None)
    absent = [ob for ob in texts if not ob.evaluated_get(depsgraph).is_evaluated]
    if absent and depsgraph.id_type_updated("NODETREE"):  # their groups are not in this depsgraph either
        _groups.clear()
    _note(absent + [ob for ob in texts if ob.session_uid in updated])


@persistent
def _on_other_state(*_args) -> None:
    """Undo, redo and load bring back a state that may hold a bake from before a change."""
    _groups.clear()
    _pending.clear()
    _note(_texts())


@persistent
def _on_render_init(*_args) -> None:
    """A script that changes a text and renders in the same breath is faster than the depsgraph handler and the
    timer. Such a render runs on the main thread, where a release is allowed; the render of a window runs as a job
    on a thread of its own, long after the timer."""
    if threading.current_thread() is threading.main_thread():
        _pending.update(ob.session_uid for ob in _texts())
        _groups.clear()
        if _pending:
            _release_pending()


_HANDLERS = (
    (bpy.app.handlers.depsgraph_update_post, _on_update),
    (bpy.app.handlers.undo_post, _on_other_state),
    (bpy.app.handlers.redo_post, _on_other_state),
    (bpy.app.handlers.load_post, _on_other_state),
    (bpy.app.handlers.render_init, _on_render_init),
)


def register_handlers() -> None:
    for handlers, function in _HANDLERS:
        if function not in handlers:
            handlers.append(function)


def unregister_handlers() -> None:
    for handlers, function in _HANDLERS:
        if function in handlers:
            handlers.remove(function)
    if bpy.app.timers.is_registered(_release_pending):
        bpy.app.timers.unregister(_release_pending)
    _pending.clear()
    _groups.clear()


# ---------------------------------------------------------------------------------------------- operators
class EASYTEXT_OT_freeze(bpy.types.Operator):
    """Store the finished letters in the file, so that playback computes the animation only"""

    bl_idname = "easytext.freeze"
    bl_label = "Freeze for Playback"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        mod = assets.text_modifier(context.active_object)
        if mod is None:
            return False
        reason = refusal(context.active_object, mod)
        if reason is not None:
            cls.poll_message_set(reason)
        return reason is None

    def execute(self, context):
        ob = context.active_object
        reason = freeze(context, ob, assets.text_modifier(ob))
        if reason is not None:
            self.report({"WARNING"}, reason)
            return {"CANCELLED"}
        return {"FINISHED"}


class EASYTEXT_OT_unfreeze(bpy.types.Operator):
    """Delete the stored letters; the text is computed on every frame again"""

    bl_idname = "easytext.unfreeze"
    bl_label = "Release"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        mod = assets.text_modifier(context.active_object)
        return mod is not None and levels.editable(context.active_object) and frozen(mod)

    def execute(self, context):
        ob = context.active_object
        release(ob, assets.text_modifier(ob))
        return {"FINISHED"}


class EASYTEXT_OT_freeze_released(bpy.types.Operator):
    """Say in the status bar that a freeze was released"""

    # A report of an operator that a script calls goes back to the script. One that ends as a modal operator
    # reports to the window, so this one ends with the next event (docs/03 "Freeze for playback").
    bl_idname = "easytext.freeze_released"
    bl_label = "Freeze Released"
    bl_options = {"INTERNAL"}

    def invoke(self, context, _event):
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, _context, _event):
        self.report({"INFO"}, RELEASED)
        return {"FINISHED", "PASS_THROUGH"}


def draw(layout, mod) -> None:
    """One row: Freeze, or that the text is frozen and the way back."""
    row = layout.row(align=True)
    if frozen(mod):
        row.label(text="Frozen", icon="FREEZE")
        row.operator(EASYTEXT_OT_unfreeze.bl_idname)
    else:
        row.operator(EASYTEXT_OT_freeze.bl_idname, icon="FREEZE")


CLASSES = (EASYTEXT_OT_freeze, EASYTEXT_OT_unfreeze, EASYTEXT_OT_freeze_released)
