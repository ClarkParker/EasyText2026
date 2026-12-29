"""The bundled node assets: appended on demand from assets/easytext_v3.blend inside the add-on."""

from __future__ import annotations

import pathlib

import bpy

from .rigs import PANEL_GROUP  # the control panel inside the node editor

ASSET_FILE = pathlib.Path(__file__).parent / "assets" / "easytext_v3.blend"
TEXT_GROUP = "ET Text Mesh"  # inputs as modifier panels, for the sidebar
LIGHT_RIG_GROUP = "ET Light Rig"
TEXT_GROUPS = (TEXT_GROUP, PANEL_GROUP)


def ensure_group(name: str) -> bpy.types.NodeTree:
    """The node group by name, appended from the bundled file (with its sub-groups, materials and font) if missing."""
    tree = bpy.data.node_groups.get(name)
    if tree is not None:
        return tree
    if not ASSET_FILE.exists():
        raise FileNotFoundError(f"Easy Text asset file missing: {ASSET_FILE}")
    with bpy.data.libraries.load(str(ASSET_FILE), link=False, reuse_local_id=True) as (data_from, data_to):
        if name not in data_from.node_groups:
            raise KeyError(f"{name!r} is not in {ASSET_FILE.name}")
        data_to.node_groups = [name]
    tree = bpy.data.node_groups[name]
    tree.use_fake_user = True
    return tree


def default_materials(tree: bpy.types.NodeTree) -> list[bpy.types.Material]:
    """The materials a text tree assigns by default (front, side, bevel, plate), for the slots of a new text."""
    node = tree.nodes.get("Mesh Generation") if tree.name == PANEL_GROUP else None
    if node is not None:  # control panel: the defaults sit on the Mesh Generation node
        values = [s.default_value for s in node.inputs if s.type == "MATERIAL" and not s.is_linked]
    else:  # ET Text Mesh: the defaults sit on the group interface
        values = [
            item.default_value
            for item in tree.interface.items_tree
            if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.socket_type == "NodeSocketMaterial"
        ]
    found: list[bpy.types.Material] = []
    for mat in values:
        if mat is not None and mat not in found:
            found.append(mat)
    return found


def text_modifier(ob: bpy.types.Object | None) -> bpy.types.NodesModifier | None:
    """The Easy Text modifier of an object, if it has one."""
    if ob is None:
        return None
    for mod in ob.modifiers:
        if mod.type == "NODES" and mod.node_group is not None and mod.node_group.name in TEXT_GROUPS:
            return mod
    return None
