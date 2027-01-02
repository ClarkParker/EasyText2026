"""Operators of the Easy Text sidebar."""

from __future__ import annotations

import math

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty
from bpy_extras.io_utils import ImportHelper

from . import assets, fonts, rigs, update

# A preset sets the inputs it names and leaves the others. The plate belongs to Sign: every other preset
# switches it off, so it never stays behind when another preset follows Sign. Reveal, Typewriter and Bounce
# animate the letters as they are: they leave size, depth and bevel alone.
PRESETS = {
    # identifier: (label, description, {input name: value})
    "HEADLINE": (
        "Headline",
        "Big, flat, clean: no bevel, no plate, no animation",
        {"Size": 1.0, "Depth": 0.1, "Bevel": False, "Plate": False, "Animate": False},
    ),
    "SIGN": (
        "Sign",
        "Bevelled letters on a rounded plate with relief",
        {
            "Depth": 0.12,
            "Bevel": True,
            "Bevel Width": 0.02,
            "Segments": 4,
            "Plate": True,
            "Relief": True,
            "Margin X": 0.5,
            "Margin Y": 0.35,
            "Corner Radius": 0.3,
            "Thickness": 0.2,
            "Animate": False,
        },
    ),
    "REVEAL": (
        "Reveal",
        "Letters rise and turn into place one after the other",
        {
            "Plate": False,
            "Animate": True,
            "Direction": "In",
            "Order": "Left to Right",
            "Basis": "Letters",
            "Easing": "Quad",
            "Ease Direction": "Out",
            "Loop": "Once",
            "Start": 1,
            "Duration": 24,
            "Stagger": 2.0,
            "Stagger Mode": "Frames per Element",
            "Selector": False,
            "Falloff": "None",
            "Offset": (0.0, -1.0, 0.0),
            "Rotation": (0.0, 0.0, math.radians(90.0)),
            "Scale": (1.0, 1.0, 1.0),
            "Center": "Letter",
            "Hide Before Start": True,
            "Bounce": False,
        },
    ),
    "TYPEWRITER": (
        "Typewriter",
        "Letters appear one by one without moving",
        {
            "Plate": False,
            "Animate": True,
            "Direction": "In",
            "Order": "Left to Right",
            "Basis": "Letters",
            "Loop": "Once",
            "Easing": "Linear",
            "Duration": 1,
            "Stagger": 3.0,
            "Stagger Mode": "Frames per Element",
            "Selector": False,
            "Falloff": "None",
            "Offset": (0.0, 0.0, 0.0),
            "Rotation": (0.0, 0.0, 0.0),
            "Scale": (1.0, 1.0, 1.0),
            "Center": "Letter",
            "Hide Before Start": True,
            "Bounce": False,
        },
    ),
    "BOUNCE": (
        "Bounce",
        "A continuous wobble per letter",
        {
            "Plate": False,
            "Animate": True,
            "Offset": (0.0, 0.0, 0.0),
            "Rotation": (0.0, 0.0, 0.0),
            "Scale": (1.0, 1.0, 1.0),
            "Center": "Letter",
            "Hide Before Start": False,
            "Bounce": True,
            "Bounce Strength": (0.0, 0.08, 0.0),
            "Bounce Speed": 1.5,
            "Bounce Phase": 0.12,
        },
    ),
    "DROP": (
        "Drop",
        "Letters fall into place and bounce, from the middle outwards",
        {
            "Plate": False,
            "Animate": True,
            "Direction": "In",
            "Order": "Center Out",
            "Basis": "Letters",
            "Easing": "Bounce",
            "Ease Direction": "Out",
            "Loop": "Once",
            "Start": 1,
            "Duration": 30,
            "Stagger": 2.0,
            "Stagger Mode": "Frames per Element",
            "Offset": (0.0, 1.5, 0.0),
            "Rotation": (0.0, 0.0, 0.0),
            "Scale": (1.0, 1.0, 1.0),
            "Center": "Letter",
            "Selector": False,
            "Falloff": "None",
            "Hide Before Start": True,
            "Bounce": False,
        },
    ),
    "POP": (
        "Pop",
        "Letters pop up from nothing with a little overshoot",
        {
            "Plate": False,
            "Animate": True,
            "Direction": "In",
            "Order": "Left to Right",
            "Basis": "Letters",
            "Easing": "Back",
            "Ease Direction": "Out",
            "Loop": "Once",
            "Start": 1,
            "Duration": 16,
            "Stagger": 1.5,
            "Stagger Mode": "Frames per Element",
            "Offset": (0.0, 0.0, 0.0),
            "Rotation": (0.0, 0.0, 0.0),
            "Scale": (0.0, 0.0, 0.0),
            "Center": "Letter",
            "Selector": False,
            "Falloff": "None",
            "Hide Before Start": True,
            "Bounce": False,
        },
    ),
    "IN_AND_OUT": (
        "In and Out",
        "Words rise in, hold, and sink out again from frame 72",
        {
            "Plate": False,
            "Animate": True,
            "Direction": "In and Out",
            "Order": "Left to Right",
            "Basis": "Words",
            "Easing": "Cubic",
            "Ease Direction": "Out",
            "Loop": "Once",
            "Start": 1,
            "Duration": 20,
            "Stagger": 0.5,
            "Stagger Mode": "Fraction of Duration",
            "Out Start": 72,
            "Out Length": 0.7,
            "Offset": (0.0, -0.6, 0.0),
            "Rotation": (0.0, 0.0, 0.0),
            "Scale": (1.0, 1.0, 1.0),
            "Center": "Letter",
            "Selector": False,
            "Falloff": "None",
            "Hide Before Start": True,
            "Bounce": False,
        },
    ),
}

