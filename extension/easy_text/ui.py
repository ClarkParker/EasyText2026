"""The Easy Text tab in the 3D viewport sidebar (N panel).

The main panel draws the inputs of a text straight from a node group interface, so every input and panel of
the node group appears here automatically, in the same order and grouping, with panel toggles in the headers.

- A text with the ET Text Mesh modifier: the interface is the modifier's group, each input is the RNA slot
  `mod.properties.inputs.<identifier>` whose `value` is typed (units, enums for menus, ID pointers).
- A text on the Easy Text control panel has no modifier inputs: its values sit on the panel's group nodes.
  Each node gets a section named like its card; the interface is the node's group, each input is the node's
  socket with its `default_value`. So the sidebar and the node editor show and change the same values.

Either way `layout.prop` draws the right widget. On top of that: a font picker for system fonts, Freeze, presets,
scene rigs and export."""

from __future__ import annotations

import re

import bpy

from . import assets, effects, freeze, layers, levels, lines, materials, ops, rigs, update, user_presets, variants

CATEGORY = "Easy Text"
DECORATION = re.compile(r"^[-=| ]+|[-=| ]+$")  # the ASCII frame of node-editor titles
OWN_PANELS = {"Layers", "Levels"}  # interface panels with a sidebar panel of their own: not drawn with the inputs
# Panels whose inputs only count once a menu says so: the menu input and the option that shows the other inputs.
GATED = {"Number": ("Source", "Number")}


def _plain(name: str) -> str:
    """A title without its node-editor frame: '-=| Shape |=-' and '-- Bevel --' become 'Shape' and 'Bevel'."""
    return DECORATION.sub("", name) or name


def _top_level(tree: bpy.types.NodeTree) -> list:
    """Interface items without a parent panel (the root panel has an empty name)."""
    return [item for item in tree.interface.items_tree if item.parent is None or not item.parent.name]


def _modifier_values(mod: bpy.types.NodesModifier):
    """Finds the value of an interface item on a modifier: (RNA owner, property name) or None."""
    inputs = mod.properties.inputs

    def resolve(item):
        slot = getattr(inputs, item.identifier, None)
        return None if slot is None else (slot, "value")

    return resolve


def _node_values(node: bpy.types.Node):
    """Finds the value of an interface item on a group node: its input socket, unless a wire feeds it."""
    sockets = {sock.identifier: sock for sock in node.inputs}

    def resolve(item):
        sock = sockets.get(item.identifier)
        if sock is None or not sock.enabled or sock.is_linked or sock.hide_value:
            return None
        return (sock, "default_value") if hasattr(sock, "default_value") else None

    return resolve


def _draw_socket(layout, resolve, item, *, text=None):
    found = resolve(item)
    if found is None:
        return
    owner, attribute = found
    if getattr(owner, "is_inactive", False):  # a node socket without effect right now: grey, as on the node
        layout = layout.row()
        layout.active = False
    layout.prop(owner, attribute, text=item.name if text is None else text)


