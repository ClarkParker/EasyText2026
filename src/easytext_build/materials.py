"""Default materials used as defaults on the material inputs of the groups (CC0, part of the asset file).

Every material has a small, readable shader tree: Principled BSDF and Material Output in a frame that carries the
material's name, and a note that says what the material is for and where the text is edited (the v2.1 materials
carried the same kind of note). The text objects get the materials as slots, so the shader editor shows them.
"""

import bpy

from . import style

DEFAULTS = {
    # Name: (Base Color RGBA, Roughness, Metallic)
    "ET Front": ((0.85, 0.85, 0.85, 1.0), 0.35, 0.0),
    "ET Side": ((0.35, 0.35, 0.38, 1.0), 0.45, 0.0),
    "ET Bevel": ((0.95, 0.75, 0.25, 1.0), 0.25, 0.6),
    "ET Plate": ((0.11, 0.11, 0.13, 1.0), 0.5, 0.0),
    "ET Tint": ((0.8, 0.8, 0.8, 1.0), 0.4, 0.0),
}
SLOT_ORDER = tuple(DEFAULTS)  # material slots of a text object, in this order
ROLES = {
    "ET Front": "Front and back face",
    "ET Side": "Sides",
    "ET Bevel": "Bevel",
    "ET Plate": "Base plate",
    "ET Tint": "Colour layers",
}
TINT = "ET Tint"  # the one material of the colour layers: its Base Color is the face attribute et_color
TINT_ATTRIBUTE = "et_color"

FRAME = "[Material]"
OUTPUT_X = 340.0  # Material Output right of the Principled BSDF (240 wide)
NOTE_SIZE = (340.0, 150.0)  # label and three lines of at most 40 characters; room for a fourth if one wraps
NOTE_Y = -170.0  # under the Material Output
NOTE = "{role} of the text.\nChange it: Easy Text > Material.\nEdit the text: Geometry Node Editor."
NOTES = {TINT: "Colour layers of the text.\nThe colour is the face attribute\net_color, set by the layer."}
ATTRIBUTE_X = -300.0  # the Attribute node of ET Tint, left of the Principled BSDF


def _decorate(mat: bpy.types.Material, bsdf: bpy.types.Node, out: bpy.types.Node) -> None:
    """Frame, positions and the note; done once per material."""
    tree = mat.node_tree
    if tree.nodes.get(FRAME) is not None:
        return
    frame = tree.nodes.new("NodeFrame")
    frame.name = FRAME
    frame.label = mat.name
    frame.label_size = 20
    frame.shrink = True
    frame.use_custom_color = True
    frame.color = style.CARD_COLOR
    for node in (bsdf, out):
        node.parent = frame
    bsdf.location_absolute = (0.0, 0.0)
    out.location_absolute = (OUTPUT_X, 0.0)
    attribute = tree.nodes.get("Attribute")
    if attribute is not None:
        attribute.parent = frame
        attribute.location_absolute = (ATTRIBUTE_X, 0.0)
    style.note(
        tree,
        "Note",
        NOTES.get(mat.name, NOTE).format(role=ROLES[mat.name]),
        NOTE_SIZE,
        (OUTPUT_X, NOTE_Y),
        parent=frame,
        label="Easy Text",
        text_name=f"{mat.name} – Note",
    )
    for node in tree.nodes:
        node.select = False


def ensure(name: str) -> bpy.types.Material:
    color, roughness, metallic = DEFAULTS[name]
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = next((n for n in tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    out = next((n for n in tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial"), None)
    if bsdf is None:
        bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    if out is None:
        out = tree.nodes.new("ShaderNodeOutputMaterial")
    if not out.inputs["Surface"].is_linked:
        tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if name == TINT and not bsdf.inputs["Base Color"].is_linked:
        attribute = tree.nodes.new("ShaderNodeAttribute")
        attribute.name = "Attribute"
        attribute.attribute_type = "GEOMETRY"
        attribute.attribute_name = TINT_ATTRIBUTE
        tree.links.new(attribute.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = color
    mat.use_fake_user = True  # socket defaults do not count as users; otherwise the materials are lost on load
    _decorate(mat, bsdf, out)
    return mat


def ensure_all() -> dict[str, bpy.types.Material]:
    return {name: ensure(name) for name in DEFAULTS}