# What every motion preset below starts from; each entry then names what differs.
_MOTION_BASE = {
    "Plate": False,
    "Animate": True,
    "Direction": "In",
    "Order": "Left to Right",
    "Basis": "Letters",
    "Easing": "Cubic",
    "Ease Direction": "Out",
    "Loop": "Once",
    "Start": 1,
    "Duration": 18,
    "Stagger": 2.0,
    "Stagger Mode": "Frames per Element",
    "Offset": (0.0, 0.0, 0.0),
    "Rotation": (0.0, 0.0, 0.0),
    "Scale": (1.0, 1.0, 1.0),
    "Center": "Letter",
    "Selector": False,
    "Falloff": "None",
    "Hide Before Start": True,
    "Bounce": False,
}

PRESETS.update(
    {
        "RISE": (
            "Rise",
            "Letters rise from below, one after the other",
            {**_MOTION_BASE, "Offset": (0.0, -0.6, 0.0)},
        ),
        "SLIDE_IN": (
            "Slide In",
            "Letters slide in from the left",
            {**_MOTION_BASE, "Offset": (-1.5, 0.0, 0.0), "Easing": "Expo", "Duration": 20, "Stagger": 1.5},
        ),
        "LINE_REVEAL": (
            "Line Reveal",
            "Whole lines rise in, one after the other",
            {
                **_MOTION_BASE,
                "Basis": "Lines",
                "Offset": (0.0, -0.5, 0.0),
                "Duration": 20,
                "Stagger": 0.6,
                "Stagger Mode": "Fraction of Duration",
            },
        ),
        "WORD_POP": (
            "Word Pop",
            "Words pop up one after the other",
            {
                **_MOTION_BASE,
                "Basis": "Words",
                "Center": "Word",
                "Scale": (0.0, 0.0, 0.0),
                "Easing": "Back",
                "Duration": 14,
                "Stagger": 0.6,
                "Stagger Mode": "Fraction of Duration",
            },
        ),
        "ELASTIC": (
            "Elastic Pop",
            "Letters snap in and ring out",
            {**_MOTION_BASE, "Scale": (0.0, 0.0, 0.0), "Easing": "Elastic", "Duration": 30, "Stagger": 1.5},
        ),
        "SPRING_UP": (
            "Spring Up",
            "Letters jump up from below and settle",
            {
                **_MOTION_BASE,
                "Offset": (0.0, -0.8, 0.0),
                "Easing": "Spring",
                "Spring Bounce": 0.5,
                "Duration": 28,
            },
        ),
        "FLIP": (
            "Flip",
            "Letters flip up around their base line",
            {**_MOTION_BASE, "Rotation": (math.radians(90.0), 0.0, 0.0)},
        ),
        "DOOR": (
            "Door",
            "Letters swing in like doors",
            {**_MOTION_BASE, "Rotation": (0.0, math.radians(90.0), 0.0)},
        ),
        "SPIN_IN": (
            "Spin In",
            "Letters spin in and grow",
            {
                **_MOTION_BASE,
                "Rotation": (0.0, 0.0, math.radians(360.0)),
                "Scale": (0.0, 0.0, 0.0),
                "Easing": "Quart",
                "Duration": 24,
            },
        ),
        "SCATTER_IN": (
            "Scatter In",
            "Letters arrive in random order from the front",
            {
                **_MOTION_BASE,
                "Order": "Random",
                "Offset": (0.0, 0.0, 1.5),
                "Easing": "Expo",
                "Duration": 20,
                "Stagger": 1.0,
            },
        ),
        "CLOSE_IN": (
            "Close In",
            "Letters grow in from both ends towards the middle",
            {**_MOTION_BASE, "Order": "Edges In", "Scale": (0.0, 0.0, 0.0), "Duration": 16},
        ),
        "WAVE": (
            "Wave",
            "A wave runs through the letters, again and again",
            {
                **_MOTION_BASE,
                "Loop": "Ping-Pong",
                "Offset": (0.0, 0.25, 0.0),
                "Easing": "Sine",
                "Ease Direction": "In-Out",
                "Duration": 20,
                "Hide Before Start": False,
            },
        ),
        "PULSE": (
            "Pulse",
            "Letters swell in turn, again and again",
            {
                **_MOTION_BASE,
                "Loop": "Ping-Pong",
                "Scale": (1.25, 1.25, 1.25),
                "Easing": "Sine",
                "Ease Direction": "In-Out",
                "Duration": 16,
                "Hide Before Start": False,
            },
        ),
        "UNTYPE": (
            "Untype",
            "Letters vanish one by one, from the end",
            {
                **_MOTION_BASE,
                "Direction": "Out",
                "Order": "Right to Left",
                "Scale": (0.0, 0.0, 0.0),
                "Easing": "Linear",
                "Duration": 2,
                "Stagger": 3.0,
            },
        ),
        "SINK_OUT": (
            "Sink Out",
            "Letters shrink and sink away, one after the other",
            {
                **_MOTION_BASE,
                "Direction": "Out",
                "Offset": (0.0, -0.6, 0.0),
                "Scale": (0.0, 0.0, 0.0),
                "Ease Direction": "In",
            },
        ),
    }
)

