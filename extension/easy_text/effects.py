"""Effects of a text: one `ET Effect` modifier per effect, after the text's modifier (order 26, way B).

An effect is a Geometry Nodes modifier with the group `ET Effect` (appended from the asset file on first use):
operator × selection × strength on the text as it leaves ET Text Mesh. The text hands its letter data down as
attributes, so every effect still knows the letters, their pivots and their animation progress. The modifier
stack is the list of effects: the sidebar adds one after the last, removes one, moves one up or down, and
draws each effect's inputs from its group interface. The effects stay after the text; nothing here moves a
modifier before it."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, IntProperty, StringProperty

from . import assets, rigs

GROUP = "ET Effect"
NAME = "Effect"  # the modifier's name: Effect, Effect.001, ...
# What the sidebar offers to add: the option of the group's Effect menu, with the menu's tooltip. Custom (a closure
# of the user's own) is for ET Effect as a node in a tree; a modifier cannot be handed a closure.
KINDS = (
    ("Deform", "Deform", "Bend, twist, taper or stretch every letter about its own pivot"),
    ("Displace", "Displace", "Push the surface in and out along a noise; the caps need Fill Mode Grid"),
    ("Scatter", "Scatter", "Place small spheres, or an object of yours, on the surface"),
)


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


def add(ob: bpy.types.Object, text: bpy.types.Modifier, kind: str | None = None) -> bpy.types.NodesModifier:
    """A new effect right after the last one (or after the text), with the group's defaults and, when `kind` is
    given, that option of its Effect menu (without it the effect does nothing yet). Raises what
    `assets.ensure_group` raises when the group cannot be appended."""
    tree = assets.ensure_group(GROUP)
    mod = ob.modifiers.new(NAME, "NODES")
    mod.node_group = tree
    last = effects(ob, text)[:-1]  # the new one is last already
    target = _index(ob, last[-1] if last else text) + 1
    ob.modifiers.move(_index(ob, mod), target)
    if kind:
        rigs.set_modifier_input(mod, "Effect", kind)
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
    """Add an effect after the text: an ET Effect modifier with its own selection and strength"""

    bl_idname = "easytext.effect_add"
    bl_label = "Add Effect"

    kind: EnumProperty(name="Effect", items=KINDS, default="Deform")

    def execute(self, context):
        ob, text = _text(context)
        try:
            add(ob, text, self.kind)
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


def _menu(mod: bpy.types.Modifier, name: str) -> str | None:
    """The option of a menu input, read through `rigs` (by socket, not by interface item: the group has a panel
    named Effect too); None when the modifier has no such input."""
    try:
        return str(rigs.get_modifier_input(mod, name))
    except (KeyError, AttributeError, TypeError):
        return None


def _effect_name(mod: bpy.types.NodesModifier) -> str:
    """The effect's kind for the row title: the option of its Effect menu, "Effect" while that is None."""
    value = _menu(mod, "Effect")
    return value if value and value != "None" else "Effect"


# The group's inputs are shared by the kinds (Amount is an angle for Twist, a height for Displace, a density for
# Scatter). The sidebar shows each kind only the inputs it uses, under what they mean for it; the modifier's own
# panel in the Properties editor shows all of them with their tooltips.
_DEFORM_ONLY = frozenset({"Deform Mode", "Axis", "Letter Frame"})
_SHARED = frozenset({"Strength", "Follow Animation", "Amount", "Scale", "Seed", "Object", "Source"})
_SELECTION = frozenset(
    {
        "Basis",
        "Rule",
        "N",
        "Shift",
        "Range Start",
        "Range End",
        "Shape",
        "Share",
        "Select Seed",
        "Falloff",
        "Origin",
        "Radius",
        "Feather",
        "Face Side",
        "Invert",
    }
)
_SELECTION_LABELS = {"N": "Step", "Range Start": "Start", "Range End": "End", "Select Seed": "Seed"}


def _selection_hidden(mod: bpy.types.NodesModifier) -> set[str]:
    """The selection inputs without a say under the chosen Rule and Falloff."""
    rule, falloff = _menu(mod, "Rule"), _menu(mod, "Falloff")
    hide = set()
    if rule != "Every Nth":
        hide |= {"N", "Shift"}
    if rule != "Range":
        hide |= {"Range Start", "Range End", "Shape"}
    if rule != "Random":
        hide.add("Share")
        if falloff != "Noise":
            hide.add("Select Seed")
    if falloff in (None, "None"):
        hide |= {"Origin", "Radius", "Feather"}
    return hide


def shown(mod: bpy.types.NodesModifier) -> tuple[frozenset[str], dict[str, str]]:
    """(input names the sidebar leaves out, labels it shows instead of the input names) for this effect."""
    kind = _menu(mod, "Effect")
    if kind == "Deform":
        angle = _menu(mod, "Deform Mode") in ("Bend", "Twist")  # the other two take a factor
        hide = {"Seed", "Object", "Source", "Scale" if angle else "Amount"}
        labels = {"Deform Mode": "Mode", "Amount": "Angle", "Scale": "Factor"}
    elif kind == "Displace":
        hide, labels = _DEFORM_ONLY | {"Object", "Source"}, {"Amount": "Height", "Scale": "Noise Scale"}
    elif kind == "Scatter":
        # Source is a geometry socket, for ET Effect as a node; the modifier takes an Object instead
        hide, labels = _DEFORM_ONLY | {"Source"}, {"Amount": "Density", "Scale": "Size"}
    elif kind == "Custom":
        hide, labels = _DEFORM_ONLY | {"Source"}, {}
    else:  # None: the menu alone
        return _DEFORM_ONLY | _SHARED | _SELECTION, {}
    return frozenset(hide | _selection_hidden(mod)), labels | _SELECTION_LABELS


def draw(layout, ob, text, draw_inputs) -> None:
    """The stack, the effect nearest to the text first. Each effect folds; its row has the viewport eye, its kind,
    the arrows and remove. `draw_inputs(layout, mod, hide, labels, inline)` draws a modifier's inputs from its
    group interface: without the names in `hide`, with `labels` in place of input names, and the panels named in
    `inline` without a title of their own."""
    layout.operator_menu_enum(EASYTEXT_OT_effect_add.bl_idname, "kind", text="Add Effect", icon="ADD")
    stack = effects(ob, text)
    if not stack:
        layout.label_multiline(
            text="An effect is a modifier after the text: deform, displace or scatter on chosen letters.", icon="INFO"
        )
        return
    for position, mod in enumerate(stack):
        header, body = layout.panel(f"easytext/effects/{mod.name}", default_closed=mod is not stack[-1])
        # show_viewport is an icon toggle in RNA: Blender draws the icon after the given one while it is on, so
        # HIDE_ON (closed eye) becomes HIDE_OFF (open eye) for a shown effect
        header.prop(mod, "show_viewport", text="", icon="HIDE_ON", emboss=False)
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
        if _menu(mod, "Effect") == "Displace" and _menu(text, "Fill Mode") not in (None, "Grid"):
            # n-gon caps have no points inside to move: offer the text's own setting right here
            holder, attribute = rigs.value_holder(text, "Fill Mode")
            hint = body.column(align=True)
            hint.label(text="Caps need Fill Mode Grid", icon="INFO")
            hint.prop(holder, attribute, text="Fill Mode")
        # the group's panel Effect holds what the row's title already names: its inputs without a second title
        draw_inputs(body.column(align=True), mod, *shown(mod), frozenset({"Effect"}))


CLASSES = (
    EASYTEXT_OT_effect_add,
    EASYTEXT_OT_effect_remove,
    EASYTEXT_OT_effect_move,
)
