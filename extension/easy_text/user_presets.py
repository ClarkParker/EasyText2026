"""The user's own presets: the look and the motion of a text, saved under a name and applied to any text.

A preset is one JSON file in `presets_dir()`: the values of the text by input name, so it fits both kinds of text
(values on the modifier, or on the nodes of the control panel) and every version that has the input. What makes a
text this text is never stored and never changed: its words, its font, and the objects it points to."""

from __future__ import annotations

import json
import math
import ntpath
import os
import pathlib
import re
from typing import NamedTuple

import bpy
from bpy.props import EnumProperty, StringProperty

from . import assets, levels, materials, ops, rigs

FORMAT = 1
FOLDER_VARIABLE = "EASYTEXT_PRESETS_DIR"
TEXT_INPUTS = frozenset(("Text", "Line 1", "Line 2", "Line 3", "Line 4"))  # the words, on both kinds of text
MOTION_GROUP = ".ET Animation"  # its inputs are the motion of a text
PLAIN_SOCKETS = frozenset(f"NodeSocket{kind}" for kind in ("Bool", "Int", "Float", "Vector", "Color", "Menu", "String"))
NOT_MOTION = "Keep Helper Attributes"  # sits on the motion group, says nothing about the motion
FRAME = re.compile(r"^[-=| ]+|[-=| ]+$")  # the frame of a panel toggle's name, as in `ui` (which imports this file)
SCOPES = (
    ("ALL", "Look and Motion", "Everything except the text, its font and the objects it uses"),
    ("LOOK", "Look", "Everything except the motion"),
    ("MOTION", "Motion", "Only the motion"),
)
NOTES = {"LOOK": "Look", "MOTION": "Motion"}  # what a row of the list says; nothing for a preset with both
NOTE_WIDTH = 2.6  # of the notes' column, in widget units: room for the longer of the two words


class Preset(NamedTuple):
    name: str
    scope: str
    path: pathlib.Path


# ---------------------------------------------------------------------------------------------- values


def _input_names(mod) -> list[str]:
    """The names of a text's inputs: of its group or, on the control panel, of the groups on its nodes."""
    tree = mod.node_group
    trees = [tree]
    if tree.name == rigs.PANEL_GROUP:
        trees = [node.node_tree for node in tree.nodes if node.type == "GROUP" and node.node_tree is not None]
    return list(dict.fromkeys(name for tree in trees for name in (tree.get(rigs.SOCKET_MAP_KEY) or {}).keys()))


def _kind(mod, name: str) -> str | None:
    """BOOLEAN, INT, FLOAT, VECTOR (colours too), ENUM, STRING or MATERIAL; None for an input the text does not
    have and for one that no preset stores or changes."""
    if name in TEXT_INPUTS:
        return None
    try:
        holder, attribute = rigs.value_holder(mod, name)
    except (KeyError, AttributeError):  # no such input, or a wire feeds it
        return None
    prop = holder.bl_rna.properties.get(attribute)
    if prop is None:
        return None
    if prop.type == "POINTER":
        return "MATERIAL" if prop.fixed_type.identifier == "Material" else None
    return "VECTOR" if prop.type == "FLOAT" and prop.is_array else prop.type


def motion_names() -> set[str]:
    """The inputs a Motion preset stores: what the motion group of this file takes, except geometry and
    datablocks. Everything else is the look."""
    tree = bpy.data.node_groups.get(MOTION_GROUP)
    if tree is None:
        return set(ops._MOTION_BASE) - {"Plate"}
    found = {
        FRAME.sub("", item.name)
        for item in tree.interface.items_tree
        if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.socket_type in PLAIN_SOCKETS
    }
    return found - {NOT_MOTION}


def read_values(mod, scope: str) -> dict[str, object]:
    """The values a preset of this scope stores, ready for JSON."""
    found, motion = {}, motion_names()
    for name in _input_names(mod):
        if scope != "ALL" and (name in motion) != (scope == "MOTION"):
            continue
        kind = _kind(mod, name)
        if kind is None:
            continue
        value = rigs.get_modifier_input(mod, name)
        if kind == "MATERIAL":
            value = {"material": value.name if value is not None else None}
        elif kind == "VECTOR":
            value = list(value)
        found[name] = value
    return found


def _number(value) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise TypeError("not a number")
    return float(value)


def _material(name: str) -> bpy.types.Material:
    """The file's material of this name; a bundled library material is fetched when the file lacks it."""
    found = bpy.data.materials.get(name)
    if found is not None:
        return found
    known = name.removeprefix(materials.PREFIX)
    if known != name and any(entry["name"] == known for entry in materials.index()):
        return materials.ensure(known)
    raise KeyError(name)


def _fitting(mod, name: str, value):
    """The stored value as the input takes it. Raises for an input the text does not have, a value of another
    type and a material that neither the file nor the bundled library has."""
    kind = _kind(mod, name)
    if kind == "MATERIAL" and isinstance(value, dict):
        wanted = value["material"]
        if wanted is None:  # the input was empty
            return None
        if isinstance(wanted, str):
            return _material(wanted)
    elif kind == "VECTOR" and isinstance(value, list):
        if len(value) == len(rigs.get_modifier_input(mod, name)):
            return [_number(part) for part in value]
    elif kind == "FLOAT":
        return _number(value)
    elif type(value) is {"BOOLEAN": bool, "INT": int, "ENUM": str, "STRING": str}.get(kind):
        return value
    raise TypeError(f"{name}: the value does not fit")


