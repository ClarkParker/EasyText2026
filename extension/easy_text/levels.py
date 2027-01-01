"""Levels of a text: stacked copies, inset or outset, baked by the add-on (order 20, first cut).

The node groups hold five fixed slots, `Level 1` to `Level 5` (`.ET Levels`): a toggle, Offset, Depth Shift,
Scale and Material per slot, stored as inputs like the layer slots, so the sidebar and the node editor show the
same stack. A slot is a level when it is on or has a material.

The offset itself is not a node: no curve-offset node exists in 5.3 and the SDF route is too slow (docs/08
§3c). The add-on offsets the glyph outline with pyclipper (Clipper polygon offset; wheels in the extension) and
writes the result into the object's own mesh as closed edge loops with et_level and the letter's attributes on
the points; `.ET Levels` builds the solids from them. The glyph outline comes from the node groups themselves:
when a level is on, ET Text Mesh exports the cleaned outline as invisible instances (one per point, with the
point's attributes and the contour index), read here from the evaluated geometry. So the bake uses exactly the
outline the text is built from, at its resolution, in object space.

The bake runs again whenever the text or an offset changes: a depsgraph handler compares a signature of the
inputs that shape the outline with the one stored on the mesh and bakes when they differ. A keyframed Offset
bakes on every frame that changes it, which is slower than a live node but works."""

from __future__ import annotations

import hashlib

import bpy
from bpy.app.handlers import persistent
from bpy.props import IntProperty

from . import assets, layers, materials, rigs

SLOTS = 5
FIELDS = ("", "Offset", "Depth Shift", "Scale", "Material")
DEFAULTS = {"": False, "Offset": 0.0, "Depth Shift": 0.0, "Scale": 1.0, "Material": None}
LEVEL_ATTRIBUTE = "et_level"
CURVE_ATTRIBUTE = "easytext_outline_curve"
BAKE_KEY = "easytext_levels"  # ID property on the mesh: the signature of the bake it holds ("" = none)
LETTER_ATTRIBUTES = (  # carried from the outline to the baked loops, per letter
    ("et_char_index", "INT"),
    ("et_letter_index", "INT"),
    ("et_word_index", "INT"),
    ("et_line_index", "INT"),
    ("et_pivot", "FLOAT_VECTOR"),
)
# Inputs that shape the outline; a name the tree does not have is skipped (the control panel names its lines
# "Line 1" to "Line 4").
OUTLINE_INPUTS = (
    "Text",
    "Line 1",
    "Line 2",
    "Line 3",
    "Line 4",
    "Font",
    "Size",
    "Align X",
    "Align Y",
    "Pivot",
    "Character Spacing",
    "Word Spacing",
    "Line Spacing",
    "Box Width",
    "Box Height",
    "Overflow",
    "Resolution",
    "Simplify",
    "Fill Rule",
    "Bevel",
)
COLORS = (  # the colour of the material a new level gets, by slot: darker behind the text
    (0.75, 0.75, 0.78),
    (0.55, 0.57, 0.62),
    (0.38, 0.40, 0.46),
    (0.24, 0.26, 0.32),
    (0.14, 0.15, 0.20),
)
SCALE = 100000.0  # Clipper works on integers: 1 unit = 10 µm
_busy = False


def field(slot: int, name: str) -> str:
    """Interface name of a slot's input: 'Level 2' (its toggle), 'Level 2 Offset', ..."""
    return f"Level {slot} {name}".rstrip()


def available(mod) -> bool:
    """True for a text whose node groups have the level slots (a text made before 3.0.20 has none until it is
    updated)."""
    try:
        for name in DEFAULTS:
            rigs.value_holder(mod, field(1, name))
    except (KeyError, AttributeError):
        return False
    return True


def status(mod) -> str | None:
    """Why levels cannot be baked for this text, or None when they can."""
    ob = mod.id_data
    if ob.type != "MESH":
        return "Levels need a mesh object: the baked outlines live in its mesh."
    mesh = ob.data
    if (len(mesh.vertices) or len(mesh.polygons)) and BAKE_KEY not in mesh:
        return "The object's own mesh is in use; levels need an empty mesh."
    try:
        import pyclipper  # noqa: F401
    except ImportError:
        return "pyclipper is missing: the extension's wheel for this platform is not installed."
    return None


def get(mod, slot: int, name: str):
    return rigs.get_modifier_input(mod, field(slot, name))


def read(mod, slot: int) -> dict:
    return {name: get(mod, slot, name) for name in DEFAULTS}


def in_use(mod, slot: int) -> bool:
    return bool(get(mod, slot, "")) or get(mod, slot, "Material") is not None


