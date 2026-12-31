"""The bundled material library: third-party materials, appended on demand from assets/easytext_materials.blend.

Every material carries the custom property `easytext_library` with its library name, so a file that has it once
keeps using it, under whatever name. library.json beside the file lists the materials for the menu."""

from __future__ import annotations

import functools
import json
import pathlib

import bpy
from bpy.props import EnumProperty, StringProperty

from . import assets, rigs

LIBRARY_FILE = pathlib.Path(__file__).parent / "assets" / "easytext_materials.blend"
INDEX_FILE = pathlib.Path(__file__).parent / "assets" / "materials" / "library.json"
LIBRARY_KEY = "easytext_library"
PREFIX = "ET "
_items: list[tuple[str, str, str]] = []  # Blender does not keep the strings of a dynamic enum alive


@functools.cache
def _read_index(path: pathlib.Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["materials"]


def index() -> list[dict]:
    """The entries of the library's index; empty when the index is missing."""
    return _read_index(INDEX_FILE) if INDEX_FILE.exists() else []


def find(name: str) -> bpy.types.Material | None:
    """The file's own material of this library name, if it has one."""
    return next((m for m in bpy.data.materials if m.library is None and m.get(LIBRARY_KEY) == name), None)


def ensure(name: str) -> bpy.types.Material:
    """The library material `name`, appended from the bundled file if the file does not have it yet."""
    material = find(name)
    if material is not None:
        return material
    if not LIBRARY_FILE.exists():
        raise FileNotFoundError(f"Easy Text material library missing: {LIBRARY_FILE}")
    libraries = {library.session_uid for library in bpy.data.libraries}
    try:
        with bpy.data.libraries.load(str(LIBRARY_FILE), link=False) as (data_from, data_to):
            if PREFIX + name not in data_from.materials:
                raise KeyError(f"{name!r} is not in {LIBRARY_FILE.name}")
            data_to.materials = [PREFIX + name]
    finally:
        assets.drop_libraries(libraries)
    material = data_to.materials[0]
    material.use_fake_user = False
    return material


def _material_items(_self, _context) -> list[tuple[str, str, str]]:
    """The library for the menu: a heading per category, then its materials."""
    categories: dict[str, list[dict]] = {}
    for entry in index():
        categories.setdefault(entry["category"], []).append(entry)
    _items.clear()
    for category, entries in categories.items():
        _items.append(("", category, ""))
        _items.extend((e["name"], e["name"], f"{category}, from {e['toolset']} ({e['licence']})") for e in entries)
    return _items


class EASYTEXT_OT_material_library(bpy.types.Operator):
    """Use a material of the bundled library"""

    bl_idname = "easytext.material_library"
    bl_label = "Material Library"
    bl_options = {"REGISTER", "UNDO"}

    target: StringProperty(name="Input", description="Interface name of the material input")
    material: EnumProperty(name="Material", items=_material_items)

    def execute(self, context):
        mod = assets.text_modifier(context.active_object)
        if mod is None:
            self.report({"ERROR"}, "Select an Easy Text object")
            return {"CANCELLED"}
        try:
            rigs.value_holder(mod, self.target)  # before appending: an unknown input leaves the file as it was
            rigs.set_modifier_input(mod, self.target, ensure(self.material))
        except (KeyError, TypeError, FileNotFoundError) as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Material: {self.material}")
        return {"FINISHED"}


def draw_button(layout, target: str) -> None:
    """The library button beside a material field; nothing without a library."""
    if not index():
        return
    props = layout.operator_menu_enum(EASYTEXT_OT_material_library.bl_idname, "material", text="", icon="ASSET_MANAGER")
    props.target = target


CLASSES = (EASYTEXT_OT_material_library,)
