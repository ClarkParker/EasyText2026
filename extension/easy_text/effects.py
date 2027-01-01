"""Effects of a text: one `ET Effect` modifier per effect, after the text's modifier (order 26, way B).

An effect is a Geometry Nodes modifier with the group `ET Effect` (appended from the asset file on first use):
operator × selection × strength on the text as it leaves ET Text Mesh. The text hands its letter data down as
attributes, so every effect still knows the letters, their pivots and their animation progress. The modifier
stack is the list of effects: the sidebar adds one after the last, removes one, moves one up or down, and
draws each effect's inputs from its group interface. The effects stay after the text; nothing here moves a
modifier before it."""

from __future__ import annotations

import bpy
from bpy.props import IntProperty, StringProperty

from . import assets

GROUP = "ET Effect"
NAME = "Effect"  # the modifier's name: Effect, Effect.001, ...


def is_effect(mod: bpy.types.Modifier) -> bool:
    return mod.type == "NODES" and mod.node_group is not None and assets.base_name(mod.node_group) == GROUP


def effects(ob: bpy.types.Object, text: bpy.types.Modifier) -> list[bpy.types.NodesModifier]:
    """The effect modifiers after the text's, in stack order."""
    after = False
    found = []
    for mod in ob.modifiers:
        if mod == text:
            after = True
        elif after and is_effect(mod):
            found.append(mod)
    return found


def _index(ob: bpy.types.Object, mod: bpy.types.Modifier) -> int:
    return list(ob.modifiers).index(mod)


def add(ob: bpy.types.Object, text: bpy.types.Modifier) -> bpy.types.NodesModifier:
    """A new effect right after the last one (or after the text), with the group's defaults. Raises what
    `assets.ensure_group` raises when the group cannot be appended."""
    tree = assets.ensure_group(GROUP)
    mod = ob.modifiers.new(NAME, "NODES")
    mod.node_group = tree
    last = effects(ob, text)[:-1]  # the new one is last already
    target = _index(ob, last[-1] if last else text) + 1
    ob.modifiers.move(_index(ob, mod), target)
    return mod


def remove(ob: bpy.types.Object, name: str) -> bool:
    mod = ob.modifiers.get(name)
    if mod is None or not is_effect(mod):
        return False
    ob.modifiers.remove(mod)
    return True


def move(ob: bpy.types.Object, text: bpy.types.Modifier, name: str, step: int) -> bool:
    """One place up (-1, towards the text) or down (+1), never before the text."""
    mod = ob.modifiers.get(name)
    if mod is None or not is_effect(mod):
        return False
    index = _index(ob, mod)
    target = index + step
    if target <= _index(ob, text) or target >= len(ob.modifiers):
        return False
    ob.modifiers.move(index, target)
    return True


def _text(context):
    ob = context.active_object
    mod = assets.text_modifier(ob)
    return ob, mod


class _EffectOperator:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return assets.text_modifier(context.active_object) is not None


class EASYTEXT_OT_effect_add(_EffectOperator, bpy.types.Operator):
    """Add an effect after the text: an ET Effect modifier with its own operator, selection and strength"""

    bl_idname = "easytext.effect_add"
    bl_label = "Add Effect"

    def execute(self, context):
        ob, text = _text(context)
        try:
            add(ob, text)
        except (FileNotFoundError, KeyError, assets.OtherVersion) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class EASYTEXT_OT_effect_remove(_EffectOperator, bpy.types.Operator):
    """Remove this effect"""

    bl_idname = "easytext.effect_remove"
    bl_label = "Remove Effect"

    name: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        ob, _text_ = _text(context)
        return {"FINISHED"} if remove(ob, self.name) else {"CANCELLED"}


class EASYTEXT_OT_effect_move(_EffectOperator, bpy.types.Operator):
    """Move this effect up (towards the text) or down; the effects run in the order of the stack"""

    bl_idname = "easytext.effect_move"
    bl_label = "Move Effect"

    name: StringProperty(options={"HIDDEN"})
    step: IntProperty(default=1, options={"HIDDEN"})

    def execute(self, context):
        ob, text = _text(context)
        return {"FINISHED"} if move(ob, text, self.name, self.step) else {"CANCELLED"}


def _effect_name(mod: bpy.types.NodesModifier) -> str:
    """The effect's kind for the row title, from its Effect menu when the modifier has one."""
    try:
        slot = mod.properties.inputs.get(mod.node_group.interface.items_tree["Effect"].identifier)
        value = slot.value if slot is not None else None
    except (KeyError, AttributeError):
        value = None
    return str(value) if value else "Effect"


def draw(layout, ob, text, draw_inputs) -> None:
    """The stack, the effect nearest to the text first. Each effect folds; its row has the viewport eye, its kind,
    the arrows and remove. `draw_inputs(layout, mod)` draws a modifier's inputs from its group interface."""
    row = layout.row(align=True)
    row.operator(EASYTEXT_OT_effect_add.bl_idname, icon="ADD")
    stack = effects(ob, text)
    if not stack:
        layout.label_multiline(
            text="An effect is a modifier after the text: deform, displace or scatter on chosen letters.", icon="INFO"
        )
        return
    for position, mod in enumerate(stack):
        header, body = layout.panel(f"easytext/effects/{mod.name}", default_closed=mod is not stack[-1])
        header.prop(mod, "show_viewport", text="", icon="HIDE_OFF" if mod.show_viewport else "HIDE_ON", emboss=False)
        title = header.row()
        title.active = mod.show_viewport
        title.label(text=f"{position + 1}  {_effect_name(mod)}")
        buttons = header.row(align=True)
        for icon, step in (("TRIA_UP", -1), ("TRIA_DOWN", 1)):
            cell = buttons.row(align=True)
            cell.enabled = 0 <= position + step < len(stack)
            op = cell.operator(EASYTEXT_OT_effect_move.bl_idname, text="", icon=icon, emboss=False)
            op.name, op.step = mod.name, step
        buttons.operator(EASYTEXT_OT_effect_remove.bl_idname, text="", icon="X", emboss=False).name = mod.name
        if body is None:
            continue
        if assets.is_outdated(mod.node_group):
            body.label(text="Older ET Effect group: update the node groups (Easy Text panel).", icon="INFO")
        draw_inputs(body.column(align=True), mod)


CLASSES = (
    EASYTEXT_OT_effect_add,
    EASYTEXT_OT_effect_remove,
    EASYTEXT_OT_effect_move,
)