def _draw_items(
    layout, resolve, items, prefix: str, hide=frozenset(), labels=None, inline=frozenset(), custom=None
) -> None:
    """`hide`: names of inputs left out; `labels`: input name -> the label shown instead; `inline`: names of
    panels whose inputs are drawn without the panel's own title (all three for a caller that shows a group's
    shared inputs under what they mean in its case, as the Effects panel does); `custom`: input name -> a
    function that draws in its place, or None for nothing (the list of lines in place of the line fields)."""
    custom = custom or {}
    for item in items:
        if item.item_type == "PANEL" and _plain(item.name) in OWN_PANELS:
            continue
        if item.item_type == "SOCKET" and item.name in hide:
            continue
        if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.name in custom:
            if custom[item.name] is not None:
                custom[item.name](layout)
            continue
        if item.item_type == "PANEL":
            children = [c for c in item.interface_items if not (c.item_type == "SOCKET" and c.name in hide)]
            if not children and hide:
                continue  # every input of this panel is left out: no empty title
            if _plain(item.name) in inline:
                _draw_items(layout, resolve, children, f"{prefix}{item.name}/", hide, labels, inline, custom)
                continue
            gate = GATED.get(_plain(item.name))
            if gate is not None:
                menu = next((c for c in children if c.item_type == "SOCKET" and c.name == gate[0]), None)
                found = None if menu is None else resolve(menu)
                if found is not None and getattr(found[0], found[1]) != gate[1]:
                    children = [menu]  # the other inputs have no effect until the menu says so
            toggle = next((c for c in children if c.item_type == "SOCKET" and c.is_panel_toggle), None)
            header, body = layout.panel(f"{prefix}{item.name}", default_closed=item.default_closed)
            if toggle is not None and resolve(toggle) is not None:
                _draw_socket(header, resolve, toggle, text=_plain(item.name))
            else:  # no toggle, or one without a value here (fed by a wire): the title alone
                header.label(text=_plain(item.name))
            if body is not None:
                _draw_items(
                    body.column(align=True),
                    resolve,
                    [c for c in children if c is not toggle],
                    f"{prefix}{item.name}/",
                    hide,
                    labels,
                    inline,
                    custom,
                )
        elif item.in_out == "INPUT" and not item.hide_in_modifier and not item.is_panel_toggle:
            if item.socket_type == "NodeSocketMaterial" and resolve(item) is not None:
                row = layout.row(align=True)
                _draw_socket(row, resolve, item)
                materials.draw_button(row, item.name)
            else:
                _draw_socket(layout, resolve, item, text=(labels or {}).get(item.name))


def draw_modifier_inputs(
    layout, mod: bpy.types.NodesModifier, hide=frozenset(), labels=None, inline=frozenset(), custom=None
) -> None:
    tree = mod.node_group
    prefix = f"easytext/{tree.name}/"
    _draw_items(layout, _modifier_values(mod), _top_level(tree), prefix, hide, labels, inline, custom)


def draw_panel_inputs(layout, tree: bpy.types.NodeTree, custom=None, custom_node=None) -> None:
    """The group nodes of a control-panel tree, one section per card (the first one open)."""
    first = True
    for node in tree.nodes:
        if node.type != "GROUP" or node.node_tree is None:
            continue
        card = node.parent
        title = _plain(card.label) if card is not None and card.label else node.label or node.name
        prefix = f"easytext/{tree.name}/{node.name}"
        header, body = layout.panel(prefix, default_closed=not first)
        header.label(text=title)
        if body is not None:
            column, items = body.column(align=True), _top_level(node.node_tree)
            here = custom if node == custom_node else None  # the box stands on the node that holds the lines
            _draw_items(column, _node_values(node), items, f"{prefix}/", custom=here)
        first = False


class EASYTEXT_PT_text(bpy.types.Panel):
    bl_label = "Easy Text"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY
    bl_icon = "OUTLINER_OB_FONT"  # 5.2: icon of the sidebar tab

    def draw(self, context):
        layout = self.layout
        ob = context.active_object
        mod = assets.text_modifier(ob)
        if mod is None:
            col = layout.column()
            col.scale_y = 1.4
            col.operator(ops.EASYTEXT_OT_create_text.bl_idname, icon="OUTLINER_OB_FONT")
            layout.label(text="Or select an Easy Text object.", icon="INFO")
            return
        layout.label(text=ob.name, icon="OUTLINER_OB_FONT")
        if update.built(mod.node_group) and update.is_outdated(mod.node_group):
            built = update.group_version(mod.node_group)
            box = layout.box()
            box.label(text=f"Node groups from {built}" if built else "Older node groups", icon="INFO")
            box.operator(
                ops.EASYTEXT_OT_update_groups.bl_idname, text=f"Update to {update.addon_version()}", icon="FILE_REFRESH"
            )
        font = None
        try:
            font = rigs.get_modifier_input(mod, "Font")
        except KeyError:
            pass
        row = layout.row(align=True)
        row.operator(ops.EASYTEXT_OT_set_font.bl_idname, text=font.name if font else "System Font", icon="FONT_DATA")
        row.operator(ops.EASYTEXT_OT_load_font.bl_idname, text="", icon="FILEBROWSER")
        freeze.draw(layout, mod)
        custom, node = lines.custom(ob, mod)  # the box of lines in place of the line fields
        if rigs.is_panel(mod.node_group):
            draw_panel_inputs(layout, mod.node_group, custom, node)
        else:
            draw_modifier_inputs(layout, mod, custom=custom)


