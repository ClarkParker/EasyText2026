"""Layers: up to eight rule-based layers on top of the front, side, bevel and plate materials.

Every slot has a mode, a material or colours, the face groups it may paint (front, back, side, bevel, plate), a
rule that picks letters, words or lines, and the rule's parameters. The slots are applied in order with one Set
Material each, so a higher slot wins where two overlap. The face attribute et_layer records which slot painted a
face (1..8, -1 none). The stage runs on the joined text and plate, before .ET Animation, while the et_* indices
still exist.

Modes: Material paints with the slot's own material. Color, Gradient and Random Hue paint with the one shared
material ET Tint, whose Base Color is the face attribute et_color that the layer stores: one colour, a gradient
from Color to Color 2 along the letters, or a random hue per letter with the saturation and value of Color.
.ET Animation keeps et_color on the finished mesh when it removes the other et_* attributes.

The indices (et_char_index, et_letter_index, et_word_index, et_line_index) live on points; read in the face
context of Set Material, Blender averages them per face, which is exact because every face of a glyph shares one
index. The letter rules and the gradient count visible letters (et_letter_index, no spaces). The plate has no
word or line index, so its faces follow the Plate checkbox alone, whatever the rule says. A menu socket of the
group may feed only one Menu Switch, so a menu is turned into an integer once and the per-option choices are
made with Index Switch nodes."""

from .. import materials
from ..core import GroupBuilder, heading, subheading
from .et_levels import FACE_LEVEL
from .et_plate import FACE_PLATE
from .et_solid import FACE_BACK, FACE_BEVEL, FACE_FRONT, FACE_SIDE

NAME = ".ET Layers"
SLOTS = 8
MODES = ("Material", "Color", "Gradient", "Random Hue")
RULES = (
    "Every Letter",
    "Every Nth Letter",
    "Every Nth Word",
    "Every Nth Line",
    "Letter Range",
    "Word Range",
    "Random",
)
COLOR_1 = (0.80, 0.12, 0.10, 1.0)  # default Color of a slot: the red of the first material layer
COLOR_2 = (0.10, 0.35, 0.85, 1.0)  # default Color 2: the blue of the second
# Per-slot fields; "" is the panel toggle. Names are prefixed with "Layer N " because the ET Text Mesh interface
# must be unique as a whole (Start, Offset and Seed exist in the animation as well).
SLOT_FIELDS = (
    "",
    "Mode",
    "Material",
    "Color",
    "Color 2",
    "Front",
    "Back",
    "Side",
    "Bevel",
    "Plate",
    "Rule",
    "Step",
    "Offset",
    "Start",
    "End",
    "Probability",
    "Seed",
)


def slot_input(slot: int, field: str) -> str:
    """Interface name of a slot field: 'Layer 3' (toggle), 'Layer 3 Material', ..."""
    return f"Layer {slot}" if not field else f"Layer {slot} {field}"


LAYER_INPUTS = tuple(slot_input(slot, field) for slot in range(1, SLOTS + 1) for field in SLOT_FIELDS)
MENU_DEFAULTS = tuple(
    (slot_input(slot, field), value)
    for slot in range(1, SLOTS + 1)
    for field, value in (("Mode", "Material"), ("Rule", "Every Letter"))
)


def declare_inputs(g: GroupBuilder, *, decorated: bool) -> None:
    """The layer inputs as panels; shared by this group (decorated headings) and ET Text Mesh (plain).

    Every slot input is hidden in the modifier panel (order 17): the sidebar draws the stack itself and the node
    editor shows the sockets; a panel whose sockets are all hidden is not drawn by the modifier at all
    (node_caller_ui.cc, v5.2.0: interface_panel_has_socket)."""
    h = heading if decorated else (lambda name: name)
    sub = subheading if decorated else (lambda name: name)
    with g.panel(
        h("Layers"),
        description="Up to eight rule-based layers over letters, words and lines; a higher layer wins.",
        default_closed=True,
    ):
        for slot in range(1, SLOTS + 1):

            def n(field: str, slot: int = slot) -> str:
                return slot_input(slot, field)

            def inp(field: str, type: str, default=None, **kwargs) -> None:
                g.input(n(field), type, default, hide_in_modifier=True, **kwargs)

            with g.panel(sub(f"Layer {slot}"), description=f"Layer {slot}.", default_closed=True):
                inp("", "bool", False, panel_toggle=True)
                inp(
                    "Mode",
                    "menu",
                    description="Material: its own material. Color, Gradient, Random Hue: the shared material "
                    "ET Tint shows the colour the layer stores as et_color.",
                )
                inp("Material", "material", description="Material of the layer (mode Material); empty = layer off.")
                inp("Color", "color", COLOR_1, description="Colour of the layer; start of the gradient.")
                inp("Color 2", "color", COLOR_2, description="End of the gradient, on the last letter.")
                inp("Front", "bool", True, description="Paint the front faces.")
                inp("Back", "bool", True, description="Paint the back faces.")
                inp("Side", "bool", False, description="Paint the side faces.")
                inp("Bevel", "bool", False, description="Paint the bevel faces.")
                inp("Plate", "bool", False, description="Paint the whole plate (the rule applies to letters only).")
                inp("Rule", "menu", description="Which letters the layer paints.")
                inp(
                    "Step",
                    "int",
                    2,
                    min=1,
                    max=1000,
                    description="N of the Every Nth rules: every Nth letter, word, line.",
                )
                inp(
                    "Offset",
                    "int",
                    0,
                    min=0,
                    max=1000,
                    description="Shift of the Every Nth rules; 0 starts with the first element.",
                )
                inp("Start", "int", 0, min=0, max=10000, description="First letter or word of the range.")
                inp("End", "int", 0, min=0, max=10000, description="Last letter or word of the range, inclusive.")
                inp(
                    "Probability",
                    "float",
                    0.5,
                    min=0.0,
                    max=1.0,
                    subtype="FACTOR",
                    description="Share of the letters the Random rule paints.",
                )
                inp("Seed", "int", 0, min=0, max=10000, description="Seed of the Random rule and of Random Hue.")
    for name, value in MENU_DEFAULTS:
        g.menu_default(name, value)