# The two groups of the Presets panel; every preset is in exactly one of them.
# Number presets (order 23): the text becomes a number that runs with the frame. They switch the letter
# animation off so the digits stand still while they count, and leave size, depth and bevel alone.
_NUMBER_BASE = {
    "Source": "Number",
    "Start Frame": 1,
    "Rounding": "Nearest",
    "Prefix": "",
    "Suffix": "",
    "Plate": False,
    "Animate": False,
}
NUMBER_PRESETS = ("COUNT_UP", "COUNTDOWN")
PRESETS.update(
    {
        "COUNT_UP": (
            "Count Up",
            "The text is a number that counts from 0 to 100 over 100 frames",
            {
                **_NUMBER_BASE,
                "From": 0.0,
                "To": 100.0,
                "Number Duration": 100,
                "Decimals": 0,
                "Format": "Number",
            },
        ),
        "COUNTDOWN": (
            "Countdown",
            "The text counts down from 10 to 0, one step a second at 24 fps",
            # Rounding Up: every number shows for its whole second, 0 only when the time is up
            {
                **_NUMBER_BASE,
                "From": 10.0,
                "To": 0.0,
                "Number Duration": 240,
                "Decimals": 0,
                "Format": "Number",
                "Rounding": "Up",
            },
        ),
    }
)