class EASYTEXT_PT_layers(bpy.types.Panel):
    bl_label = "Layers"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY

    @classmethod
    def poll(cls, context):
        mod = assets.text_modifier(context.active_object)
        return mod is not None and layers.available(mod)

    def draw(self, context):
        layers.draw(self.layout, assets.text_modifier(context.active_object))


class EASYTEXT_PT_levels(bpy.types.Panel):
    bl_label = "Levels"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        mod = assets.text_modifier(context.active_object)
        return mod is not None and levels.available(mod)

    def draw(self, context):
        levels.draw(self.layout, assets.text_modifier(context.active_object))


class EASYTEXT_PT_effects(bpy.types.Panel):
    bl_label = "Effects"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return assets.text_modifier(context.active_object) is not None

    def draw(self, context):
        ob = context.active_object
        effects.draw(self.layout, ob, assets.text_modifier(ob), draw_modifier_inputs)


class EASYTEXT_PT_presets(bpy.types.Panel):
    bl_label = "Presets"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return assets.text_modifier(context.active_object) is not None

    def draw(self, context):
        # The user's own presets come first: below the built-in lists they would sit under the fold.
        user_presets.draw(self.layout, assets.text_modifier(context.active_object))
        for name, keys in ops.PRESET_GROUPS:
            header, body = self.layout.panel(f"easytext/presets/{name.lower()}", default_closed=False)
            header.label(text=name)
            if body is None:
                continue
            col = body.column(align=True)
            for key in keys:
                col.operator(ops.EASYTEXT_OT_preset.bl_idname, text=ops.PRESETS[key][0]).preset = key


class EASYTEXT_PT_variants(bpy.types.Panel):
    bl_label = "Variants"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return assets.text_modifier(context.active_object) is not None

    def draw(self, _context):
        col = self.layout.column(align=True)
        col.operator(variants.EASYTEXT_OT_make_variant.bl_idname, icon="DUPLICATE")
        col.operator(variants.EASYTEXT_OT_variations.bl_idname, icon="MOD_ARRAY")
        col.operator(variants.EASYTEXT_OT_remove_variants.bl_idname, icon="TRASH")


class EASYTEXT_PT_scene(bpy.types.Panel):
    bl_label = "Camera and Light"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        col = self.layout.column(align=True)
        col.operator(ops.EASYTEXT_OT_add_light_rig.bl_idname, icon="LIGHT_AREA")
        col.operator(ops.EASYTEXT_OT_add_camera_orbit.bl_idname, icon="CON_FOLLOWPATH")
        col.operator(ops.EASYTEXT_OT_fit_camera.bl_idname, icon="VIEW_CAMERA")
        scene = context.scene
        row = self.layout.row(align=True)
        row.prop(scene, "frame_start", text="Start")
        row.prop(scene, "frame_end", text="End")


class EASYTEXT_PT_export(bpy.types.Panel):
    bl_label = "Export"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        layout.operator(ops.EASYTEXT_OT_apply_mesh.bl_idname, icon="MESH_DATA")
        layout.label(text="Then File > Export (glTF, FBX, OBJ).", icon="EXPORT")


CLASSES = (
    EASYTEXT_PT_text,
    EASYTEXT_PT_layers,
    EASYTEXT_PT_levels,
    EASYTEXT_PT_effects,
    EASYTEXT_PT_presets,
    EASYTEXT_PT_variants,
    EASYTEXT_PT_scene,
    EASYTEXT_PT_export,
)
