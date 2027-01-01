"""Effect stage: operator × selection × strength on the finished text mesh.

Prototype of order 25 (docs/08 §3i, point b). One slot: an Effect menu picks the operator, .ET Select gives the
weight per element, Strength scales it (a value here; the engine's timing later, so every effect runs per
letter with the same stagger and easing). The operators are the owner's modules (assets/modules, CC0;
CREDITS.md there), appended into the build file unchanged (modules.py) and each wrapped in a Closure zone
(Blender 5.3) of one signature, the contract every operator meets:

    Geometry, Weight (0..1 per element), Strength, Amount, Scale, Seed, Source  ->  Geometry

Three wrappers stand for the three kinds the test of the modules found (§3h):
  Deform     FN Deform (Bend, Twist, Taper, Stretch about an axis), per letter in the letter's own frame: every
             letter is moved so its pivot sits at the origin, deformed about the origin and moved back, so
             identical letters deform identically; Letter Frame off deforms the whole text about its centre
  Displace   FN Displace, noise along the normal; shows on the Grid fill only (n-gons do not bend, K04)
  Scatter    FN Scatter, Source (or a small sphere) on the selected faces, Amount per area, Scale the size
Custom takes a closure from outside (the group input Operator) with the same signature.

What a module needs to be wrapped: a geometry input and output, a boolean Selection field (gets Weight > 0) and
a float that scales its effect (Mask, Density Factor, Strength: gets Strength × Weight). Its other inputs are
its own parameters, set in the wrapper or read from the stage's inputs: a Closure zone reads the group's inputs
from outside the zone (checked in bpy 5.3.1, docs/03).
"""

from .. import modules
from ..core import GroupBuilder, heading
from . import et_select

NAME = ".ET Effects"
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
    "Deform Mode",
    "Axis",
    "Letter Frame",
    "Amount",
    "Scale",
    "Seed",
    "Source",
)
DEFAULT_SCATTER_RADIUS = 0.02


def build():
    fn = modules.ensure(*OPERATORS.values())
    g = GroupBuilder(NAME, description="One effect on the text: operator × selection × strength.")
    # prototype: no group uses this one yet, and Blender drops an unused hidden group from the saved file; the
    # fake user goes when the stage is wired into ET Text Mesh
    g.tree.use_fake_user = True
    g.input("Mesh", "geometry")
    with g.panel(heading("Effect"), description="Operator, its strength and its parameters."):
        g.input("Effect", "menu", description="None, Deform, Displace, Scatter, or Custom (the Operator closure).")
        g.input("Operator", "closure", description="Custom: a closure with the operator contract (the group's note).")
        g.input("Strength", "float", 1.0, min=0.0, max=1.0, description="0..1; a value, or the engine's timing.")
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
        g.input("Source", "geometry", description="Scatter: what to place; empty places a small sphere.")
    et_select.declare_inputs(g, decorated=True)
    g.output("Mesh", "geometry")
    g.menu_default("Effect", "None")
    g.menu_default("Deform Mode", "Twist")
    g.menu_default("Axis", "Y")
    for field, value in et_select.MENU_DEFAULTS:
        g.menu_default(field, value)

    with g.frame("Selection"):
        gi = g.inputs("Mesh", *et_select.SELECT_INPUTS, label="Selection")
        weight = g.group(
            et_select.NAME, inputs={"Geometry": gi["Mesh"], **{name: gi[name] for name in et_select.SELECT_INPUTS}}
        )["Weight"]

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
        gi = g.inputs("Mesh", "Effect", "Operator", "Strength", "Amount", "Scale", "Seed", "Source", label="Apply")
        closures["Custom"] = gi["Operator"]
        chosen = g.menu("Effect", {name: closures[name] for name in EFFECTS}, type="CLOSURE", select=gi["Effect"])[0]
        result = g.evaluate(
            chosen,
            CONTRACT_IN,
            CONTRACT_OUT,
            {
                "Geometry": gi["Mesh"],
                "Weight": weight,
                "Strength": gi["Strength"],
                "Amount": gi["Amount"],
                "Scale": gi["Scale"],
                "Seed": gi["Seed"],
                "Source": gi["Source"],
            },
            name="Run Operator",
        )["Geometry"]
    g.set_output("Mesh", result)
    return g.finish()
