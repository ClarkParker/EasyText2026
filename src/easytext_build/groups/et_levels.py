"""Levels: stacked copies of the text inside one object (order 20, first cut).

A level is an inset or outset of the glyph outlines, built like the text itself (same Depth, Bevel and UVs),
shifted in depth, scaled from the centre of the text block and painted with one material. The 2D offset is a
bake by the add-on (`extension/easy_text/levels.py`, pyclipper; docs/08 §3c): the object's own mesh holds the
baked loops (input `Outline`), one closed edge loop per contour, with et_level, et_char_index, et_letter_index,
et_word_index, et_line_index and et_pivot on its points. This group runs the text's stages on them per level
(Outline Clean, Solid, Bevel, Text UV, Finish), so a level has the face groups and attributes of the text and
animates with its letters.

For the bake the group exports the cleaned glyph outline as invisible instances (output `Outline Export`): one
instance per outline point with the point's attributes and easytext_outline_curve, the index of its contour.
ET Text Mesh joins them to the result after the animation, so they stay in rest position; the add-on reads them
through `Object.evaluated_geometry().instances_pointcloud()` (bpy_geometry_set.cc, v5.3.1). An Instance on
Points node whose Instance input stays empty makes instances that draw nothing (node_geo_instance_on_points.cc,
v5.3.1: `params.get_input<GeometrySet>("Instance")`, an empty set). Without a level on, the export is empty."""

from ..core import GroupBuilder, heading, subheading
from . import et_bevel, et_finish, et_outline, et_profile, et_solid, et_uv

NAME = ".ET Levels"
SLOTS = 5
LEVEL_ATTRIBUTE = "et_level"  # on the points of the baked loops: the level of the contour, 1-based
# On the exported instances: the contour a point belongs to. Not an et_* name: the animation's cleanup removes
# et_* from the mesh only, but the name stays clear of that pattern on purpose.
CURVE_ATTRIBUTE = "easytext_outline_curve"
# Per-slot fields; "" is the panel toggle. Prefixed "Level N " so the ET Text Mesh interface stays unique.
SLOT_FIELDS = ("", "Offset", "Depth Shift", "Scale", "Material")
# Inputs of the text's mesh stages that the levels share (same names as .ET Mesh Generation).
SHARED_INPUTS = (
    "Resolution",
    "Simplify",
    "Fill Mode",
    "Fill Rule",
    "Depth",
    "Bevel",
    "Bevel Width",
    "Segments",
    "Profile",
    "Profile Type",
    "Profile Curve",
    "Smooth Angle",
    "UV",
    "Normalize to Text",
    "UV Scale",
)


def slot_input(slot: int, field: str) -> str:
    """Interface name of a slot field: 'Level 2' (toggle), 'Level 2 Offset', ..."""
    return f"Level {slot}" if not field else f"Level {slot} {field}"


LEVEL_INPUTS = tuple(slot_input(slot, field) for slot in range(1, SLOTS + 1) for field in SLOT_FIELDS)


def declare_inputs(g: GroupBuilder, *, decorated: bool) -> None:
    """The level inputs as panels; shared by this group (decorated headings) and ET Text Mesh (plain).

    Hidden in the modifier panel like the layer slots: the sidebar draws the stack (the Levels panel), the node
    editor shows the sockets."""
    h = heading if decorated else (lambda name: name)
    sub = subheading if decorated else (lambda name: name)
    with g.panel(
        h("Levels"),
        description="Up to five copies of the text: each an inset or outset of the outline, shifted in depth, "
        "scaled from the centre, with a material of its own. The offset is baked by the add-on.",
        default_closed=True,
    ):
        for slot in range(1, SLOTS + 1):

            def inp(field: str, type: str, default=None, *, slot: int = slot, **kwargs) -> None:
                g.input(slot_input(slot, field), type, default, hide_in_modifier=True, **kwargs)

            with g.panel(sub(f"Level {slot}"), description=f"Level {slot}.", default_closed=True):
                inp("", "bool", False, panel_toggle=True)
                inp(
                    "Offset",
                    "float",
                    0.0,
                    min=-1.0,
                    max=1.0,
                    subtype="DISTANCE",
                    description="Outset (positive) or inset of the outline; the add-on bakes it when it changes.",
                )
                inp(
                    "Depth Shift",
                    "float",
                    0.0,
                    min=-10.0,
                    max=10.0,
                    subtype="DISTANCE",
                    description="Shift along the depth; negative puts the level behind the text.",
                )
                inp("Scale", "float", 1.0, min=0.01, max=10.0, description="Scale from the centre of the text block.")
                inp("Material", "material", description="Material of the whole level; empty = the text's materials.")


def _is_none(g: GroupBuilder, material, name: str):
    """True when a material input is empty (Compare on data-blocks, as in GroupBuilder.fallback)."""
    return g.node(
        "FunctionNodeCompare", name, props={"data_type": "MATERIAL", "operation": "EQUAL"}, inputs={"A": material}
    )[0]


