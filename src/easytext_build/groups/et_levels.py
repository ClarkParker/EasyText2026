"""Levels: up to five stacked copies of the text, each from an inset or outset outline.

The offset of an outline is not a node. The add-on bakes it with a polygon offset (pyclipper) into the mesh of
a helper object (input Level Outlines): edge loops at z = 0 whose points carry the letter attributes of their
letter (et_letter_index, et_word_index, et_line_index, et_pivot) and, as et_char_index, the letter's index times
LEVEL_BASE plus the level (1..5). That number is one per level and letter, so .ET Solid fills and closes every
letter of every level on its own, and it tells this group the level of each point.

This group turns all levels in use into solids with one .ET Solid and one .ET Finish, gives each its depth,
its shift along the depth, its scale from the centre of the text and its material, and joins them to the text.
That happens before the plate, so a plate that fits the text fits the levels too. At the end et_char_index is
the letter's own index again, so .ET Animation moves a level with its letter. et_face_group is 5 on a level,
outside the groups a layer paints. A level has no bevel and no UV map yet.

For the bake the add-on has to read the outlines the text has right now: font, size, spacing and alignment are
inputs, and every one of them may be keyframed. The output Probe hands them out: the clean outlines as one
instance of scale zero in the middle of the text. It draws nothing, the add-on reads its geometry from the
evaluated object. The probe exists only in the viewport and only while the text has a level: a render never
gets it.
"""

from .. import materials
from ..core import GroupBuilder, heading, subheading
from . import et_finish, et_solid

NAME = ".ET Levels"
SLOTS = 5
FACE_LEVEL = 5  # et_face_group of a level's faces
LEVEL_BASE = 8  # et_char_index of a baked outline = letter index * LEVEL_BASE + level
COUNT = "Level Count"
SOURCE = "Level Outlines"
# Per-slot fields; "" is the panel toggle. Offset and Round are read by the add-on's bake, the others by nodes.
SLOT_FIELDS = ("", "Offset", "Round", "Shift", "Depth", "Scale", "Material")


def slot_input(slot: int, field: str) -> str:
    """Interface name of a slot field: 'Level 3' (toggle), 'Level 3 Offset', ..."""
    return f"Level {slot}" if not field else f"Level {slot} {field}"


LEVEL_INPUTS = (COUNT, SOURCE, *(slot_input(slot, field) for slot in range(1, SLOTS + 1) for field in SLOT_FIELDS))


def declare_inputs(g: GroupBuilder, *, decorated: bool) -> None:
    """The level inputs as panels; shared by this group, Mesh Generation (decorated headings) and ET Text Mesh.

    Every input is hidden in the modifier panel: the sidebar draws the levels itself."""
    h = heading if decorated else (lambda name: name)
    sub = subheading if decorated else (lambda name: name)
    with g.panel(
        h("Levels"),
        description="Up to five stacked copies of the text from inset or outset outlines.",
        default_closed=True,
    ):
        g.input(COUNT, "int", 0, min=0, max=SLOTS, hide_in_modifier=True, description="Number of levels in use.")
        g.input(
            SOURCE,
            "object",
            hide_in_modifier=True,
            description="Helper object with the baked outlines of the levels; the add-on makes and fills it.",
        )
        for slot in range(1, SLOTS + 1):

            def inp(field: str, type: str, default=None, slot: int = slot, **kwargs) -> None:
                g.input(slot_input(slot, field), type, default, hide_in_modifier=True, **kwargs)

            with g.panel(sub(f"Level {slot}"), description=f"Level {slot}.", default_closed=True):
                inp("", "bool", False, panel_toggle=True)
                inp(
                    "Offset",
                    "float",
                    0.04,
                    min=-10.0,
                    max=10.0,
                    subtype="DISTANCE",
                    description="Outset (positive) or inset (negative) of the outline. The add-on bakes it, so a "
                    "keyframed offset follows in the viewport, not in a render.",
                )
                inp("Round", "bool", False, description="Round corners on the offset outline instead of sharp ones.")
                inp(
                    "Shift",
                    "float",
                    0.0,
                    min=-100.0,
                    max=100.0,
                    subtype="DISTANCE",
                    description="Moves the level along the depth: negative behind the text, positive in front.",
                )
                inp("Depth", "float", 0.1, min=0.0, max=10.0, subtype="DISTANCE", description="Thickness of the level.")
                inp("Scale", "float", 1.0, min=0.01, max=100.0, description="Scales the level from the text's centre.")
                inp("Material", "material", description="Material of the level; empty = the front material.")