PRESET_GROUPS = (
    ("Look", ("HEADLINE", "SIGN")),
    ("Motion", tuple(key for key in PRESETS if key not in ("HEADLINE", "SIGN") + NUMBER_PRESETS)),
    ("Number", NUMBER_PRESETS),
)


def _own(value):
    """A copy of an input's value that outlives a later change (a vector is a view into the property)."""
    if value is None or isinstance(value, str | bool | int | float | bpy.types.ID):
        return value
    return tuple(value)


def apply_preset(mod: bpy.types.NodesModifier, key: str) -> list[str]:
    """Set the inputs the preset names on the text; an input this tree does not have is skipped.

    A text made with an older version can lack a menu option the preset uses (3.0.8 gave Easing its families), or the
    input Number Duration, without which a number preset would count over the frames of the animation.
    Then nothing is changed and the inputs in question are returned: that text needs the Update button first."""
    done, unknown = [], []
    for name, value in PRESETS[key][2].items():
        try:
            before = _own(rigs.get_modifier_input(mod, name))
            rigs.set_modifier_input(mod, name, value)
        except KeyError:
            if name == "Number Duration":
                unknown.append(name)
            continue
        except TypeError:  # a menu option the node groups of this text do not have
            unknown.append(name)
            continue
        done.append((name, before))
    if unknown:
        for name, before in reversed(done):
            rigs.set_modifier_input(mod, name, before)
    return unknown


def _active_text(context) -> tuple[bpy.types.Object | None, bpy.types.NodesModifier | None]:
    ob = context.active_object
    return ob, assets.text_modifier(ob)


class EASYTEXT_OT_create_text(bpy.types.Operator):
    """Add a new Easy Text object: a mesh with the ET Text Mesh modifier, upright and ready to type"""

    bl_idname = "easytext.create_text"
    bl_label = "Create Text"
    bl_options = {"REGISTER", "UNDO"}

    text: StringProperty(name="Text", default="Easy Text", description="First line; more lines in the sidebar")
    upright: BoolProperty(name="Upright", default=True, description="Stand the text up (readable from the front)")
    control_panel: BoolProperty(
        name="Control panel in the node editor",
        default=False,
        description="Use the Easy Text node-editor panel instead of the modifier inputs",
    )

    def execute(self, context):
        try:
            tree = assets.ensure_group(assets.PANEL_GROUP if self.control_panel else assets.TEXT_GROUP)
        except (FileNotFoundError, KeyError, assets.OtherVersion) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        mesh = bpy.data.meshes.new("Easy Text")
        for mat in assets.default_materials(tree):  # slots, so the shader editor shows the materials
            mesh.materials.append(mat)
        ob = bpy.data.objects.new("Easy Text", mesh)
        context.collection.objects.link(ob)
        ob.location = context.scene.cursor.location
        if self.upright:
            ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        mod = ob.modifiers.new("Easy Text", "NODES")
        mod.node_group = tree
        if not self.control_panel:
            lines = self.text.splitlines() or [""]
            for i, name in enumerate(("Text", "Line 2", "Line 3", "Line 4")):
                rigs.set_modifier_input(mod, name, lines[i] if i < len(lines) else "")
        for other in context.selected_objects:
            other.select_set(False)
        ob.select_set(True)
        context.view_layer.objects.active = ob
        return {"FINISHED"}


