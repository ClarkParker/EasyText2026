"""Levels: up to five stacked copies of the text, each from an inset or outset outline.

The offset of an outline is not a node. The add-on bakes it with a polygon offset (pyclipper) into the mesh of
a helper object (input Level Outlines): edge loops at z = 0 whose points carry the letter attributes of their
letter (et_letter_index, et_word_index, et_line_index, et_pivot) and, as et_char_index, the letter's index times
LEVEL_BASE plus the level (1..5). That number is one per level and letter, so .ET Solid fills and closes every
letter of every level on its own, and it tells this group the level of each point.

A level builds every different glyph once, as the text does (order 29, glyph_cache): the bake writes the glyph
number of each letter too (et_glyph; a body that Join Letters merged has a number of its own). Outlines of
an older bake have no et_glyph: they go past the cache, every letter built where it stands, until the add-on bakes
again. Fill Mode Grid goes past it too, as in the text.

Every level in use runs through the text's own stages (order 22): Outline Clean gives the loops the bevel
limit and the u coordinate, Solid fills and extrudes them by the level's Depth, Bevel and Text UV use the text's
bevel settings with that depth, Dense Caps rebuilds the caps as quads in Fill Mode Grid (order 26), Finish
smooths and splits. So a level has the text's bevel and UV map, its face
groups and attributes; et_face_group is set to 5 on all its faces afterwards, outside the groups a layer
paints. Then the level gets its material (or the front material), is scaled from the centre of the text in the
text plane and shifted along the depth, with its et_pivot moved the same way, so .ET Animation turns and scales
the copy about its letter. At the end et_char_index is the letter's own index again. The levels join the text
before the plate, so a plate that fits the text fits the levels too.

For the bake the add-on has to read the outlines the text has right now: font, size, spacing and alignment are
inputs, and every one of them may be keyframed. The output Probe hands them out: the clean outlines as one
instance of scale zero in the middle of the text. It draws nothing, the add-on reads its geometry from the
evaluated object. The probe exists only in the viewport and only while the text has a level: a render never
gets it.
"""

from .. import materials
from ..core import GroupBuilder, heading, subheading
from . import et_bevel, et_dense_caps, et_finish, et_outline, et_profile, et_solid, et_uv, glyph_cache