def _slot(g: GroupBuilder, slot: int, mesh, face_group, char, letter, letter_t, word, line):
    """One layer: enabled × face target × rule -> Set Material (+ et_color) + et_layer; returns the painted mesh."""
    tag = f"L{slot}"

    def n(field: str) -> str:
        return slot_input(slot, field)

    with g.frame(f"Layer {slot}"):
        gi = g.inputs(*(n(field) for field in SLOT_FIELDS), label=f"Layer {slot}")
        # mode: Material needs a material; the colour modes paint with ET Tint and store et_color
        mode = g.menu(f"{tag} Mode", {name: i for i, name in enumerate(MODES)}, type="INT", select=gi[n("Mode")])[0]
        is_material = g.compare("EQUAL", mode, 0, data_type="INT", name=f"{tag} Material Mode")[0]
        no_material = g.node(
            "FunctionNodeCompare",
            f"{tag} No Material",
            props={"data_type": "MATERIAL", "operation": "EQUAL"},
            inputs={"A": gi[n("Material")]},
        )[0]
        usable = g.boolean(
            "OR",
            g.boolean("NOT", is_material, name=f"{tag} Colour Mode")[0],
            g.boolean("NOT", no_material, name=f"{tag} Has Material")[0],
            name=f"{tag} Usable",
        )[0]
        enabled = g.boolean("AND", gi[n("")], usable, name=f"{tag} Enabled")[0]
        paint = g.switch("MATERIAL", is_material, None, gi[n("Material")], name=f"{tag} Paint With")
        paint.node.inputs["False"].default_value = materials.ensure(materials.TINT)
        # face target: the checkbox of the face's group (et_face_group: 0 side, 1 front, 2 back, 3 bevel,
        # 4 plate, 5 level)
        targets = [None] * 6
        targets[FACE_LEVEL] = False  # the faces of a level (.ET Levels) keep the level's material
        for group, field in (
            (FACE_SIDE, "Side"),
            (FACE_FRONT, "Front"),
            (FACE_BACK, "Back"),
            (FACE_BEVEL, "Bevel"),
            (FACE_PLATE, "Plate"),
        ):
            targets[group] = gi[n(field)]
        on_target = g.index_switch("BOOLEAN", face_group, targets, name=f"{tag} Target")[0]
        # rule: the menu as an index, the element index the rule counts, then the three rule families
        rule = g.menu(f"{tag} Rule", {name: i for i, name in enumerate(RULES)}, type="INT", select=gi[n("Rule")])[0]
        element = g.index_switch("INT", rule, [letter, letter, word, line, letter, word, char], name=f"{tag} Element")[
            0
        ]
        shifted = g.int_math("ADD", element, gi[n("Offset")], name=f"{tag} Index + Offset")[0]
        remainder = g.int_math("FLOORED_MODULO", shifted, gi[n("Step")], name=f"{tag} mod N")[0]
        nth = g.compare("EQUAL", remainder, 0, data_type="INT", name=f"{tag} Nth")[0]
        in_range = g.boolean(
            "AND",
            g.compare("GREATER_EQUAL", element, gi[n("Start")], data_type="INT", name=f"{tag} ≥ Start")[0],
            g.compare("LESS_EQUAL", element, gi[n("End")], data_type="INT", name=f"{tag} ≤ End")[0],
            name=f"{tag} In Range",
        )[0]
        random = g.node(
            "FunctionNodeRandomValue",
            f"{tag} Random",
            props={"data_type": "BOOLEAN"},
            inputs={"Probability": gi[n("Probability")], "ID": element, "Seed": gi[n("Seed")]},
        )["Value"]
        picked = g.index_switch(
            "BOOLEAN", rule, [True, nth, nth, nth, in_range, in_range, random], name=f"{tag} Picked"
        )[0]
        # the plate is one element without word or line index: the Plate checkbox alone decides for its faces
        is_plate = g.compare("EQUAL", face_group, FACE_PLATE, data_type="INT", name=f"{tag} Is Plate")[0]
        picked = g.boolean("OR", picked, is_plate, name=f"{tag} Picked or Plate")[0]
        selection = g.boolean(
            "AND", g.boolean("AND", enabled, on_target, name=f"{tag} On Target")[0], picked, name=f"{tag} Select"
        )[0]
        # colour of the face: Color, the gradient along the letters, or a random hue with Color's saturation and value
        gradient = g.node(
            "ShaderNodeMix",
            f"{tag} Gradient",
            props={"data_type": "RGBA"},
            inputs={"Factor_Float": letter_t, "A_Color": gi[n("Color")], "B_Color": gi[n("Color 2")]},
        )["Result_Color"]
        hsv = g.node(
            "FunctionNodeSeparateColor", f"{tag} Color HSV", props={"mode": "HSV"}, inputs={"Color": gi[n("Color")]}
        )
        hue = g.node(
            "FunctionNodeRandomValue",
            f"{tag} Random Hue",
            props={"data_type": "FLOAT"},
            inputs={"Min": 0.0, "Max": 1.0, "ID": letter, "Seed": gi[n("Seed")]},
        )["Value"]
        random_color = g.node(
            "FunctionNodeCombineColor",
            f"{tag} Hue Color",
            props={"mode": "HSV"},
            inputs={"Red": hue, "Green": hsv["Green"], "Blue": hsv["Blue"], "Alpha": 1.0},
        )["Color"]
        color = g.index_switch(
            "RGBA", mode, [gi[n("Color")], gi[n("Color")], gradient, random_color], name=f"{tag} Color"
        )[0]
        # Set Material appends its material as a slot even when the selection is empty; with an empty material
        # that is an empty slot. So a layer that is off is skipped as a whole (Switch on the single-value `enabled`).
        painted = g.node(
            "GeometryNodeSetMaterial",
            f"Set Layer {slot}",
            inputs={"Geometry": mesh, "Selection": selection, "Material": paint[0]},
        )[0]
        # et_color only in the colour modes: a Store with an empty selection would still create the attribute
        tinted = g.store(
            painted,
            materials.TINT_ATTRIBUTE,
            color,
            domain="FACE",
            data_type="FLOAT_COLOR",
            selection=selection,
            name=f"Store Color {slot}",
        )[0]
        painted = g.switch("GEOMETRY", is_material, tinted, painted, name=f"{tag} Coloured")[0]
        painted = g.store(
            painted, "et_layer", slot, domain="FACE", data_type="INT", selection=selection, name=f"Store Layer {slot}"
        )[0]
        mesh = g.switch("GEOMETRY", enabled, mesh, painted, name=f"{tag} Applied")[0]
    return mesh