class EASYTEXT_OT_set_font(bpy.types.Operator):
    """Pick one of the fonts installed on this computer"""

    bl_idname = "easytext.set_font"
    bl_label = "System Font"
    bl_options = {"REGISTER", "UNDO"}
    bl_property = "font"

    font: EnumProperty(name="Font", items=fonts.enum_items)

    def invoke(self, context, _event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        _ob, mod = _active_text(context)
        if mod is None or not self.font:
            return {"CANCELLED"}
        try:
            rigs.set_modifier_input(mod, "Font", fonts.load_font(self.font))
        except (RuntimeError, KeyError) as exc:
            self.report({"ERROR"}, f"Could not load the font: {exc}")
            return {"CANCELLED"}
        return {"FINISHED"}


class EASYTEXT_OT_load_font(bpy.types.Operator, ImportHelper):
    """Load a font file (.ttf, .otf, .ttc) and use it for the active text"""

    bl_idname = "easytext.load_font"
    bl_label = "Load Font File"
    bl_options = {"REGISTER", "UNDO"}

    filename_ext = ".ttf"
    filter_glob: StringProperty(default="*.ttf;*.otf;*.ttc;*.woff;*.woff2", options={"HIDDEN"})

    def execute(self, context):
        _ob, mod = _active_text(context)
        if mod is None:
            return {"CANCELLED"}
        try:
            rigs.set_modifier_input(mod, "Font", fonts.load_font(self.filepath))
        except (RuntimeError, KeyError) as exc:
            self.report({"ERROR"}, f"Could not load the font: {exc}")
            return {"CANCELLED"}
        return {"FINISHED"}


class EASYTEXT_OT_preset(bpy.types.Operator):
    """Apply a preset to the active text (text and font stay as they are)"""

    bl_idname = "easytext.preset"
    bl_label = "Preset"
    bl_options = {"REGISTER", "UNDO"}

    preset: EnumProperty(
        name="Preset", items=[(key, label, description) for key, (label, description, _values) in PRESETS.items()]
    )

    def execute(self, context):
        _ob, mod = _active_text(context)
        if mod is None:
            return {"CANCELLED"}
        unknown = apply_preset(mod, self.preset)
        if unknown:
            self.report(
                {"WARNING"},
                "Update this text first: the preset needs options its node groups do not have yet "
                f"({', '.join(unknown)})",
            )
            return {"CANCELLED"}
        return {"FINISHED"}


class EASYTEXT_OT_add_light_rig(bpy.types.Operator):
    """Add a three-point light rig (key, fill, rim) around the active text"""

    bl_idname = "easytext.add_light_rig"
    bl_label = "Add Light Rig"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        ob, _mod = _active_text(context)
        if ob is None:
            self.report({"ERROR"}, "Select a text object first")
            return {"CANCELLED"}
        try:
            assets.ensure_group(assets.LIGHT_RIG_GROUP)
        except (FileNotFoundError, KeyError, assets.OtherVersion) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        rigs.add_light_rig(context.scene, ob)
        return {"FINISHED"}


class EASYTEXT_OT_add_camera_orbit(bpy.types.Operator):
    """Add a camera that travels around the active text over the scene's frame range and keeps looking at it"""

    bl_idname = "easytext.add_camera_orbit"
    bl_label = "Add Camera Orbit"
    bl_options = {"REGISTER", "UNDO"}

    lens: FloatProperty(name="Lens", default=35.0, min=5.0, max=300.0, subtype="DISTANCE_CAMERA")
    start_angle: FloatProperty(name="Start Angle", default=math.radians(-30.0), subtype="ANGLE")
    sweep: FloatProperty(name="Sweep", default=math.radians(60.0), subtype="ANGLE")

    def execute(self, context):
        ob, _mod = _active_text(context)
        if ob is None:
            self.report({"ERROR"}, "Select a text object first")
            return {"CANCELLED"}
        rigs.add_camera_orbit(context.scene, ob, lens=self.lens, start_angle=self.start_angle, sweep=self.sweep)
        return {"FINISHED"}


class EASYTEXT_OT_fit_camera(bpy.types.Operator):
    """Move the scene camera so the active text fills the frame"""

    bl_idname = "easytext.fit_camera"
    bl_label = "Fit Camera to Text"
    bl_options = {"REGISTER", "UNDO"}

    margin: FloatProperty(name="Margin", default=1.1, min=1.0, max=3.0)

    def execute(self, context):
        ob, _mod = _active_text(context)
        camera = context.scene.camera
        if ob is None or camera is None:
            self.report({"ERROR"}, "Needs a text object and a scene camera")
            return {"CANCELLED"}
        if any(c.type == "FOLLOW_PATH" for c in camera.constraints):
            self.report({"WARNING"}, "The camera follows a path; remove the Orbit constraint to fit it")
            return {"CANCELLED"}
        rigs.fit_camera(camera, ob, margin=self.margin)
        return {"FINISHED"}


class EASYTEXT_OT_apply_mesh(bpy.types.Operator):
    """Turn the active text into a plain mesh (a copy; the live text stays) for export"""

    bl_idname = "easytext.apply_mesh"
    bl_label = "Mesh Copy for Export"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        ob, mod = _active_text(context)
        if ob is None or mod is None:
            self.report({"ERROR"}, "Select a text object first")
            return {"CANCELLED"}
        depsgraph = context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(depsgraph), depsgraph=depsgraph)
        mesh.name = f"{ob.name} Mesh"
        # the letter data is for the modifiers after the text, not for an exporter; the tint colour stays
        for attr in [a for a in mesh.attributes if a.name.startswith("et_") and a.name != "et_color"]:
            mesh.attributes.remove(attr)
        copy = bpy.data.objects.new(f"{ob.name} Mesh", mesh)
        copy.matrix_world = ob.matrix_world.copy()
        context.collection.objects.link(copy)
        for other in context.selected_objects:
            other.select_set(False)
        copy.select_set(True)
        context.view_layer.objects.active = copy
        self.report({"INFO"}, f"{len(mesh.vertices)} vertices, UVMap and material slots included")
        return {"FINISHED"}