def _geometry_switch(g: GroupBuilder, condition, true, name: str):
    """Switch with an empty geometry on False (a geometry socket has no default to set)."""
    return g.node(
        "GeometryNodeSwitch", name, props={"input_type": "GEOMETRY"}, inputs={"Switch": condition, "True": true}
    )[0]


def build():
    g = GroupBuilder(
        NAME,
        description="Stacked copies of the text from the outlines the add-on baked: offset, depth shift, scale, "
        "one material per level.",
        color_tag="GEOMETRY",
        default_width=320,
    )

    # ------------------------------------------------------------------ Interface
    g.input("Mesh", "geometry", description="The finished text.")
    g.input("Outline", "geometry", description="The object's own mesh: the baked level outlines.")
    g.input("Curves", "geometry", description="The cleaned glyph outlines, for the export.")
    g.input("Resolution", "int", 12, min=1, max=64)
    g.input("Simplify", "float", 0.5, min=0.0, max=10.0)
    g.input("Fill Mode", "menu")
    g.input("Fill Rule", "menu")
    g.input("Depth", "float", 0.1, min=0.0, max=10.0, subtype="DISTANCE")
    g.input("Bevel", "bool", False)
    g.input("Bevel Width", "float", 0.01, min=0.0, max=1.0, subtype="DISTANCE")
    g.input("Segments", "int", 3, min=1, max=16)
    g.input("Profile", "float", 0.5, min=0.0, max=1.0, subtype="FACTOR")
    g.input("Profile Type", "menu", description=et_profile.TYPE_DESCRIPTION)
    g.input("Profile Curve", "object", description=et_profile.CURVE_DESCRIPTION)
    g.input("Smooth Angle", "float", 30.0, min=0.0, max=180.0)
    g.input("UV", "bool", True)
    g.input("Normalize to Text", "bool", True)
    g.input("UV Scale", "float", 1.0, min=0.0001, max=1000.0)
    declare_inputs(g, decorated=True)
    g.output("Mesh", "geometry", description="The text with its levels.")
    g.output(
        "Outline Export",
        "geometry",
        description="The glyph outline as invisible instances for the add-on's bake; empty without a level.",
    )
    for name, value in (("Fill Mode", "N-gons"), ("Fill Rule", "Even-Odd"), ("Profile Type", "Round")):
        g.menu_default(name, value)

    # ------------------------------------------------------------------ Centre of the text block
    with g.frame("Centre"):
        gi = g.inputs("Mesh", label="Centre")
        bounds = g.node("GeometryNodeBoundBox", "Text Bounds", inputs={"Geometry": gi["Mesh"]})
        centre = g.vmath(
            "SCALE", g.vmath("ADD", bounds["Min"], bounds["Max"], name="Min + Max")[0], scale=0.5, name="Centre"
        )[0]
        # The text lies in XY and is extruded along +Z (.ET Solid): the levels scale in the text plane only.
        centre_xy = g.vmath("MULTIPLY", centre, (1.0, 1.0, 0.0), name="Centre XY")[0]

    # ------------------------------------------------------------------ One level per slot
    levels = []
    for slot in range(1, SLOTS + 1):
        with g.frame(f"Level {slot}"):
            names = [slot_input(slot, field) for field in SLOT_FIELDS]
            gi = g.inputs("Outline", *names, *SHARED_INPUTS, label=f"Level {slot}")

            def n(field: str, slot: int = slot, gi=gi):
                return gi[slot_input(slot, field)]

            level_of_point = g.named(LEVEL_ATTRIBUTE, "INT", name=f"Level of Point {slot}")["Attribute"]
            is_level = g.compare("EQUAL", level_of_point, slot, data_type="INT", name=f"Is Level {slot}")[0]
            loops = g.node(
                "GeometryNodeSeparateGeometry",
                f"Loops {slot}",
                props={"domain": "POINT"},
                inputs={"Geometry": gi["Outline"], "Selection": is_level},
            )["Selection"]
            loops = _geometry_switch(g, n(""), loops, f"Level {slot} On")  # a level that is off costs nothing
            curves = g.node("GeometryNodeMeshToCurve", f"Loops to Curves {slot}", inputs={"Mesh": loops})["Curve"]
            # the text's stages: the level gets the same outline cleaning, fill, extrusion, bevel and UVs
            clean = g.group(
                et_outline.NAME,
                f"Outline Clean {slot}",
                inputs={
                    "Curves": curves,
                    "Resolution": gi["Resolution"],
                    "Simplify": gi["Simplify"],
                    "Bevel": gi["Bevel"],
                },
            )["Curves"]
            solid = g.group(
                et_solid.NAME,
                f"Solid {slot}",
                inputs={
                    "Curves": clean,
                    "Fill Mode": gi["Fill Mode"],
                    "Fill Rule": gi["Fill Rule"],
                    "Depth": gi["Depth"],
                },
            )["Mesh"]
            bevel = g.group(
                et_bevel.NAME,
                f"Bevel {slot}",
                inputs={
                    "Mesh": solid,
                    "Bevel": gi["Bevel"],
                    "Width": gi["Bevel Width"],
                    "Segments": gi["Segments"],
                    "Profile": gi["Profile"],
                    "Profile Type": gi["Profile Type"],
                    "Profile Curve": gi["Profile Curve"],
                    "Depth": gi["Depth"],
                },
            )
            with_uv = g.group(
                et_uv.NAME,
                f"Text UV {slot}",
                inputs={
                    "Mesh": bevel["Mesh"],
                    "Reference": solid,
                    "UV": gi["UV"],
                    "Depth": gi["Depth"],
                    "Radius": bevel["Radius"],
                    "Profile": bevel["Profile"],
                    "Profile Length": bevel["Profile Length"],
                    "Segments": bevel["Segments"],
                    "Normalize to Text": gi["Normalize to Text"],
                    "Scale": gi["UV Scale"],
                },
            )["Mesh"]
            finished = g.group(
                et_finish.NAME, f"Finish {slot}", inputs={"Mesh": with_uv, "Smooth Angle": gi["Smooth Angle"]}
            )["Mesh"]
            # one material for the whole level; without one the level keeps the text's materials
            painted = g.node(
                "GeometryNodeSetMaterial",
                f"Level Material {slot}",
                inputs={"Geometry": finished, "Material": n("Material")},
            )[0]
            no_material = _is_none(g, n("Material"), f"No Material {slot}")
            level = g.switch("GEOMETRY", no_material, painted, finished, name=f"Own Material {slot}")[0]
            # place: scale about the centre of the text block in the text plane, then shift along the depth;
            # p' = c + (p - c) * s + shift = p * (s, s, 1) + (c * (1 - s) + shift)
            scale = n("Scale")
            scale_xy = g.combine_xyz(scale, scale, 1.0, name=f"Scale XY {slot}")[0]
            from_centre = g.vmath(
                "SCALE",
                centre_xy,
                scale=g.math("SUBTRACT", 1.0, scale, name=f"1 - Scale {slot}")[0],
                name=f"Centre Term {slot}",
            )[0]
            shift = g.combine_xyz(0.0, 0.0, n("Depth Shift"), name=f"Shift {slot}")[0]
            translation = g.vmath("ADD", from_centre, shift, name=f"Translation {slot}")[0]
            placed = g.node(
                "GeometryNodeTransform",
                f"Place Level {slot}",
                inputs={"Geometry": level, "Translation": translation, "Scale": scale_xy},
            )[0]
            # the glyph pivot moves with its copy, so the animation turns and scales the copy about it
            pivot = g.named("et_pivot", "FLOAT_VECTOR", name=f"Pivot {slot}")["Attribute"]
            pivot_moved = g.vmath(
                "ADD",
                g.vmath("MULTIPLY", pivot, scale_xy, name=f"Pivot Scaled {slot}")[0],
                translation,
                name=f"Pivot Moved {slot}",
            )[0]
            placed = g.store(placed, "et_pivot", pivot_moved, data_type="FLOAT_VECTOR", name=f"Move Pivot {slot}")[0]
            levels.append(placed)

    # ------------------------------------------------------------------ Join
    with g.frame("Join"):
        gi = g.inputs("Mesh", label="Join")
        joined = g.node("GeometryNodeJoinGeometry", "Text + Levels", inputs={"Geometry": [gi["Mesh"], *levels]})[0]

    # ------------------------------------------------------------------ Outline export for the bake
    with g.frame("Outline Export"):
        toggles = [slot_input(slot, "") for slot in range(1, SLOTS + 1)]
        gi = g.inputs("Curves", *toggles, label="Export")
        any_on = gi[toggles[0]]
        for name in toggles[1:]:
            any_on = g.boolean("OR", any_on, gi[name], name=f"{name} or Earlier")[0]
        contour = g.node("GeometryNodeInputIndex", "Contour Index")[0]
        tagged = g.store(
            gi["Curves"], CURVE_ATTRIBUTE, contour, domain="CURVE", data_type="INT", name="Store Contour Index"
        )[0]
        # Curve to Points (Evaluated) keeps the points in contour order and carries the point and the curve
        # attributes (node_geo_curve_to_points.cc, v5.3.1: copy_curve_domain_attributes); a cyclic contour gives
        # its points once, without repeating the first.
        points = g.node(
            "GeometryNodeCurveToPoints", "Outline Points", inputs={"Curve": tagged}, props={"mode": "EVALUATED"}
        )["Points"]
        instances = g.node("GeometryNodeInstanceOnPoints", "Outline Instances", inputs={"Points": points})["Instances"]
        export = _geometry_switch(g, any_on, instances, "Export When a Level Is On")

    g.set_output("Mesh", joined)
    g.set_output("Outline Export", export)
    return g.finish()