def write(mod, slot: int, values: dict) -> None:
    for name, value in values.items():
        rigs.set_modifier_input(mod, field(slot, name), value)


def count(mod) -> int:
    for slot in range(SLOTS, 0, -1):
        if in_use(mod, slot):
            return slot
    return 0


def add(mod) -> int:
    """A new level on top of the stack, one depth further back and a little wider than the one before; returns
    its slot, 0 when the stack is full."""
    slot = count(mod) + 1
    if slot > SLOTS:
        return 0
    try:
        depth = float(rigs.get_modifier_input(mod, "Depth"))
    except (KeyError, TypeError):
        depth = 0.1
    write(
        mod,
        slot,
        {
            "": True,
            "Offset": round(0.02 * slot, 4),
            "Depth Shift": round(-depth * slot, 4),
            "Scale": 1.0,
            "Material": layers.material(f"Text Level {slot}", COLORS[slot - 1], metallic=0.2, roughness=0.5),
        },
    )
    return slot


def remove(mod, slot: int) -> bool:
    last = count(mod)
    if not 1 <= slot <= last:
        return False
    for lower in range(slot, last):
        write(mod, lower, read(mod, lower + 1))
    write(mod, last, DEFAULTS)
    return True


def move(mod, slot: int, step: int) -> bool:
    last, other = count(mod), slot + step
    if not (1 <= slot <= last and 1 <= other <= last):
        return False
    here, there = read(mod, slot), read(mod, other)
    write(mod, slot, there)
    write(mod, other, here)
    return True


def title(mod, slot: int) -> str:
    mat = get(mod, slot, "Material")
    return mat.name if mat else f"Level {slot}"


# ---------------------------------------------------------------------------------------------------- the bake
def signature(mod) -> str:
    """Digest of everything the bake depends on: the inputs that shape the outline and the levels' toggles
    and offsets. The mesh stores it, so the handler bakes only on a change."""
    parts = []
    for name in OUTLINE_INPUTS:
        try:
            value = rigs.get_modifier_input(mod, name)
        except (KeyError, AttributeError):
            continue
        if isinstance(value, bpy.types.ID):
            value = f"{type(value).__name__}:{value.name}:{getattr(value, 'filepath', '')}"
        elif isinstance(value, float):
            value = round(value, 6)
        parts.append((name, repr(value)))
    for slot in range(1, SLOTS + 1):
        parts.append((slot, bool(get(mod, slot, "")), round(float(get(mod, slot, "Offset")), 6)))
    return hashlib.sha1(repr(parts).encode()).hexdigest()


def _attribute_values(attributes, name: str, count: int):
    attr = attributes.get(name)
    if attr is None:
        return None
    if attr.data_type == "FLOAT_VECTOR":
        flat = [0.0] * (3 * count)
        attr.data.foreach_get("vector", flat)
        return [tuple(flat[i : i + 3]) for i in range(0, 3 * count, 3)]
    key = "value"
    values = [0.0] * count if attr.data_type == "FLOAT" else [0] * count
    attr.data.foreach_get(key, values)
    return values


def outline(ob, depsgraph) -> dict[int, dict]:
    """The exported glyph outline, by letter: {char index: {"contours": [[(x, y), ...], ...], "attributes":
    {name: value}}}. Empty when no level is on (the export is empty then) or the groups are older."""
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()  # keep the set alive while reading it
    points = geometry.instances_pointcloud()
    if points is None:
        return {}
    attributes = points.attributes
    if CURVE_ATTRIBUTE not in attributes or "et_char_index" not in attributes:
        return {}
    total = len(points.points)
    position = _attribute_values(attributes, "position", total)
    contour = _attribute_values(attributes, CURVE_ATTRIBUTE, total)
    char = _attribute_values(attributes, "et_char_index", total)
    extra = {name: _attribute_values(attributes, name, total) for name, _type in LETTER_ATTRIBUTES}
    letters: dict[int, dict] = {}
    last_contour, current = None, None
    for i in range(total):
        letter = letters.setdefault(char[i], {"contours": [], "attributes": {}})
        if not letter["attributes"]:
            letter["attributes"] = {name: values[i] for name, values in extra.items() if values is not None}
        if contour[i] != last_contour:
            current = []
            letter["contours"].append(current)
            last_contour = contour[i]
        current.append((position[i][0], position[i][1]))
    return letters