def build():
    g = GroupBuilder(
        NAME, description="Stacked copies of the text from baked outline offsets, and the outline probe for the bake."
    )
    g.input("Mesh", "geometry", description="The finished text, before the plate.")
    g.input("Outline", "geometry", description="The clean outlines of the text, for the probe.")
    g.input("Fill Mode", "menu")
    g.input("Front Material", "material", materials.ensure("ET Front"))
    g.input("Smooth Angle", "float", 30.0, min=0.0, max=180.0)
    declare_inputs(g, decorated=True)
    g.output("Mesh", "geometry", description="Text and levels joined.")
    g.output("Probe", "geometry", description="The outlines as one instance of scale zero; empty without a level.")
    g.menu_default("Fill Mode", "N-gons")

    def n(slot: int, field: str) -> str:
        return slot_input(slot, field)

    slots = range(1, SLOTS + 1)
    with g.frame("Slots"):
        names = (COUNT, *(n(slot, field) for slot in slots for field in ("", "Shift", "Depth", "Scale")))
        gi = g.inputs(*names, label="Levels")
        # as long as et_char_index is the baked number, these are fields over the points and faces of a level
        baked_index = g.named("et_char_index", "INT", name="Baked Index")["Attribute"]
        level = g.int_math("FLOORED_MODULO", baked_index, LEVEL_BASE, name="Level")[0]
        any_level = g.compare("GREATER_THAN", gi[COUNT], 0, data_type="INT", name="Any Level")[0]
        on = []
        for slot in slots:
            in_stack = g.compare("GREATER_EQUAL", gi[COUNT], slot, data_type="INT", name=f"L{slot} In Stack")[0]
            on.append(g.boolean("AND", in_stack, gi[n(slot, "")], name=f"L{slot} On")[0])
        level_on = g.index_switch("BOOLEAN", level, [False, *on], name="Level On")[0]
        depth = g.index_switch("FLOAT", level, [0.0, *(gi[n(slot, "Depth")] for slot in slots)], name="Level Depth")[0]
        shift = g.index_switch("FLOAT", level, [0.0, *(gi[n(slot, "Shift")] for slot in slots)], name="Level Shift")[0]
        scale = g.index_switch("FLOAT", level, [1.0, *(gi[n(slot, "Scale")] for slot in slots)], name="Level Scale")[0]

    with g.frame("Solids"):
        gi = g.inputs(SOURCE, "Fill Mode", "Front Material", "Smooth Angle", label="Solids")
        baked = g.node(
            "GeometryNodeObjectInfo",
            "Baked Outlines",
            inputs={"Object": gi[SOURCE], "As Instance": False},
            props={"transform_space": "ORIGINAL"},
        )["Geometry"]
        in_use = g.node(
            "GeometryNodeSeparateGeometry",
            "Levels in Use",
            inputs={"Geometry": baked, "Selection": level_on},
            props={"domain": "POINT"},
        )["Selection"]
        loops = g.node("GeometryNodeMeshToCurve", "Outline Loops", inputs={"Mesh": in_use})["Curve"]
        front = g.fallback("MATERIAL", gi["Front Material"], materials.ensure("ET Front"), name="Front Material")
        # Depth is a field here: .ET Solid extrudes every face by the depth of its level
        solid = g.group(
            et_solid.NAME,
            "Level Solids",
            inputs={"Curves": loops, "Depth": depth, "Fill Mode": gi["Fill Mode"], "Front Material": front},
        )["Mesh"]
        solid = g.group(
            et_finish.NAME,
            "Level Finish",
            inputs={
                "Mesh": solid,
                "Side Material": front,
                "Bevel Material": front,
                "Smooth Angle": gi["Smooth Angle"],
            },
        )["Mesh"]
        solid = g.store(solid, "et_face_group", FACE_LEVEL, domain="FACE", data_type="INT", name="Group Level")[0]

    with g.frame("Place"):
        gi = g.inputs("Mesh", label="Place")
        bounds = g.node("GeometryNodeBoundBox", "Text Bounds", inputs={"Geometry": gi["Mesh"]})
        centre = g.vmath(
            "SCALE", g.vmath("ADD", bounds["Min"], bounds["Max"], name="Min + Max")[0], scale=0.5, name="Text Centre"
        )[0]
        position = g.node("GeometryNodeInputPosition", "Position")[0]
        from_centre = g.vmath("SUBTRACT", position, centre, name="From Centre")[0]
        scaled = g.vmath("MULTIPLY", from_centre, g.combine_xyz(scale, scale, 1.0, name="Scale XY")[0], name="Scaled")[
            0
        ]
        placed = g.vmath(
            "ADD",
            g.vmath("ADD", centre, scaled, name="Back to Centre")[0],
            g.combine_xyz(0.0, 0.0, shift, name="Shift Z")[0],
            name="Level Position",
        )[0]
        solid = g.node("GeometryNodeSetPosition", "Place Levels", inputs={"Geometry": solid, "Position": placed})[0]

    with g.frame("Materials"):
        gi = g.inputs(*(n(slot, "Material") for slot in slots), label="Materials")
        for slot, is_on in zip(slots, on, strict=True):
            none = g.node(
                "FunctionNodeCompare",
                f"L{slot} No Material",
                props={"data_type": "MATERIAL", "operation": "EQUAL"},
                inputs={"A": gi[n(slot, "Material")]},
            )[0]
            paint = g.switch("MATERIAL", none, gi[n(slot, "Material")], front, name=f"L{slot} Material")[0]
            painted = g.node(
                "GeometryNodeSetMaterial",
                f"Set Level {slot}",
                inputs={
                    "Geometry": solid,
                    "Selection": g.compare("EQUAL", level, slot, data_type="INT", name=f"Is Level {slot}")[0],
                    "Material": paint,
                },
            )[0]
            # a level that is off must not leave its material behind as an empty slot
            solid = g.switch("GEOMETRY", is_on, solid, painted, name=f"L{slot} Painted")[0]

    with g.frame("Join"):
        gi = g.inputs("Mesh", label="Join")
        letter = g.int_math("DIVIDE_FLOOR", baked_index, LEVEL_BASE, name="Letter of Level")[0]
        solid = g.store(solid, "et_char_index", letter, data_type="INT", name="Letter Index Back")[0]
        joined = g.node("GeometryNodeJoinGeometry", "Text + Levels", inputs={"Geometry": [gi["Mesh"], solid]})[0]
        # without a level the text passes through untouched: same mesh, same material slots as before
        g.set_output("Mesh", g.switch("GEOMETRY", any_level, gi["Mesh"], joined, name="Levels?")[0])

    with g.frame("Probe"):
        gi = g.inputs("Outline", label="Probe")
        bounds = g.node("GeometryNodeBoundBox", "Outline Bounds", inputs={"Geometry": gi["Outline"]})
        middle = g.vmath(
            "SCALE", g.vmath("ADD", bounds["Min"], bounds["Max"], name="Outline Min + Max")[0], scale=0.5, name="Middle"
        )[0]
        instance = g.node("GeometryNodeGeometryToInstance", "Outline Instance", inputs={"Geometry": gi["Outline"]})[0]
        instance = g.node(
            "GeometryNodeScaleInstances", "Scale Zero", inputs={"Instances": instance, "Scale": (0.0, 0.0, 0.0)}
        )[0]
        instance = g.node(
            "GeometryNodeTranslateInstances",
            "To the Middle",
            inputs={"Instances": instance, "Translation": middle, "Local Space": False},
        )[0]
        in_viewport = g.node("GeometryNodeIsViewport", "Is Viewport")[0]
        wanted = g.boolean("AND", any_level, in_viewport, name="Probe Wanted")[0]
        probe = g.node(
            "GeometryNodeSwitch",
            "Probe?",
            props={"input_type": "GEOMETRY"},
            inputs={"Switch": wanted, "True": instance},
        )[0]
        g.set_output("Probe", probe)
    return g.finish()