# ---------------------------------------------------------------------------------------------- files


def presets_dir() -> pathlib.Path:
    """The folder of the presets, made when it is missing. It outlives an update of the add-on."""
    folder = os.environ.get(FOLDER_VARIABLE)
    if not folder:
        try:
            folder = bpy.utils.extension_path_user(__package__, path="presets", create=True)
        except ValueError:  # not installed as an extension
            folder = bpy.utils.user_resource("CONFIG", path="easy_text/presets", create=True)
    if not folder:  # Blender could not make it
        raise OSError("The presets folder could not be created")
    path = pathlib.Path(folder)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _load(path) -> dict | None:
    """The content of a preset file, or None if it is not one."""
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get("values"), dict) else None


_read: dict[str, tuple[tuple[int, int], Preset | None]] = {}  # the panel asks on every redraw: one read per change


def _preset(path: str, stat: os.stat_result) -> Preset | None:
    stamp = (stat.st_mtime_ns, stat.st_size)
    if path not in _read or _read[path][0] != stamp:
        data, found = _load(path), None
        if data is not None:
            file, name, scope = pathlib.Path(path), data.get("name"), data.get("scope")
            found = Preset(
                name if isinstance(name, str) and name else file.stem,
                scope if isinstance(scope, str) and scope in NOTES else "ALL",
                file,
            )
        _read[path] = (stamp, found)
    return _read[path][1]


def listing() -> list[Preset]:
    """The saved presets by name. A file that is not a preset is left out; of two with one name, the first counts."""
    found: dict[str, Preset] = {}
    try:
        with os.scandir(presets_dir()) as entries:
            files = sorted((entry.path, entry.stat()) for entry in entries if entry.name.lower().endswith(".json"))
    except OSError:
        return []
    for path, stat in files:
        preset = _preset(path, stat)
        if preset is not None:
            found.setdefault(preset.name, preset)
    return sorted(found.values(), key=lambda preset: (preset.name.casefold(), preset.name))


def find(name: str) -> Preset | None:
    return next((preset for preset in listing() if preset.name == name), None)


def _clean(name: str) -> str:
    return " ".join(name.split())


def _free_path(folder: pathlib.Path, name: str) -> pathlib.Path:
    """A file for a new preset. Two names can give one file name ("A/B" and "A:B"): the second gets a number."""
    stem = "".join(c if c.isalnum() or c in " -_" else "_" for c in name)
    if ntpath.isreserved(stem):  # CON, NUL, ... are devices on Windows
        stem += "_"
    path, number = folder / f"{stem}.json", 2
    while path.exists():
        path, number = folder / f"{stem} {number}.json", number + 1
    return path


def save(mod, name: str, scope: str) -> pathlib.Path:
    """Save the values of a text under a name; a preset of that name is replaced. Returns the file."""
    name = _clean(name)
    if not name:
        raise ValueError("Enter a name for the preset")
    known = find(name)
    path = known.path if known is not None else _free_path(presets_dir(), name)
    data = {
        "format": FORMAT,
        "easy_text": assets.addon_version(),
        "name": name,
        "scope": scope,
        "values": read_values(mod, scope),
    }
    part = path.with_suffix(".part")  # the old file stays whole if writing fails
    part.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(part, path)
    _read.pop(str(path), None)
    return path


def apply(mod, name: str) -> tuple[int, int]:
    """Set the values of a preset on a text. Returns how many were set and how many were skipped."""
    preset = find(name)
    data = _load(preset.path) if preset is not None else None
    if data is None:
        raise FileNotFoundError(f"There is no preset {name}")
    values, done, skipped = dict(data["values"]), 0, 0
    if values.get("Source") == "Number" and "Duration" in values:
        # saved up to 3.0.30, when the one Duration ran the number too: both take it, and the text counts as saved
        values.setdefault("Number Duration", values["Duration"])
    for key, value in values.items():
        try:
            rigs.set_modifier_input(mod, key, _fitting(mod, key, value))
            done += 1
        except (KeyError, TypeError, ValueError, OverflowError, AttributeError, OSError):
            skipped += 1
    return done, skipped


def remove(name: str) -> bool:
    """Delete the file of a preset. Returns False if there is none."""
    preset = find(name)
    if preset is None:
        return False
    preset.path.unlink()
    _read.pop(str(preset.path), None)
    return True


def open_folder(path: pathlib.Path) -> None:
    bpy.ops.wm.path_open(filepath=str(path))


# ---------------------------------------------------------------------------------------------- operators


class _TextOperator:
    @classmethod
    def poll(cls, context):
        return assets.text_modifier(context.active_object) is not None