def offset_contours(contours: list, offset: float, fill_rule: str) -> list:
    """The contours of one letter, united and offset by `offset` (object units). Clipper's union normalises the
    orientation (outer contours positive, holes negative) and takes out self-intersections; the offset keeps
    the result free of them, so an inset that swallows a thin stroke simply drops it."""
    import pyclipper

    paths = [[(round(x * SCALE), round(y * SCALE)) for x, y in contour] for contour in contours if len(contour) >= 3]
    if not paths:
        return []
    fill = pyclipper.PFT_NONZERO if fill_rule == "Non-Zero" else pyclipper.PFT_EVENODD
    clipper = pyclipper.Pyclipper()
    clipper.AddPaths(paths, pyclipper.PT_SUBJECT, True)
    united = clipper.Execute(pyclipper.CT_UNION, fill, fill)
    if abs(offset) < 1e-7:
        result = united
    else:
        # arc tolerance: a round corner deviates at most 1/200 of the offset from the true arc
        tool = pyclipper.PyclipperOffset(miter_limit=2.0, arc_tolerance=max(abs(offset) / 200.0, 1e-6) * SCALE)
        tool.AddPaths(united, pyclipper.JT_ROUND, pyclipper.ET_CLOSEDPOLYGON)
        result = tool.Execute(offset * SCALE)
    return [[(x / SCALE, y / SCALE) for x, y in path] for path in result if len(path) >= 3]


def bake(ob, mod, depsgraph=None) -> int:
    """Write the offset outlines of every level that is on into the object's mesh; returns the number of loops.

    The mesh keeps the signature of the inputs it was baked from (BAKE_KEY); `status()` said the mesh is free to
    use. A level with Offset 0 gets the united outline, so it sits exactly on the text."""
    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
    mesh = ob.data
    try:
        fill_rule = str(rigs.get_modifier_input(mod, "Fill Rule"))
    except (KeyError, AttributeError):
        fill_rule = "Even-Odd"
    letters = outline(ob, depsgraph)
    verts: list[tuple] = []
    edges: list[tuple] = []
    values: dict[str, list] = {LEVEL_ATTRIBUTE: []}
    for name, _type in LETTER_ATTRIBUTES:
        values[name] = []
    loops = 0
    for slot in range(1, SLOTS + 1):
        if not get(mod, slot, ""):
            continue
        distance = float(get(mod, slot, "Offset"))
        for letter in letters.values():
            for path in offset_contours(letter["contours"], distance, fill_rule):
                base, n = len(verts), len(path)
                verts.extend((x, y, 0.0) for x, y in path)
                edges.extend((base + i, base + (i + 1) % n) for i in range(n))
                values[LEVEL_ATTRIBUTE].extend([slot] * n)
                for name, _type in LETTER_ATTRIBUTES:
                    values[name].extend([letter["attributes"].get(name, 0)] * n)
                loops += 1
    mesh.clear_geometry()
    mesh.from_pydata(verts, edges, [])
    for name, data_type in ((LEVEL_ATTRIBUTE, "INT"), *LETTER_ATTRIBUTES):
        if not verts:
            break
        attr = mesh.attributes.get(name) or mesh.attributes.new(name, data_type, "POINT")
        if data_type == "FLOAT_VECTOR":
            attr.data.foreach_set("vector", [c for v in values[name] for c in (v if v else (0.0, 0.0, 0.0))])
        else:
            attr.data.foreach_set("value", values[name])
    mesh[BAKE_KEY] = signature(mod)
    mesh.update()
    return loops


def clear(mesh) -> None:
    """Take the bake out of a mesh that no longer has levels."""
    mesh.clear_geometry()
    mesh[BAKE_KEY] = ""
    mesh.update()


def needs_bake(mod) -> bool:
    mesh = mod.id_data.data
    wanted = signature(mod) if count(mod) else ""
    return mesh.get(BAKE_KEY, "") != wanted


@persistent
def on_depsgraph_update(scene, depsgraph) -> None:
    """Bake the levels of every text whose outline inputs or offsets changed (depsgraph_update_post). The bake
    writes the mesh, which updates the depsgraph once more; the signature then matches and nothing happens."""
    global _busy
    if _busy:
        return
    for update in depsgraph.updates:
        item = update.id
        ob = getattr(item, "original", item)
        if not isinstance(ob, bpy.types.Object) or ob.type != "MESH":
            continue
        mod = assets.text_modifier(ob)
        if mod is None or not available(mod) or status(mod) is not None or not needs_bake(mod):
            continue
        _busy = True
        try:
            if count(mod):
                bake(ob, mod, depsgraph)
            else:
                clear(ob.data)
        finally:
            _busy = False


# ---------------------------------------------------------------------------------------------------- operators
def _mod(context):
    mod = assets.text_modifier(context.active_object)
    return mod if mod is not None and available(mod) else None


class _LevelOperator:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _mod(context) is not None


