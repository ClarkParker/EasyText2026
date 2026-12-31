"""Layers of a text: the stack the sidebar shows and the operators that change it.

The node groups hold eight fixed slots, `Layer 1` to `Layer 8` (`.ET Layers`); a higher slot wins where two
paint the same face. A layer paints with a material of its own (mode Material) or with a colour (Color, Gradient,
Random Hue: the shared material ET Tint shows the colour the layer stores as et_color). The stack is the slots up
to the last one that is in use: it has a material, or a colour mode. Nothing is stored beside the inputs, so the
sidebar and the node editor always show the same layers (the modifier panel hides the slots). Keyframes and
drivers on a layer's inputs stay on their slot when a layer is moved or removed."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, IntProperty

from . import assets, materials, rigs

SLOTS = 8
TARGETS = ("Front", "Back", "Side", "Bevel", "Plate")
DEFAULTS = {  # the fields of a slot ("" is its on/off toggle) with the values of an unused slot
    "": False,
    "Mode": "Material",
    "Material": None,
    "Color": (0.80, 0.12, 0.10, 1.0),
    "Color 2": (0.10, 0.35, 0.85, 1.0),
    "Front": True,
    "Back": True,
    "Side": False,
    "Bevel": False,
    "Plate": False,
    "Rule": "Every Letter",
    "Step": 2,
    "Offset": 0,
    "Start": 0,
    "End": 0,
    "Probability": 0.5,
    "Seed": 0,
}
MODES = {  # mode: (the fields it uses, one help line)
    "Material": (("Material",), "A material of its own."),
    "Color": (("Color",), "One colour, shown by the material ET Tint."),
    "Gradient": (("Color", "Color 2"), "From Color on the first letter to Color 2 on the last."),
    "Random Hue": (("Color", "Seed"), "A random hue per letter, with the saturation and value of Color."),
}
RULES = {  # rule: (the parameters it uses, one help line)
    "Every Letter": ((), "All letters."),
    "Every Nth Letter": (("Step", "Offset"), "Every Nth letter; Offset shifts the start."),
    "Every Nth Word": (("Step", "Offset"), "Every Nth word; Offset shifts the start."),
    "Every Nth Line": (("Step", "Offset"), "Every Nth line; Offset shifts the start."),
    "Letter Range": (("Start", "End"), "Letters from Start to End; the first is 0."),
    "Word Range": (("Start", "End"), "Words from Start to End; the first is 0."),
    "Random": (("Probability", "Seed"), "A random share of the letters."),
}
COLORS = (  # the colour of the material a new layer gets, by slot
    (0.80, 0.12, 0.10),
    (0.10, 0.35, 0.85),
    (0.95, 0.70, 0.05),
    (0.10, 0.60, 0.30),
    (0.50, 0.20, 0.75),
    (0.95, 0.40, 0.05),
    (0.05, 0.60, 0.65),
    (0.85, 0.20, 0.50),
)
RAINBOW = (
    (0.85, 0.10, 0.10),
    (0.95, 0.45, 0.05),
    (0.95, 0.80, 0.05),
    (0.10, 0.65, 0.25),
    (0.10, 0.35, 0.85),
    (0.50, 0.20, 0.75),
)
WHOLE = {"Front": True, "Back": True, "Side": True, "Bevel": True}  # every face of a letter
PRESETS = {
    # identifier: (label, description, [(material name or None, colour, metallic, roughness, fields), ...]);
    # a layer without a material name paints with a colour: its fields set the mode and the colours
    "TWO_TONE": (
        "Two-Tone Words",
        "Every second word in a second colour",
        [("Layer Red", COLORS[0], 0.0, 0.4, {**WHOLE, "Rule": "Every Nth Word", "Step": 2, "Offset": 1})],
    ),
    "ALTERNATE": (
        "Alternating Letters",
        "Every second letter in a second colour",
        [("Layer Blue", COLORS[1], 0.0, 0.4, {**WHOLE, "Rule": "Every Nth Letter", "Step": 2, "Offset": 1})],
    ),
    "RANDOM": (
        "Random Accents",
        "A random share of the letters in an accent colour",
        [("Layer Yellow", COLORS[2], 0.0, 0.4, {**WHOLE, "Rule": "Random", "Probability": 0.4})],
    ),
    "GOLD_RIM": (
        "Gold Rim",
        "Sides and bevel in gold; the front and back stay as they are",
        [("Layer Gold", (1.0, 0.77, 0.34), 1.0, 0.25, {"Front": False, "Back": False, "Side": True, "Bevel": True})],
    ),
    "RAINBOW": (
        "Rainbow",
        "Six colours, letter by letter",
        [
            (
                f"Layer Rainbow {index + 1}",
                color,
                0.0,
                0.4,
                {**WHOLE, "Rule": "Every Nth Letter", "Step": 6, "Offset": (6 - index) % 6},
            )
            for index, color in enumerate(RAINBOW)
        ],
    ),
    "SUNSET": (
        "Sunset Gradient",
        "One colour layer: a gradient from orange to violet along the letters",
        [
            (
                None,
                None,
                0.0,
                0.0,
                {**WHOLE, "Mode": "Gradient", "Color": (0.95, 0.45, 0.05, 1.0), "Color 2": (0.45, 0.10, 0.65, 1.0)},
            )
        ],
    ),
    "CONFETTI": (
        "Confetti",
        "One colour layer: a random hue per letter",
        [(None, None, 0.0, 0.0, {**WHOLE, "Mode": "Random Hue", "Color": (0.90, 0.25, 0.20, 1.0), "Seed": 7})],
    ),
}


def field(slot: int, name: str) -> str:
    """Interface name of a slot's input: 'Layer 3' (its on/off toggle), 'Layer 3 Material', ..."""
    return f"Layer {slot} {name}".rstrip()