class EASYTEXT_OT_user_preset_save(_TextOperator, bpy.types.Operator):
    """Save the look and the motion of this text under a name, to use them on any text"""

    bl_idname = "easytext.user_preset_save"
    bl_label = "Save Preset"
    bl_options = {"UNDO"}

    name: StringProperty(name="Name", maxlen=64, options={"SKIP_SAVE"})
    scope: EnumProperty(name="Save", items=SCOPES, default="ALL", options={"SKIP_SAVE"})

    def invoke(self, context, _event):
        return context.window_manager.invoke_props_dialog(self, confirm_text=self.bl_label)

    def draw(self, _context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        row = layout.row()
        row.activate_init = True  # the dialog opens with the cursor in the name
        row.prop(self, "name")
        layout.prop(self, "scope")
        known = find(_clean(self.name))
        if known is not None:
            layout.label(text=f"Replaces the preset {known.name}", icon="INFO", translate=False)

    def execute(self, context):
        try:
            save(assets.text_modifier(context.active_object), self.name, self.scope)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Saved {_clean(self.name)}")
        return {"FINISHED"}


class EASYTEXT_OT_user_preset_apply(_TextOperator, bpy.types.Operator):
    """Apply this preset to the text. The words and the font stay"""

    bl_idname = "easytext.user_preset_apply"
    bl_label = "Apply Preset"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="Name", options={"HIDDEN"})

    def execute(self, context):
        try:
            done, skipped = apply(assets.text_modifier(context.active_object), self.name)
        except OSError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        # the outlines of the levels at once, so undo holds both
        levels.refresh(context.active_object, context.evaluated_depsgraph_get())
        self.report({"INFO"}, f"Applied {self.name}: {done} values, {skipped} skipped")
        return {"FINISHED"}


class EASYTEXT_OT_user_preset_remove(bpy.types.Operator):
    """Remove this preset from the computer. Texts that use it stay as they are"""

    bl_idname = "easytext.user_preset_remove"
    bl_label = "Remove Preset"
    bl_options = {"UNDO"}

    name: StringProperty(name="Name", options={"HIDDEN"})

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(
            self,
            event,
            title=self.bl_label,
            message=f"{self.name} is deleted from this computer. Undo does not bring it back.",
            confirm_text=self.bl_label,
            translate=False,
        )

    def execute(self, _context):
        try:
            removed = remove(self.name)
        except OSError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if not removed:
            self.report({"WARNING"}, f"There is no preset {self.name}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Removed {self.name}")
        return {"FINISHED"}


class EASYTEXT_OT_user_preset_folder(bpy.types.Operator):
    """Open the folder with the preset files, to copy them to another computer or back them up"""

    bl_idname = "easytext.user_preset_folder"
    bl_label = "Open Presets Folder"
    bl_options = {"UNDO"}

    def execute(self, _context):
        try:
            open_folder(presets_dir())
        except (OSError, RuntimeError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class EASYTEXT_MT_user_preset_specials(bpy.types.Menu):
    """What is rarely needed, as Blender's own lists have it: a menu beside the main action"""

    bl_label = "Preset Specials"

    def draw(self, _context):
        self.layout.operator(EASYTEXT_OT_user_preset_folder.bl_idname, icon="FILE_FOLDER")


def _roomy(units: float = 13.0) -> bool:
    """Whether the region being drawn has room for more than the names (the measure the Levels panel uses)."""
    region = bpy.context.region
    if region is None:
        return True
    return region.width >= units * 20.0 * bpy.context.preferences.system.ui_scale


def draw(layout, _mod) -> None:
    """The section My Presets: one main action, Save Preset, then a row per preset; a click applies it."""
    header, body = layout.panel("easytext/presets/user", default_closed=False)
    header.label(text="My Presets")
    if body is None:
        return
    roomy = _roomy()
    row = body.row(align=True)
    row.operator(EASYTEXT_OT_user_preset_save.bl_idname, icon="ADD" if roomy else "NONE")
    row.menu(EASYTEXT_MT_user_preset_specials.__name__, text="", icon="DOWNARROW_HLT")
    presets = listing()
    if not presets:
        body.label_multiline(text="Save the look of this text to use it again.", icon="INFO")
        return
    # One column for the notes, as wide in every row, so the names line up; a narrow sidebar keeps the names.
    notes = roomy and any(preset.scope in NOTES for preset in presets)
    col = body.column(align=True)
    for preset in presets:
        row = col.row(align=True)
        row.operator(EASYTEXT_OT_user_preset_apply.bl_idname, text=preset.name, translate=False).name = preset.name
        if notes:
            note = row.row()
            note.ui_units_x = NOTE_WIDTH
            note.alignment = "RIGHT"
            note.active = False
            note.label(text=NOTES.get(preset.scope, ""))
        row.operator(EASYTEXT_OT_user_preset_remove.bl_idname, text="", icon="X", emboss=False).name = preset.name


CLASSES = (
    EASYTEXT_OT_user_preset_save,
    EASYTEXT_OT_user_preset_apply,
    EASYTEXT_OT_user_preset_remove,
    EASYTEXT_OT_user_preset_folder,
    EASYTEXT_MT_user_preset_specials,
)
