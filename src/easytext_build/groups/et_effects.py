"""ET Effect: one effect on a finished text, as its own modifier after ET Text Mesh (way B of order 26).

Every effect is a modifier of its own: an Effect menu picks the operator, .ET Select gives the weight per
element, Strength scales it, and the stack of modifiers is the list of effects (the sidebar adds, removes and
moves them like levels). The text hands its letter data down as attributes (et_char_index, et_letter_index,
et_word_index, et_line_index, et_pivot, et_face_group, et_weight, et_color, et_layer; .ET Animation keeps
them and moves et_pivot with the letter), so a later modifier still knows the letters and their frames.
Follow Animation multiplies the weight by how far the letter's animation has arrived (1 - et_weight: the engine
stores how far a letter still is from its rest pose, 1 before an In starts, 0 once it rests, 1 after an Out),
so an effect appears with its letter, with the same stagger and easing (§4 item 18); a text without animation
counts as arrived.

The operators are the owner's modules (assets/modules, CC0; CREDITS.md there), appended into the build file
unchanged and unmarked (modules.py) and each wrapped in a Closure zone (Blender 5.3) of one signature, the
contract every operator meets:

    Geometry, Weight (0..1 per element), Strength, Amount, Scale, Seed, Source  ->  Geometry

Three wrappers stand for the three kinds the test of the modules found (§3h):
  Deform     FN Deform (Bend, Twist, Taper, Stretch about an axis), per letter in the letter's own frame: every
             letter is moved so its pivot sits at the origin, deformed about the origin and moved back, so
             identical letters deform identically; Letter Frame off deforms the whole text about its centre
  Displace   FN Displace, noise along the normal; shows on the Grid fill only (n-gons do not bend, K04)
  Scatter    FN Scatter, the Object (or Source, or a small sphere) on the selected faces, Amount per area,
             Scale the size; the Object comes in as an instance in the text's space, rotation and scale kept,
             its origin on the surface (order 27 b)
Custom takes a closure from outside (the group input Operator) with the same signature.

What a module needs to be wrapped: a geometry input and output, a boolean Selection field (gets Weight > 0) and
a float that scales its effect (Mask, Density Factor, Strength: gets Strength × Weight). Its other inputs are
its own parameters, set in the wrapper or read from the stage's inputs: a Closure zone reads the group's inputs
from outside the zone (checked in bpy 5.3.1, docs/03).
"""

from .. import catalog, modules
from ..core import GroupBuilder
from . import et_select

NAME = "ET Effect"
EFFECTS = ("None", "Deform", "Displace", "Scatter", "Custom")
OPERATORS = {"Deform": "FN Deform", "Displace": "FN Displace", "Scatter": "FN Scatter"}  # effect -> module group
# The operator contract: inputs and outputs of every closure the stage evaluates.
CONTRACT_IN = {
    "Geometry": "GEOMETRY",
    "Weight": "FLOAT",
    "Strength": "FLOAT",
    "Amount": "FLOAT",
    "Scale": "FLOAT",
    "Seed": "INT",
    "Source": "GEOMETRY",
}
CONTRACT_OUT = {"Geometry": "GEOMETRY"}
EFFECT_INPUTS = (
    "Effect",
    "Operator",
    "Strength",
    "Follow Animation",
    "Deform Mode",
    "Axis",
    "Letter Frame",
    "Amount",
    "Scale",
    "Seed",
    "Object",
    "Source",
)
DEFAULT_SCATTER_RADIUS = 0.02