def build():
    g = GroupBuilder(
        NAME,
        description="Eight rule-based layers over letters, words and lines, with a material or a colour each; a "
        "higher layer wins; et_layer on faces records the painting layer (-1 none), et_color the colour.",
        default_width=320,
    )
    g.input("Mesh", "geometry", description="Text and plate with the et_* attributes.")
    declare_inputs(g, decorated=True)
    g.output("Mesh", "geometry")

    with g.frame("Indices"):
        gi = g.inputs("Mesh", label="Indices")
        face_group = g.named("et_face_group", "INT", name="Face Group")["Attribute"]
        char = g.named("et_char_index", "INT", name="Character Index")["Attribute"]
        letter = g.named("et_letter_index", "INT", name="Letter Index")["Attribute"]
        word = g.named("et_word_index", "INT", name="Word Index")["Attribute"]
        line = g.named("et_line_index", "INT", name="Line Index")["Attribute"]
        # the gradient runs from the first visible letter (0) to the last (the highest letter index)
        last_letter = g.node(
            "GeometryNodeAttributeStatistic",
            "Last Letter",
            props={"data_type": "FLOAT", "domain": "POINT"},
            inputs={"Geometry": gi["Mesh"], "Attribute": letter},
        )["Max"]
        letter_t = g.math(
            "DIVIDE", letter, g.math("MAXIMUM", last_letter, 1.0, name="Letters - 1")[0], name="Letter Position"
        )[0]
        mesh = g.store(gi["Mesh"], "et_layer", -1, domain="FACE", data_type="INT", name="No Layer")[0]

    for slot in range(1, SLOTS + 1):
        mesh = _slot(g, slot, mesh, face_group, char, letter, letter_t, word, line)
    g.set_output("Mesh", mesh)
    return g.finish()