class EASYTEXT_OT_level_add(_LevelOperator, bpy.types.Operator):
    """Add a level: a copy of the text, a little wider and one depth behind the one before"""

    bl_idname = "easytext.level_add"
    bl_label = "Add Level"

    def execute(self, context):
        mod = _mod(context)
        reason = status(mod)
        if reason:
            self.report({"WARNING"}, reason)
            return {"CANCELLED"}
        if not add(mod):
            self.report({"WARNING"}, f"A text has {SLOTS} levels at most")
            return {"CANCELLED"}
        return {"FINISHED"}


class EASYTEXT_OT_level_remove(_LevelOperator, bpy.types.Operator):
    """Remove this level (its material stays in the file)"""

    bl_idname = "easytext.level_remove"
    bl_label = "Remove Level"

    slot: IntProperty(name="Level", min=1, max=SLOTS, default=1)

    def execute(self, context):
        return {"FINISHED"} if remove(_mod(context), self.slot) else {"CANCELLED"}


class EASYTEXT_OT_level_move(_LevelOperator, bpy.types.Operator):
    """Move this level up or down in the stack"""

    bl_idname = "easytext.level_move"
    bl_label = "Move Level"

    slot: IntProperty(name="Level", min=1, max=SLOTS, default=1)
    step: IntProperty(name="Step", min=-1, max=1, default=1)

    def execute(self, context):
        return {"FINISHED"} if move(_mod(context), self.slot, self.step) else {"CANCELLED"}


class EASYTEXT_OT_level_bake(_LevelOperator, bpy.types.Operator):
    """Bake the level outlines again now (they bake on their own when the text or an offset changes)"""

    bl_idname = "easytext.level_bake"
    bl_label = "Bake Levels"

    def execute(self, context):
        mod = _mod(context)
        reason = status(mod)
        if reason:
            self.report({"WARNING"}, reason)
            return {"CANCELLED"}
        loops = bake(mod.id_data, mod)
        self.report({"INFO"}, f"{loops} outline loops baked")
        return {"FINISHED"}


def _prop(layout, mod, slot: int, name: str, **kwargs) -> None:
    holder, attribute = rigs.value_holder(mod, field(slot, name))
    layout.prop(holder, attribute, **kwargs)


def draw(layout, mod) -> None:
    """The stack, the top level first. Each level folds; its row has the toggle, the material's name, up, down,
    remove. Offset, Depth Shift and Scale below, then the material with the library button."""
    last = count(mod)
    reason = status(mod)
    row = layout.row(align=True)
    cell = row.row(align=True)
    cell.enabled = last < SLOTS and reason is None
    cell.operator(EASYTEXT_OT_level_add.bl_idname, icon="ADD")
    row.operator(EASYTEXT_OT_level_bake.bl_idname, text="", icon="FILE_REFRESH")
    if reason:
        layout.label(text=reason, icon="ERROR")
        return
    if not last:
        layout.label(text="Copies of the text, inset or outset, behind or in front.", icon="INFO")
        return
    for slot in range(last, 0, -1):
        on = bool(get(mod, slot, ""))
        header, body = layout.panel(f"easytext/levels/{slot}", default_closed=slot != last)
        _prop(header, mod, slot, "", text="", icon="HIDE_OFF" if on else "HIDE_ON", emboss=False)
        header.label(text=title(mod, slot))
        buttons = header.row(align=True)
        for icon, step in (("TRIA_UP", 1), ("TRIA_DOWN", -1)):
            cell = buttons.row(align=True)
            cell.enabled = 1 <= slot + step <= last
            op = cell.operator(EASYTEXT_OT_level_move.bl_idname, text="", icon=icon, emboss=False)
            op.slot, op.step = slot, step
        buttons.operator(EASYTEXT_OT_level_remove.bl_idname, text="", icon="X", emboss=False).slot = slot
        if body is None:
            continue
        col = body.column(align=True)
        col.active = on
        for name in ("Offset", "Depth Shift", "Scale"):
            _prop(col, mod, slot, name, text=name)
        col.separator()
        row = col.row(align=True)
        _prop(row, mod, slot, "Material", text="")
        materials.draw_button(row, field(slot, "Material"))
    line = layout.row()
    line.active = False
    line.label(text="Offsets are baked when they or the text change.")


CLASSES = (EASYTEXT_OT_level_add, EASYTEXT_OT_level_remove, EASYTEXT_OT_level_move, EASYTEXT_OT_level_bake)


def register() -> None:
    if on_depsgraph_update not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(on_depsgraph_update)


def unregister() -> None:
    if on_depsgraph_update in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(on_depsgraph_update)