def available(mod) -> bool:
    """True for a text whose node groups have every field of the layer slots.

    A text made with an older version lacks the newer fields (3.0.14 and 3.0.15 have no Mode): it has no layers
    panel until it is updated."""
    try:
        for name in DEFAULTS:
            rigs.value_holder(mod, field(1, name))
    except (KeyError, AttributeError):
        return False
    return True


def get(mod, slot: int, name: str):
    """Value of a slot field; a colour comes back as a tuple (a copy, not a view of the slot's storage)."""
    value = rigs.get_modifier_input(mod, field(slot, name))
    return tuple(value) if isinstance(value, bpy.types.bpy_prop_array) else value


def read(mod, slot: int) -> dict:
    return {name: get(mod, slot, name) for name in DEFAULTS}


def in_use(mod, slot: int) -> bool:
    """A slot is a layer when it has a material or paints with a colour."""
    return get(mod, slot, "Material") is not None or get(mod, slot, "Mode") != "Material"


def write(mod, slot: int, values: dict) -> None:
    for name, value in values.items():
        rigs.set_modifier_input(mod, field(slot, name), value)


def count(mod) -> int:
    """Number of layers in the stack: the slots up to the last one in use."""
    for slot in range(SLOTS, 0, -1):
        if in_use(mod, slot):
            return slot
    return 0


def material(name: str, color, *, metallic: float = 0.0, roughness: float = 0.4) -> bpy.types.Material:
    """The material `name`; made with the colour when the file has none of that name, else kept as it is."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = next((node for node in tree.nodes if node.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    out = next((node for node in tree.nodes if node.bl_idname == "ShaderNodeOutputMaterial"), None)
    if bsdf is None:
        bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    if out is None:
        out = tree.nodes.new("ShaderNodeOutputMaterial")
    if not out.inputs["Surface"].is_linked:
        tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    rgba = (*color, 1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    mat.diffuse_color = rgba  # the colour in Solid view
    mat.metallic = metallic
    mat.roughness = roughness
    return mat


def add(mod) -> int:
    """A new layer on top of the stack with a material of its own; returns its slot, 0 when the stack is full."""
    slot = count(mod) + 1
    if slot > SLOTS:
        return 0
    write(mod, slot, {**DEFAULTS, "": True, "Material": material(f"Text Layer {slot}", COLORS[slot - 1])})
    return slot


def remove(mod, slot: int) -> bool:
    """Take a layer out; the layers above it move down one slot."""
    last = count(mod)
    if not 1 <= slot <= last:
        return False
    for lower in range(slot, last):
        write(mod, lower, read(mod, lower + 1))
    write(mod, last, DEFAULTS)
    return True


def move(mod, slot: int, step: int) -> bool:
    """Swap a layer with its neighbour: step 1 moves it up (it wins over one more layer), -1 down."""
    last, other = count(mod), slot + step
    if not (1 <= slot <= last and 1 <= other <= last):
        return False
    here, there = read(mod, slot), read(mod, other)
    write(mod, slot, there)
    write(mod, other, here)
    return True


def apply_preset(mod, key: str) -> int:
    """Replace the stack with a preset; returns the number of its layers."""
    _label, _description, spec = PRESETS[key]
    for slot in range(1, SLOTS + 1):
        write(mod, slot, DEFAULTS)
    for slot, (name, color, metallic, roughness, fields) in enumerate(spec, start=1):
        picked = material(name, color, metallic=metallic, roughness=roughness) if name else None
        write(mod, slot, {**DEFAULTS, "": True, "Material": picked, **fields})
    return len(spec)


def title(mod, slot: int) -> str:
    """What the header of a layer says: its material's name, or its colour mode."""
    mode = get(mod, slot, "Mode")
    if mode != "Material":
        return mode
    mat = get(mod, slot, "Material")
    return mat.name if mat else "No material"