NAME = ".ET Levels"
SLOTS = 5
FACE_LEVEL = 5  # et_face_group of a level's faces
LEVEL_BASE = 8  # et_char_index of a baked outline = letter index * LEVEL_BASE + level
COUNT = "Level Count"
SOURCE = "Level Outlines"
# Per-slot fields; "" is the panel toggle. The bake fields are read by the add-on's bake, the node fields by nodes.
BAKE_FIELDS = ("Offset", "Round", "Join Letters")
NODE_FIELDS = ("Shift", "Depth", "Scale", "Material")
SLOT_FIELDS = ("", *BAKE_FIELDS, *NODE_FIELDS)
# Inputs of .ET Mesh Generation that the levels take under the same names: the text's outline cleaning, fill,
# bevel, UV and finish settings. A level's depth is its own.
SHARED_INPUTS = (
    "Resolution",
    "Simplify",
    "Fill Mode",
    "Grid Cells",
    "Bevel",
    "Bevel Width",
    "Segments",
    "Profile",
    "Profile Type",
    "Profile Curve",
    "Smooth Angle",
    "Front Material",
    "UV",
    "Normalize to Text",
    "UV Scale",
)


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
                    "Join Letters",
                    "bool",
                    False,
                    description="One body per word: the offset outlines of a word's letters are merged, so a wide "
                    "outset has no faces inside each other. The body moves with the word's first letter.",
                )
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
    g.input("Grid Cells", "int", 48, min=2, max=200, description=et_solid.GRID_CELLS_DESCRIPTION)
    g.input("Front Material", "material", materials.ensure("ET Front"))
    g.input("Smooth Angle", "float", 30.0, min=0.0, max=180.0)
    g.input("Resolution", "int", 12, min=1, max=64)
    g.input("Simplify", "float", 0.5, min=0.0, max=10.0)
    g.input("Bevel", "bool", False)
    g.input("Bevel Width", "float", 0.01, min=0.0, max=1.0, subtype="DISTANCE")
    g.input("Segments", "int", 3, min=1, max=16)
    g.input("Profile", "float", 0.5, min=0.0, max=1.0, subtype="FACTOR")
    g.input("Profile Type", "menu", description=et_profile.TYPE_DESCRIPTION)
    g.input("Profile Curve", "object", description=et_profile.CURVE_DESCRIPTION)
    g.input("UV", "bool", True)
    g.input("Normalize to Text", "bool", True)
    g.input("UV Scale", "float", 1.0, min=0.0001, max=1000.0)
    declare_inputs(g, decorated=True)
    g.output("Mesh", "geometry", description="Text and levels joined.")
    g.output("Probe", "geometry", description="The outlines as one instance of scale zero; empty without a level.")
    g.menu_default("Fill Mode", "N-gons")
    g.menu_default("Profile Type", "Round")

    def n(slot: int, field: str) -> str:
        return slot_input(slot, field)

    slots = range(1, SLOTS + 1)
    with g.frame("Slots"):
        gi = g.inputs(COUNT, *(n(slot, "") for slot in slots), label="Levels")
        # as long as et_char_index is the baked number, this is the level of a point of the baked outlines
        baked_index = g.named("et_char_index", "INT", name="Baked Index")["Attribute"]
        level = g.int_math("FLOORED_MODULO", baked_index, LEVEL_BASE, name="Level")[0]
        letter = g.int_math("DIVIDE_FLOOR", baked_index, LEVEL_BASE, name="Letter of Level")[0]
        any_level = g.compare("GREATER_THAN", gi[COUNT], 0, data_type="INT", name="Any Level")[0]
        on = []
        for slot in slots:
            in_stack = g.compare("GREATER_EQUAL", gi[COUNT], slot, data_type="INT", name=f"L{slot} In Stack")[0]
            on.append(g.boolean("AND", in_stack, gi[n(slot, "")], name=f"L{slot} On")[0])

    with g.frame("Centre"):
        gi = g.inputs("Mesh", label="Centre")
        bounds = g.node("GeometryNodeBoundBox", "Text Bounds", inputs={"Geometry": gi["Mesh"]})
        centre = g.vmath(
            "SCALE", g.vmath("ADD", bounds["Min"], bounds["Max"], name="Min + Max")[0], scale=0.5, name="Text Centre"
        )[0]
        # the text lies in XY and is extruded along +Z: a level scales in the text plane only
        centre_xy = g.vmath("MULTIPLY", centre, (1.0, 1.0, 0.0), name="Centre XY")[0]

    with g.frame("Outlines"):
        gi = g.inputs(SOURCE, "Front Material", "Fill Mode", label="Outlines")
        baked = g.node(
            "GeometryNodeObjectInfo",
            "Baked Outlines",
            inputs={"Object": gi[SOURCE], "As Instance": False},
            props={"transform_space": "ORIGINAL"},
        )["Geometry"]
        front = g.fallback("MATERIAL", gi["Front Material"], materials.ensure("ET Front"), name="Front Material")
        if glyph_cache.ENABLED:
            # Grid cuts every letter from one grid over the whole text (see .ET Mesh Generation)
            is_grid = g.group(et_solid.NAME, "Fill Mode of Solid", inputs={"Fill Mode": gi["Fill Mode"]})["Grid"]
            no_grid = g.boolean("NOT", is_grid, name="No Grid Fill")[0]
            has_glyph = g.named(glyph_cache.GLYPH, "INT", name="Baked Glyph")["Exists"]

    levels = []
    for slot, is_on in zip(slots, on, strict=True):
        with g.frame(f"Level {slot}"):
            gi = g.inputs(*SHARED_INPUTS, *(n(slot, field) for field in NODE_FIELDS), label=f"Level {slot}")
            depth = gi[n(slot, "Depth")]
            is_level = g.compare("EQUAL", level, slot, data_type="INT", name=f"L{slot} Points")[0]
            loops = g.node(
                "GeometryNodeSeparateGeometry",
                f"L{slot} Outlines",
                inputs={"Geometry": baked, "Selection": is_level},
                props={"domain": "POINT"},
            )["Selection"]
            # a level that is off costs nothing: its stages run on empty geometry
            loops = g.node(
                "GeometryNodeSwitch",
                f"L{slot} Used",
                props={"input_type": "GEOMETRY"},
                inputs={"Switch": is_on, "True": loops},
            )[0]
            curves = g.node("GeometryNodeMeshToCurve", f"L{slot} Loops", inputs={"Mesh": loops})["Curve"]
            if glyph_cache.ENABLED:
                # An older bake has no et_glyph; read as 0 it would make every letter a copy of the first. A
                # level without a point (an inset wider than the strokes) reads as False too and has no letters
                # to put anywhere.
                known = g.sample_index(loops, has_glyph, 0, data_type="BOOLEAN", name=f"L{slot} Glyphs Known")[0]
                cached = g.boolean("AND", no_grid, known, name=f"L{slot} Cached")[0]
                # Mesh to Curve keeps the order of the baked loops, and the bake writes letter by letter
                cache = glyph_cache.reduce(g, curves, label=f"L{slot}")
                curves = g.switch("GEOMETRY", cached, curves, cache["Curves"], name=f"L{slot} Letters to Build")[0]
            # the text's stages: cleaning (bevel limit, u), fill and extrusion, bevel, UVs, finish
            clean = g.group(
                et_outline.NAME,
                f"L{slot} Outline Clean",
                inputs={
                    "Curves": curves,
                    "Resolution": gi["Resolution"],
                    "Simplify": gi["Simplify"],
                    "Bevel": gi["Bevel"],
                },
            )["Curves"]
            solid_node = g.group(
                et_solid.NAME,
                f"L{slot} Solid",
                inputs={
                    "Curves": clean,
                    "Depth": depth,
                    "Fill Mode": gi["Fill Mode"],
                    "Grid Cells": gi["Grid Cells"],
                    "Bevel Width": g.switch(
                        "FLOAT", gi["Bevel"], 0.0, gi["Bevel Width"], name=f"L{slot} Width if Bevel"
                    )[0],
                    "Front Material": front,
                },
            )
            solid = solid_node["Mesh"]
            bevel = g.group(
                et_bevel.NAME,
                f"L{slot} Bevel",
                inputs={
                    "Mesh": solid,
                    "Bevel": gi["Bevel"],
                    "Width": gi["Bevel Width"],
                    "Segments": gi["Segments"],
                    "Profile": gi["Profile"],
                    "Profile Type": gi["Profile Type"],
                    "Profile Curve": gi["Profile Curve"],
                    "Depth": depth,
                },
            )
            capped = g.group(
                et_dense_caps.NAME,
                f"L{slot} Dense Caps",
                inputs={
                    "Mesh": bevel["Mesh"],
                    "Grid": solid_node["Grid"],
                    "Cell Size": solid_node["Cell"],
                    "Front Material": front,
                },
            )["Mesh"]
            if glyph_cache.ENABLED:

                def on_every_letter(built, label: str, cached=cached, cache: dict = cache):
                    every = glyph_cache.expand(g, built, cache["Letters"], domain="FACE", label=label)
                    return g.switch("GEOMETRY", cached, built, every, name=f"{label} of Level")[0]

                capped = on_every_letter(capped, f"L{slot} Mesh")
                solid = on_every_letter(solid, f"L{slot} Reference")
            with_uv = g.group(
                et_uv.NAME,
                f"L{slot} Text UV",
                inputs={
                    "Mesh": capped,
                    "Reference": solid,
                    "UV": gi["UV"],
                    "Depth": depth,
                    "Radius": bevel["Radius"],
                    "Profile": bevel["Profile"],
                    "Profile Length": bevel["Profile Length"],
                    "Segments": bevel["Segments"],
                    "Normalize to Text": gi["Normalize to Text"],
                    "Scale": gi["UV Scale"],
                },
            )["Mesh"]
            finished = g.group(
                et_finish.NAME,
                f"L{slot} Finish",
                inputs={
                    "Mesh": with_uv,
                    "Side Material": front,
                    "Bevel Material": front,
                    "Smooth Angle": gi["Smooth Angle"],
                },
            )["Mesh"]
            finished = g.store(
                finished, "et_face_group", FACE_LEVEL, domain="FACE", data_type="INT", name=f"L{slot} Group Level"
            )[0]
            # one material for the whole level, the front material when the slot has none
            none = g.node(
                "FunctionNodeCompare",
                f"L{slot} No Material",
                props={"data_type": "MATERIAL", "operation": "EQUAL"},
                inputs={"A": gi[n(slot, "Material")]},
            )[0]
            paint = g.switch("MATERIAL", none, gi[n(slot, "Material")], front, name=f"L{slot} Material")[0]
            painted = g.node(
                "GeometryNodeSetMaterial", f"L{slot} Set Material", inputs={"Geometry": finished, "Material": paint}
            )[0]
            # place: scale about the centre of the text in the text plane, then shift along the depth;
            # p' = c + (p - c) * s + shift = p * (s, s, 1) + (c * (1 - s) + shift)
            scale = gi[n(slot, "Scale")]
            scale_xy = g.combine_xyz(scale, scale, 1.0, name=f"L{slot} Scale XY")[0]
            one_minus = g.math("SUBTRACT", 1.0, scale, name=f"L{slot} 1 - Scale")[0]
            translation = g.vmath(
                "ADD",
                g.vmath("SCALE", centre_xy, scale=one_minus, name=f"L{slot} Centre Term")[0],
                g.combine_xyz(0.0, 0.0, gi[n(slot, "Shift")], name=f"L{slot} Shift Z")[0],
                name=f"L{slot} Translation",
            )[0]
            placed = g.node(
                "GeometryNodeTransform",
                f"L{slot} Place",
                inputs={"Geometry": painted, "Translation": translation, "Scale": scale_xy},
            )[0]
            # the letter's pivot moves with its copy, so the animation turns the copy about its own letter
            pivot = g.named("et_pivot", "FLOAT_VECTOR", name=f"L{slot} Pivot")["Attribute"]
            pivot_moved = g.vmath(
                "ADD",
                g.vmath("MULTIPLY", pivot, scale_xy, name=f"L{slot} Pivot Scaled")[0],
                translation,
                name=f"L{slot} Pivot Moved",
            )[0]
            placed = g.store(placed, "et_pivot", pivot_moved, data_type="FLOAT_VECTOR", name=f"L{slot} Move Pivot")[0]
            # et_char_index is the letter's own index again; a level that is off leaves no material slot behind
            placed = g.store(placed, "et_char_index", letter, data_type="INT", name=f"L{slot} Letter Index")[0]
            levels.append(
                g.node(
                    "GeometryNodeSwitch",
                    f"L{slot} Mesh",
                    props={"input_type": "GEOMETRY"},
                    inputs={"Switch": is_on, "True": placed},
                )[0]
            )

    with g.frame("Join"):
        gi = g.inputs("Mesh", label="Join")
        joined = g.node("GeometryNodeJoinGeometry", "Text + Levels", inputs={"Geometry": [gi["Mesh"], *levels]})[0]
        # without a level the text passes through untouched: same mesh, same material slots as before
        with_levels = g.switch("GEOMETRY", any_level, gi["Mesh"], joined, name="Levels?")[0]
        g.set_output("Mesh", with_levels)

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
        # Order of work, not a value (docs/03 "Glyph cache"): the probe waits for the mesh. Its outlines are put
        # on every letter by small steps on one thread; before the levels they let the worker threads fall
        # asleep, after the mesh they cost nothing.
        built = g.node(
            "GeometryNodeAttributeDomainSize",
            "Mesh Built",
            props={"component": "MESH"},
            inputs={"Geometry": with_levels},
        )["Point Count"]
        after_mesh = g.compare("GREATER_EQUAL", built, 0, data_type="INT", name="After the Mesh")[0]
        wanted = g.boolean("AND", wanted, after_mesh, name="Probe after the Mesh")[0]
        probe = g.node(
            "GeometryNodeSwitch",
            "Probe?",
            props={"input_type": "GEOMETRY"},
            inputs={"Switch": wanted, "True": instance},
        )[0]
        g.set_output("Probe", probe)
    return g.finish()