class EASYTEXT_OT_update_groups(bpy.types.Operator):
    """Replace the Easy Text node groups of this file with the installed version; texts, values and materials stay"""

    bl_idname = "easytext.update_groups"
    bl_label = "Update Node Groups"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, _context):
        try:
            report = update.update_file()
        except update.UpToDate as exc:
            self.report({"INFO"}, str(exc))
            return {"CANCELLED"}
        except update.UpdateError as exc:  # the file is as it was
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        except Exception as exc:  # stopped halfway: finish, so that Undo brings the file back
            self.report({"ERROR"}, f"Update stopped ({exc}). Undo with Ctrl+Z")
            return {"FINISHED"}
        text = f"Easy Text {report['version']}: {report['groups']} node groups updated"
        panels = len(report["panel_copies"])
        if panels:
            text += f", {panels} control panel {'copy' if panels == 1 else 'copies'}"
        edited = len(report["edited_copies"])
        if edited:
            text += f", {edited} edited {'copy left as it is' if edited == 1 else 'copies left as they are'}"
            print("[Easy Text] edited copies left as they are:", *report["edited_copies"], sep="\n  ")
        text += f", {report['carried']} values kept"
        if report["released"]:
            text += f", {report['released']} frozen {'text' if report['released'] == 1 else 'texts'} released"
        if report["notes"]:  # nothing is lost: the old wording is in the Text Editor
            text += f", {len(report['notes'])} old notes kept as texts"
        warnings = []
        if report["lost"]:
            more = " ..." if len(report["lost"]) > 5 else ""
            warnings.append(f"not carried over: {', '.join(report['lost'][:5])}{more}")
            print("[Easy Text] not carried over:", *report["lost"], sep="\n  ")
        if report["kept"]:
            warnings.append(f"old groups still used by: {', '.join(report['kept'][:5])}")
        if report["copies"]:
            warnings.append(f"copies left as they are: {', '.join(report['copies'][:5])}")
        self.report({"WARNING"} if warnings else {"INFO"}, "; ".join([text, *warnings]))
        return {"FINISHED"}


CLASSES = (
    EASYTEXT_OT_create_text,
    EASYTEXT_OT_set_font,
    EASYTEXT_OT_load_font,
    EASYTEXT_OT_preset,
    EASYTEXT_OT_add_light_rig,
    EASYTEXT_OT_add_camera_orbit,
    EASYTEXT_OT_fit_camera,
    EASYTEXT_OT_apply_mesh,
    EASYTEXT_OT_update_groups,
)