def _mod(context):
    mod = assets.text_modifier(context.active_object)
    return mod if mod is not None and available(mod) else None


class _LayerOperator:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _mod(context) is not None


class EASYTEXT_OT_layer_add(_LayerOperator, bpy.types.Operator):
    """Add a layer on top; it paints letters, words or lines with its own material, or with a colour (Mode)"""

    bl_idname = "easytext.layer_add"
    bl_label = "Add Layer"

    def execute(self, context):
        if not add(_mod(context)):
            self.report({"WARNING"}, f"A text has {SLOTS} layers at most")
            return {"CANCELLED"}
        return {"FINISHED"}


class EASYTEXT_OT_layer_remove(_LayerOperator, bpy.types.Operator):
    """Remove this layer (its material stays in the file)"""

    bl_idname = "easytext.layer_remove"
    bl_label = "Remove Layer"

    slot: IntProperty(name="Layer", min=1, max=SLOTS, default=1)

    def execute(self, context):
        return {"FINISHED"} if remove(_mod(context), self.slot) else {"CANCELLED"}


class EASYTEXT_OT_layer_move(_LayerOperator, bpy.types.Operator):
    """Move this layer up or down; the upper layer wins where two paint the same face"""

    bl_idname = "easytext.layer_move"
    bl_label = "Move Layer"

    slot: IntProperty(name="Layer", min=1, max=SLOTS, default=1)
    step: IntProperty(name="Step", min=-1, max=1, default=1)

    def execute(self, context):
        return {"FINISHED"} if move(_mod(context), self.slot, self.step) else {"CANCELLED"}


class EASYTEXT_OT_layer_preset(_LayerOperator, bpy.types.Operator):
    """Replace the layers of the text with a ready-made set"""

    bl_idname = "easytext.layer_preset"
    bl_label = "Layer Preset"

    preset: EnumProperty(
        name="Preset", items=[(key, label, description) for key, (label, description, _spec) in PRESETS.items()]
    )

    def execute(self, context):
        apply_preset(_mod(context), self.preset)
        return {"FINISHED"}


def _prop(layout, mod, slot: int, name: str, **kwargs) -> None:
    holder, attribute = rigs.value_holder(mod, field(slot, name))
    layout.prop(holder, attribute, **kwargs)


def draw(layout, mod) -> None:
    """The stack: the top row wins. Each layer folds; its row has the eye, the material's name, up, down, remove."""
    last = count(mod)
    row = layout.row(align=True)
    cell = row.row(align=True)
    cell.enabled = last < SLOTS
    cell.operator(EASYTEXT_OT_layer_add.bl_idname, icon="ADD")
    row.operator_menu_enum(EASYTEXT_OT_layer_preset.bl_idname, "preset", text="Presets")
    if not last:
        layout.label(text="Paint letters, words or lines.", icon="INFO")
        return
    for slot in range(last, 0, -1):
        on = bool(get(mod, slot, ""))
        header, body = layout.panel(f"easytext/layers/{slot}", default_closed=slot != last)
        _prop(header, mod, slot, "", text="", icon="HIDE_OFF" if on else "HIDE_ON", emboss=False)
        header.label(text=title(mod, slot))
        buttons = header.row(align=True)
        for icon, step in (("TRIA_UP", 1), ("TRIA_DOWN", -1)):
            cell = buttons.row(align=True)
            cell.enabled = 1 <= slot + step <= last
            op = cell.operator(EASYTEXT_OT_layer_move.bl_idname, text="", icon=icon, emboss=False)
            op.slot, op.step = slot, step
        buttons.operator(EASYTEXT_OT_layer_remove.bl_idname, text="", icon="X", emboss=False).slot = slot
        if body is None:
            continue
        col = body.column(align=True)
        col.active = on
        _prop(col, mod, slot, "Mode", text="")
        fields, hint = MODES.get(get(mod, slot, "Mode"), ((), ""))
        if fields:
            row = col.row(align=True)
            for name in fields:
                _prop(row, mod, slot, name, text="" if name in ("Material", "Color", "Color 2") else name)
            if "Material" in fields:
                materials.draw_button(row, field(slot, "Material"))
        if hint:
            line = col.row()
            line.active = False
            line.label(text=hint)
        col.separator()
        row = col.row(align=True)
        for target in TARGETS:
            _prop(row, mod, slot, target, text=target, toggle=True)
        col.separator()
        _prop(col, mod, slot, "Rule", text="")
        parameters, hint = RULES.get(get(mod, slot, "Rule"), ((), ""))
        if parameters:
            row = col.row(align=True)
            for name in parameters:
                _prop(row, mod, slot, name, text=name)
        if hint:
            line = col.row()
            line.active = False
            line.label(text=hint)


CLASSES = (EASYTEXT_OT_layer_add, EASYTEXT_OT_layer_remove, EASYTEXT_OT_layer_move, EASYTEXT_OT_layer_preset)