def build():
    fn = modules.ensure(*OPERATORS.values())
    g = GroupBuilder(
        NAME,
        description="One effect on an Easy Text: operator × selection × strength, as a modifier after the text.",
        is_modifier=True,
        catalog=catalog.TEXT,
        color_tag="GEOMETRY",
        default_width=240,
    )
    g.input("Geometry", "geometry")
    with g.panel("Effect", description="Operator, its strength and its parameters."):
        g.input("Effect", "menu", description="None, Deform, Displace, Scatter, or Custom (the Operator closure).")
        g.input(
            "Operator",
            "closure",
            description="Custom: a closure with the operator contract (the group's note); wired in the node editor.",
            hide_in_modifier=True,
        )
        g.input("Strength", "float", 1.0, min=0.0, max=1.0, description="0..1: how much of the effect.")
        g.input(
            "Follow Animation",
            "bool",
            False,
            description="Scale the effect by how far each letter's animation has arrived: none while the letter "
            "is still away, full once it rests (1 - et_weight from ET Text Mesh); no animation counts as arrived.",
        )
        g.input("Deform Mode", "menu", description="Deform: Bend, Twist, Taper or Stretch (FN Deform).")
        g.input("Axis", "menu", description="Deform: the axis in the text's space (X along the line, Y up, Z depth).")
        g.input(
            "Letter Frame",
            "bool",
            True,
            description="Deform: every letter about its own pivot; off: the whole text about its centre.",
        )
        g.input(
            "Amount",
            "float",
            1.0,
            min=-1000.0,
            max=1000.0,
            description="Deform: degrees (Bend, Twist); Displace: height; Scatter: instances per area.",
        )
        g.input(
            "Scale",
            "float",
            1.0,
            min=0.0001,
            max=1000.0,
            description="Deform: factor (Taper, Stretch); Displace: noise scale; Scatter: instance size.",
        )
        g.input("Seed", "int", 0, min=0, max=10000, description="Displace and Scatter.")
        g.input(
            "Object",
            "object",
            description="Scatter: an object to place, with its rotation and scale, its origin on the surface "
            "(Object Info, relative, as an instance); empty: Source, or a small sphere.",
        )
        g.input(
            "Source",
            "geometry",
            description="Scatter, as a node: what to place when no Object is set; empty places a small sphere.",
        )
    et_select.declare_inputs(g, decorated=False)
    g.output("Geometry", "geometry")
    g.menu_default("Effect", "None")
    g.menu_default("Deform Mode", "Twist")
    g.menu_default("Axis", "Y")
    for field, value in et_select.MENU_DEFAULTS:
        g.menu_default(field, value)

    # The text's output is its mesh plus the outline probe of the levels, an instance (.ET Levels); a text with
    # Scatter before this one may carry realized instances too. The operators see the mesh alone; the rest
    # passes by and is joined again at the end.
    with g.frame("Parts"):
        gi = g.inputs("Geometry", label="Parts")
        parts = g.node("GeometryNodeSeparateComponents", "Mesh and Rest", inputs={"Geometry": gi["Geometry"]})
        mesh_in = parts["Mesh"]
        rest = g.node(
            "GeometryNodeJoinGeometry",
            "Rest",
            inputs={"Geometry": [parts["Instances"], parts["Curve"], parts["Point Cloud"], parts["Volume"]]},
        )[0]

    with g.frame("Selection"):
        gi = g.inputs("Follow Animation", *et_select.SELECT_INPUTS, label="Selection")
        selected = g.group(
            et_select.NAME, inputs={"Geometry": mesh_in, **{name: gi[name] for name in et_select.SELECT_INPUTS}}
        )["Weight"]
        away = g.named("et_weight", "FLOAT", name="Letter Away")  # 0 at rest, 1 fully displaced
        arrived = g.switch(
            "FLOAT", away["Exists"], 1.0, g.math("SUBTRACT", 1.0, away["Attribute"], name="1 - Away")[0], name="Arrived"
        )[0]
        follow = g.switch("FLOAT", gi["Follow Animation"], 1.0, arrived, name="Follow?")[0]
        weight = g.math("MULTIPLY", selected, follow, name="Weight")[0]

    def operator(name):
        """A closure zone with the contract, plus the two fields every wrapper hands to its module."""
        zone_in, zone_out = g.closure(name, CONTRACT_IN, CONTRACT_OUT)
        selected = g.compare("GREATER_THAN", zone_in["Weight"], 0.0, name=f"{name}: Selected")[0]
        strength = g.math("MULTIPLY", zone_in["Strength"], zone_in["Weight"], name=f"{name}: Strength × Weight")[0]
        return zone_in, zone_out, selected, strength

    closures = {}
    with g.frame("None"):
        zone_in, zone_out = g.closure("Pass", CONTRACT_IN, CONTRACT_OUT)
        g.set_input(zone_out, "Geometry", zone_in["Geometry"])
        closures["None"] = zone_out["Closure"]

    with g.frame("Deform"):
        gi = g.inputs("Deform Mode", "Axis", "Letter Frame", label="Deform")
        zone_in, zone_out, selected, mask = operator("Deform")
        # the frame: the letter's pivot (et_pivot, from .ET Solid) or the centre of the whole text at the origin
        bounds = g.node("GeometryNodeBoundBox", "Text Bounds", inputs={"Geometry": zone_in["Geometry"]})
        centre = g.vmath(
            "SCALE", g.vmath("ADD", bounds["Min"], bounds["Max"], name="Min + Max")[0], scale=0.5, name="Text Centre"
        )[0]
        pivot = g.named("et_pivot", "FLOAT_VECTOR", name="Letter Pivot")["Attribute"]
        origin = g.switch("VECTOR", gi["Letter Frame"], centre, pivot, name="Frame Origin")[0]
        framed = g.node(
            "GeometryNodeSetPosition",
            "To Frame",
            inputs={
                "Geometry": zone_in["Geometry"],
                "Offset": g.vmath("SCALE", origin, scale=-1.0, name="- Origin")[0],
            },
        )[0]
        deformed = g.group(
            fn["FN Deform"],
            inputs={
                "Geometry": framed,
                "Mode": gi["Deform Mode"],
                "Axis": gi["Axis"],
                "Angle": g.math("RADIANS", zone_in["Amount"], name="Angle")[0],
                "Factor": zone_in["Scale"],
                "Pivot": "Origin",
                "Mask": mask,
                "Selection": selected,
            },
        )["Geometry"]
        back = g.node("GeometryNodeSetPosition", "From Frame", inputs={"Geometry": deformed, "Offset": origin})[0]
        g.set_input(zone_out, "Geometry", back)
        closures["Deform"] = zone_out["Closure"]

    with g.frame("Displace"):
        zone_in, zone_out, selected, mask = operator("Displace")
        displaced = g.group(
            fn["FN Displace"],
            inputs={
                "Geometry": zone_in["Geometry"],
                "Source": "Noise",
                "Direction": "Normal",
                "Strength": zone_in["Amount"],
                "Mask": mask,
                "Selection": selected,
                "Noise Scale": zone_in["Scale"],
                "Seed": zone_in["Seed"],
            },
        )["Geometry"]
        g.set_input(zone_out, "Geometry", displaced)
        closures["Displace"] = zone_out["Closure"]

    with g.frame("Scatter"):
        zone_in, zone_out, selected, density_factor = operator("Scatter")
        given = g.node("GeometryNodeRealizeInstances", "Source Realized", inputs={"Geometry": zone_in["Source"]})[0]
        has_source = g.compare(
            "GREATER_THAN",
            g.node(
                "GeometryNodeAttributeDomainSize",
                "Source Size",
                props={"component": "MESH"},
                inputs={"Geometry": given},
            )["Point Count"],
            0,
            data_type="INT",
            name="Has Source",
        )[0]
        sphere = g.node(
            "GeometryNodeMeshIcoSphere", "Default Sphere", inputs={"Radius": DEFAULT_SCATTER_RADIUS, "Subdivisions": 2}
        )["Mesh"]
        instance = g.switch("GEOMETRY", has_source, sphere, given, name="Instance")[0]
        instances = g.group(
            fn["FN Scatter"],
            inputs={
                "Surface": zone_in["Geometry"],
                "Instance": instance,
                "On": "Faces",
                "Method": "Random",
                "Density": zone_in["Amount"],
                "Density Factor": density_factor,
                "Selection": selected,
                "Seed": zone_in["Seed"],
                "Scale Min": zone_in["Scale"],
                "Scale Max": zone_in["Scale"],
                "Realize": True,
            },
        )["Instances"]
        scattered = g.node(
            "GeometryNodeJoinGeometry", "Text + Scatter", inputs={"Geometry": [zone_in["Geometry"], instances]}
        )[0]
        g.set_input(zone_out, "Geometry", scattered)
        closures["Scatter"] = zone_out["Closure"]

    with g.frame("Apply"):
        gi = g.inputs("Effect", "Operator", "Strength", "Amount", "Scale", "Seed", "Object", "Source", label="Apply")
        # A modifier cannot take a geometry: the Object stands in for Source. Relative space keeps the object's
        # rotation and scale towards the text; its location is taken out again, so the object's origin is what
        # lands on the surface (the realize inside Scatter would bake the offset in otherwise).
        info = g.node(
            "GeometryNodeObjectInfo",
            "Scatter Object",
            props={"transform_space": "RELATIVE"},
            inputs={"Object": gi["Object"], "As Instance": True},
        )
        at_origin = g.node(
            "GeometryNodeTransform",
            "Object at Its Origin",
            inputs={
                "Geometry": info["Geometry"],
                "Translation": g.vmath("SCALE", info["Location"], scale=-1.0, name="Minus Location")[0],
            },
        )[0]
        has_object = g.compare(
            "GREATER_THAN",
            g.node(
                "GeometryNodeAttributeDomainSize",
                "Object Given",
                props={"component": "INSTANCES"},
                inputs={"Geometry": info["Geometry"]},
            )["Instance Count"],
            0,
            data_type="INT",
            name="Has Object",
        )[0]
        source = g.switch("GEOMETRY", has_object, gi["Source"], at_origin, name="Object or Source")[0]
        closures["Custom"] = gi["Operator"]
        chosen = g.menu("Effect", {name: closures[name] for name in EFFECTS}, type="CLOSURE", select=gi["Effect"])[0]
        result = g.evaluate(
            chosen,
            CONTRACT_IN,
            CONTRACT_OUT,
            {
                "Geometry": mesh_in,
                "Weight": weight,
                "Strength": gi["Strength"],
                "Amount": gi["Amount"],
                "Scale": gi["Scale"],
                "Seed": gi["Seed"],
                "Source": source,
            },
            name="Run Operator",
        )["Geometry"]
        out = g.node("GeometryNodeJoinGeometry", "Mesh + Rest", inputs={"Geometry": [result, rest]})[0]
    g.set_output("Geometry", out)
    return g.finish()
