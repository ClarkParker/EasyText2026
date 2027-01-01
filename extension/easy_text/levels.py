"""Levels of a text: stacked copies from inset or outset outlines, and the bake that makes those outlines.

The node groups hold five fixed slots, `Level 1` to `Level 5` (`.ET Levels`), and `Level Count`, the number in
use. A level has an Offset (outset or inset of the outline), a Shift along the depth, a Depth, a Scale from the
centre of the text and a Material. Shift, Depth, Scale and Material are plain node inputs.

The Offset is not: no node offsets an outline. So the add-on does it with a polygon offset (pyclipper) and
stores the result as edge loops in the mesh of a helper object, which the nodes read (input Level Outlines).
The helper belongs to the text, sits in no collection and is saved with the file. The outlines to offset are
read from the evaluated text itself, where `.ET Levels` hands them out as an instance of scale zero.

The bake runs after every change that gives the text other outlines or other offsets: the operators here call
it directly, and a handler on depsgraph updates and frame changes calls it through a timer. A signature of
what went in is kept on the helper's mesh, so nothing is baked twice. Renders are left alone: a level keeps
the outlines of its last bake there, which only shows when the typography or an Offset is keyframed."""

from __future__ import annotations

import hashlib
import traceback

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import EnumProperty, IntProperty

from . import assets, layers, materials, rigs

try:
    import pyclipper
except ImportError:  # no wheel for this platform: the panel says so and the operators stay grey
    pyclipper = None

SLOTS = 5
LEVEL_BASE = 8  # et_char_index of a baked outline = letter index * LEVEL_BASE + level (as in .ET Levels)
COUNT = "Level Count"
SOURCE = "Level Outlines"
SIGNATURE_KEY = "et_levels_signature"  # on the helper's mesh: what the bake was made from
OWNER_KEY = "et_levels_owner"  # on the helper: the name of the text it was made for
HELPER_KEY = "et_levels_helper"  # on the helper's mesh: the add-on made it; the bake writes to no other mesh
BAKE_VERSION = 1  # part of the signature: raise it when the bake itself changes
UNITS = 100000.0  # the polygon offset works on integers: 1 unit = 0.00001 m
MITER_LIMIT = 3.0  # a sharp corner may reach this many offsets out before it is cut square
ARC = 0.008  # how far a round corner may leave the true arc, as a share of the offset: as round at any size
DEFAULTS = {  # the fields of a slot ("" is its on/off toggle) with the values of an unused slot
    "": False,
    "Offset": 0.04,
    "Round": False,
    "Shift": 0.0,
    "Depth": 0.1,
    "Scale": 1.0,
    "Material": None,
}
# A new level is this much wider and this much further back than the last, per metre of the text's Size: a
# large text and a small one get the same look.
STEP_OFFSET, STEP_DEPTH = 0.03, 0.04
SIZED = ("Offset", "Shift", "Depth")  # the fields of a preset that are written per metre of Size
# The materials of new levels, by slot: one hue that gets darker with the distance, so the stack reads as
# depth. sRGB hex from the Tailwind palette (amber 400, 600, 800, stone 700, 900); every step has about half
# the luminance of the one before.
PALETTE = ("#FBBF24", "#D97706", "#92400E", "#44403C", "#1C1917")
ROUGHNESS = 0.5  # matt, like paint: the levels carry the colour, the text keeps the highlights
# key: (label, description, the levels). Offset, Shift and Depth are per metre of the text's Size.
# "front": True puts a level on the front face; "rise" adds that share of the text's Depth to the level's.
PRESETS = {
    "OUTLINE": (
        "Outline",
        "A rim behind every letter",
        [{"Offset": STEP_OFFSET, "Shift": -STEP_DEPTH, "Depth": STEP_DEPTH}],
    ),
    "FRAME": (
        "Frame",
        "A body around every letter; the text stands out of it",
        [{"Offset": STEP_OFFSET, "Shift": -STEP_DEPTH, "Depth": STEP_DEPTH, "rise": 0.6}],
    ),
    "STEPS": (
        "Steps",
        "Three levels behind the text, each wider and further back",
        [{"Offset": STEP_OFFSET * step, "Shift": -STEP_DEPTH * step, "Depth": STEP_DEPTH} for step in (1, 2, 3)],
    ),
    "INLAY": (
        "Inlay",
        "An inset level on the front face",
        [{"Offset": -0.025, "Shift": 0.0, "Depth": 0.015, "front": True}],
    ),
}


def field(slot: int, name: str) -> str:
    """Interface name of a slot's input: 'Level 3' (its on/off toggle), 'Level 3 Offset', ..."""
    return f"Level {slot} {name}".rstrip()


def available(mod) -> bool:
    """True for a text whose node groups have the levels (3.0.20 and later)."""
    try:
        for name in (COUNT, SOURCE, *(field(1, name) for name in DEFAULTS)):
            rigs.value_holder(mod, name)
    except (KeyError, AttributeError):
        return False
    return True


def get(mod, slot: int, name: str):
    return rigs.get_modifier_input(mod, field(slot, name))


def read(mod, slot: int) -> dict:
    return {name: get(mod, slot, name) for name in DEFAULTS}


def write(mod, slot: int, values: dict) -> None:
    for name, value in values.items():
        rigs.set_modifier_input(mod, field(slot, name), value)


def count(mod) -> int:
    """Number of levels in the stack."""
    return max(0, min(SLOTS, int(rigs.get_modifier_input(mod, COUNT))))


def color(slot: int) -> tuple[float, float, float]:
    """The palette colour of a slot as linear RGB, which is what a material takes."""
    value = PALETTE[slot - 1].lstrip("#")
    channels = (int(value[at : at + 2], 16) / 255.0 for at in (0, 2, 4))
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)


def level_material(slot: int) -> bpy.types.Material:
    """The material of a new level; one the file already has under that name is kept as it is."""
    return layers.material(f"Text Level {slot}", color(slot), roughness=ROUGHNESS)


def size(mod) -> float:
    """The text's Size, the measure of a new level."""
    try:
        return max(float(rigs.get_modifier_input(mod, "Size")), 0.001)
    except KeyError:
        return 1.0


def add(mod) -> int:
    """A new level behind the last one, a step wider; returns its slot, 0 when the stack is full."""
    slot = count(mod) + 1
    if slot > SLOTS:
        return 0
    unit = size(mod)
    values = {
        **DEFAULTS,
        "": True,
        "Offset": STEP_OFFSET * slot * unit,
        "Shift": -STEP_DEPTH * slot * unit,
        "Depth": STEP_DEPTH * unit,
        "Material": level_material(slot),
    }
    write(mod, slot, values)
    rigs.set_modifier_input(mod, COUNT, slot)
    return slot


def remove(mod, slot: int) -> bool:
    """Take a level out; the levels after it move up one slot."""
    last = count(mod)
    if not 1 <= slot <= last:
        return False
    for lower in range(slot, last):
        write(mod, lower, read(mod, lower + 1))
    write(mod, last, DEFAULTS)
    rigs.set_modifier_input(mod, COUNT, last - 1)
    return True


def clear(mod) -> None:
    """Take every level off the text."""
    for slot in range(1, SLOTS + 1):
        write(mod, slot, DEFAULTS)
    rigs.set_modifier_input(mod, COUNT, 0)


def apply_preset(mod, key: str) -> int:
    """Replace the stack with a preset; returns the number of its levels."""
    _label, _description, spec = PRESETS[key]
    try:
        text_depth = float(rigs.get_modifier_input(mod, "Depth"))
    except KeyError:
        text_depth = 0.1
    for slot in range(1, SLOTS + 1):
        write(mod, slot, DEFAULTS)
    unit = size(mod)
    for slot, fields in enumerate(spec, start=1):
        sized = {name: value * unit if name in SIZED else value for name, value in fields.items()}
        values = {**DEFAULTS, "": True, **sized, "Material": level_material(slot)}
        if values.pop("front", False):
            values["Shift"] += text_depth
        values["Depth"] += values.pop("rise", 0.0) * text_depth
        write(mod, slot, values)
    rigs.set_modifier_input(mod, COUNT, len(spec))
    return len(spec)


# ---------------------------------------------------------------------------------------------- the bake
def _per_curve(curves, name: str, key: str, width: int, dtype, offsets) -> np.ndarray:
    """An attribute of the outline as one row per curve; a point attribute gives its curve's first point."""
    layer = curves.attributes.get(name)
    if layer is None:
        return np.zeros((len(curves.curves), width), dtype=dtype)
    values = np.empty(len(layer.data) * width, dtype=dtype)
    layer.data.foreach_get(key, values)
    values = values.reshape(-1, width)
    return values if layer.domain == "CURVE" else values[offsets[:-1]]


def outline(ob, depsgraph) -> dict | None:
    """The clean outlines the text has right now, read from the probe of the evaluated object (.ET Levels).

    None when the text has no probe: it has no level, or it is not evaluated for the viewport. A probe with
    nothing in it is a text without letters: that gives outlines without a curve, so its levels go too."""
    geometry = ob.evaluated_get(depsgraph).evaluated_geometry()
    sets = [found for found in geometry.instance_references() if isinstance(found, bpy.types.GeometrySet)]
    curves = next((found.curves for found in sets if found.curves is not None), None)
    if curves is None or not len(curves.points) or not len(curves.curves):
        bare = all(found.curves is None and found.mesh is None and found.pointcloud is None for found in sets)
        if curves is None and not (sets and bare):
            return None
        none = np.zeros(0, dtype=np.int32)
        return {
            "position": np.zeros((0, 2), dtype=np.float64),
            "offsets": np.zeros(1, dtype=np.int32),
            **dict.fromkeys(("char", "letter", "word", "line"), none),
            "pivot": np.zeros((0, 3), dtype=np.float32),
        }
    position = np.empty(len(curves.points) * 3, dtype=np.float32)
    curves.attributes["position"].data.foreach_get("vector", position)
    offsets = np.empty(len(curves.curves) + 1, dtype=np.int32)
    curves.curve_offset_data.foreach_get("value", offsets)

    def ints(name: str) -> np.ndarray:
        return _per_curve(curves, name, "value", 1, np.int32, offsets)[:, 0]

    return {
        "position": position.reshape(-1, 3)[:, :2].astype(np.float64),
        "offsets": offsets,
        "char": ints("et_char_index"),
        "letter": ints("et_letter_index"),
        "word": ints("et_word_index"),
        "line": ints("et_line_index"),
        "pivot": _per_curve(curves, "et_pivot", "vector", 3, np.float32, offsets),
    }


def settings(mod) -> list[tuple[float, bool]]:
    """What the bake needs of every level in the stack: its offset and whether its corners are round."""
    return [
        (round(float(get(mod, slot, "Offset")), 6), bool(get(mod, slot, "Round"))) for slot in range(1, count(mod) + 1)
    ]


def fill_rule(mod) -> str:
    try:
        return str(rigs.get_modifier_input(mod, "Fill Rule"))
    except KeyError:
        return "Even-Odd"


def signature(shape: dict, levels: list, rule: str) -> str:
    """One string for everything the bake depends on; equal signatures give equal bakes."""
    digest = hashlib.sha1(repr((BAKE_VERSION, levels, rule)).encode())
    digest.update(np.round(shape["position"] * UNITS).astype(np.int64).tobytes())
    digest.update(np.round(shape["pivot"].astype(np.float64) * UNITS).astype(np.int64).tobytes())
    for key in ("offsets", "char", "letter", "word", "line"):
        digest.update(np.ascontiguousarray(shape[key]).tobytes())
    return digest.hexdigest()


def bake(mesh: bpy.types.Mesh, shape: dict, levels: list, rule: str) -> int:
    """Write the offset outlines of every level into `mesh` as edge loops; returns the number of points.

    Letter by letter: the outlines of a letter are first made one clean polygon set under the text's fill rule,
    then offset once per level. An inset that is wider than a stroke leaves nothing of that stroke."""
    fill = pyclipper.PFT_NONZERO if rule == "Non-Zero" else pyclipper.PFT_EVENODD
    grid = np.round(shape["position"] * UNITS).astype(np.int64)
    offsets, char = shape["offsets"], shape["char"]
    letters: dict[int, tuple[int, list]] = {}  # letter index -> (its first curve, its paths)
    for curve in range(len(char)):
        start, end = int(offsets[curve]), int(offsets[curve + 1])
        if end - start >= 3:
            letters.setdefault(int(char[curve]), (curve, []))[1].append(grid[start:end].tolist())
    points, edges, index, rows = [], [], [], []
    total = 0
    for letter, (curve, paths) in letters.items():
        try:
            clean = pyclipper.SimplifyPolygons(paths, fill)
        except pyclipper.ClipperException:
            continue
        for level, (delta, rounded) in enumerate(levels, start=1):
            result = clean
            if clean and abs(delta) > 1e-7:
                offset = pyclipper.PyclipperOffset(MITER_LIMIT, max(abs(delta) * ARC * UNITS, 1.0))
                try:
                    offset.AddPaths(
                        clean, pyclipper.JT_ROUND if rounded else pyclipper.JT_MITER, pyclipper.ET_CLOSEDPOLYGON
                    )
                    result = offset.Execute(delta * UNITS)
                except pyclipper.ClipperException:
                    result = []
            for path in result:
                size = len(path)
                if size < 3:
                    continue
                points.append(np.asarray(path, dtype=np.float64) / UNITS)
                ring = np.arange(total, total + size, dtype=np.int32)
                edges.append(np.stack((ring, np.roll(ring, -1)), axis=1))
                index.append(np.full(size, letter * LEVEL_BASE + level, dtype=np.int32))
                rows.append(np.full(size, curve, dtype=np.int32))
                total += size
    mesh.clear_geometry()
    if total:
        row = np.concatenate(rows)
        co = np.zeros((total, 3), dtype=np.float32)
        co[:, :2] = np.concatenate(points)
        mesh.vertices.add(total)
        mesh.vertices.foreach_set("co", co.ravel())
        mesh.edges.add(total)
        mesh.edges.foreach_set("vertices", np.concatenate(edges).ravel())
        for name, values in (
            ("et_char_index", np.concatenate(index)),
            ("et_letter_index", shape["letter"][row]),
            ("et_word_index", shape["word"][row]),
            ("et_line_index", shape["line"][row]),
        ):
            mesh.attributes.new(name, "INT", "POINT").data.foreach_set("value", values.astype(np.int32))
        pivot = np.ascontiguousarray(shape["pivot"][row], dtype=np.float32)
        mesh.attributes.new("et_pivot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", pivot.ravel())
    mesh.update()
    return total


def _taken(ob, found) -> bool:
    """True when the helper belongs to another text: this one is a copy of that text and needs its own."""
    owner = bpy.data.objects.get(found.get(OWNER_KEY, ""))
    if owner is None or owner == ob:
        return False
    mod = assets.text_modifier(owner)
    if mod is None or mod.node_group.name != assets.TEXT_GROUP or not available(mod):
        return False
    return rigs.get_modifier_input(mod, SOURCE) == found


def _ours(found) -> bool:
    """True for an object the bake may write to: a local mesh object whose mesh the add-on made. The input
    is an object picker on the control panel's node, so it can hold any mesh of the user."""
    return (
        found is not None
        and found.type == "MESH"
        and found.library is None
        and found.data.library is None
        and bool(found.data.get(HELPER_KEY))
    )


def helper(ob, mod, *, create: bool = True):
    """The helper object that holds the baked outlines of this text; made on first use, and made anew when
    the input holds an object that is not a helper."""
    found = rigs.get_modifier_input(mod, SOURCE)
    if _ours(found):
        if mod.node_group.name != assets.TEXT_GROUP or not _taken(ob, found):
            if mod.node_group.name == assets.TEXT_GROUP:
                found[OWNER_KEY] = ob.name
            return found
    if not create:
        return None
    name = f"{ob.name} Levels"
    mesh = bpy.data.meshes.new(name)
    mesh[HELPER_KEY] = True
    found = bpy.data.objects.new(name, mesh)
    found[OWNER_KEY] = ob.name
    rigs.set_modifier_input(mod, SOURCE, found)
    return found


def refresh(ob, depsgraph, *, force: bool = False) -> bool:
    """Bake the levels of a text when its outlines or offsets are not the ones of the last bake.

    Returns True when it baked. The depsgraph has to be up to date and for the viewport."""
    mod = assets.text_modifier(ob)
    if pyclipper is None or mod is None or not available(mod) or not count(mod):
        return False
    shape = outline(ob, depsgraph)
    if shape is None:
        return False
    levels, rule = settings(mod), fill_rule(mod)
    stamp = signature(shape, levels, rule)
    target = helper(ob, mod)
    if not force and target.data.get(SIGNATURE_KEY) == stamp:
        return False
    bake(target.data, shape, levels, rule)
    target.data[SIGNATURE_KEY] = stamp
    target.update_tag()
    ob.update_tag()
    return True


# ---------------------------------------------------------------------------------------------- handlers
_pending: set[str] = set()
_failed: set[str] = set()  # texts whose last automatic bake raised: their panel says so and offers Refresh


def _has_levels(ob) -> bool:
    mod = assets.text_modifier(ob)
    return mod is not None and available(mod) and count(mod) > 0


def _bake_pending():
    """Timer: bake the texts the handlers noted. A handler must not change data itself, a timer may."""
    if bpy.app.is_job_running("RENDER"):
        return 1.0  # the names stay: a text changed during a render is baked after it
    names = sorted(_pending)
    _pending.clear()
    try:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    except Exception:  # no context to evaluate in: the next change notes the texts again
        traceback.print_exc()
        return None
    for name in names:
        ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        try:
            refresh(ob, depsgraph)
            _failed.discard(name)
        except Exception:  # a failed bake leaves the last outlines; the timer must not raise into Blender
            if name not in _failed:
                traceback.print_exc()
            _failed.add(name)
    return 0.1 if _pending else None  # a name noted while this ran has no timer of its own


def _note(names) -> None:
    _pending.update(names)
    if _pending and not bpy.app.timers.is_registered(_bake_pending):
        bpy.app.timers.register(_bake_pending, first_interval=0.0)


@persistent
def _on_update(_scene, depsgraph) -> None:
    if pyclipper is None or depsgraph.mode != "VIEWPORT":
        return
    names = []
    for update in depsgraph.updates:
        if update.is_updated_geometry and isinstance(update.id, bpy.types.Object):
            ob = update.id.original
            if _has_levels(ob):
                names.append(ob.name)
    if names:
        _note(names)


@persistent
def _on_frame(scene, depsgraph) -> None:
    if pyclipper is None or depsgraph is None or depsgraph.mode != "VIEWPORT":
        return
    names = []
    for ob in scene.objects:
        mod = assets.text_modifier(ob)
        animated = ob.animation_data is not None or (mod is not None and mod.node_group.animation_data is not None)
        if animated and _has_levels(ob):
            names.append(ob.name)
    if names:
        _note(names)


@persistent
def _on_load(*_args) -> None:
    """Another file: the names noted for the last one mean nothing here."""
    _pending.clear()
    _failed.clear()


def register_handlers() -> None:
    for handlers, function in (
        (bpy.app.handlers.depsgraph_update_post, _on_update),
        (bpy.app.handlers.frame_change_post, _on_frame),
        (bpy.app.handlers.load_post, _on_load),
    ):
        if function not in handlers:
            handlers.append(function)


def unregister_handlers() -> None:
    for handlers, function in (
        (bpy.app.handlers.depsgraph_update_post, _on_update),
        (bpy.app.handlers.frame_change_post, _on_frame),
        (bpy.app.handlers.load_post, _on_load),
    ):
        if function in handlers:
            handlers.remove(function)
    if bpy.app.timers.is_registered(_bake_pending):
        bpy.app.timers.unregister(_bake_pending)
    _pending.clear()
    _failed.clear()


# ---------------------------------------------------------------------------------------------- operators
def _mod(context):
    mod = assets.text_modifier(context.active_object)
    return mod if mod is not None and available(mod) else None


def _bake_now(context, *, force: bool = False) -> bool:
    """Bake right after an operator changed the stack, so its result shows at once and undo holds both."""
    baked = refresh(context.active_object, context.evaluated_depsgraph_get(), force=force)
    _failed.discard(context.active_object.name)
    return baked


class _LevelOperator:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return pyclipper is not None and _mod(context) is not None


class EASYTEXT_OT_level_add(_LevelOperator, bpy.types.Operator):
    """Add a level behind the last one, a step wider"""

    bl_idname = "easytext.level_add"
    bl_label = "Add Level"

    def execute(self, context):
        if not add(_mod(context)):
            self.report({"WARNING"}, f"A text has {SLOTS} levels at most")
            return {"CANCELLED"}
        _bake_now(context)
        return {"FINISHED"}


class EASYTEXT_OT_level_remove(_LevelOperator, bpy.types.Operator):
    """Remove this level (its material stays in the file)"""

    bl_idname = "easytext.level_remove"
    bl_label = "Remove Level"

    slot: IntProperty(name="Level", min=1, max=SLOTS, default=1)

    def execute(self, context):
        if not remove(_mod(context), self.slot):
            return {"CANCELLED"}
        _bake_now(context)
        return {"FINISHED"}


class EASYTEXT_OT_level_preset(_LevelOperator, bpy.types.Operator):
    """Replace the levels of the text with a ready-made set"""

    bl_idname = "easytext.level_preset"
    bl_label = "Level Preset"

    preset: EnumProperty(
        name="Preset", items=[(key, label, description) for key, (label, description, _spec) in PRESETS.items()]
    )

    def execute(self, context):
        apply_preset(_mod(context), self.preset)
        _bake_now(context)
        return {"FINISHED"}


class EASYTEXT_OT_level_refresh(_LevelOperator, bpy.types.Operator):
    """Make the outlines of the levels again from the text as it is now"""

    bl_idname = "easytext.level_refresh"
    bl_label = "Refresh Outlines"

    def execute(self, context):
        _bake_now(context, force=True)
        return {"FINISHED"}


class EASYTEXT_OT_level_clear(_LevelOperator, bpy.types.Operator):
    """Remove every level from the text (their materials stay in the file)"""

    bl_idname = "easytext.level_clear"
    bl_label = "Remove All Levels"

    def execute(self, context):
        clear(_mod(context))
        return {"FINISHED"}


class EASYTEXT_MT_level_specials(bpy.types.Menu):
    """What is rarely needed, as Blender's own lists have it: a menu beside the stack"""

    bl_label = "Level Specials"

    def draw(self, _context):
        layout = self.layout
        layout.operator(EASYTEXT_OT_level_refresh.bl_idname, icon="FILE_REFRESH")
        layout.separator()
        layout.operator(EASYTEXT_OT_level_clear.bl_idname, icon="X")


def _prop(layout, mod, slot: int, name: str, **kwargs) -> None:
    holder, attribute = rigs.value_holder(mod, field(slot, name))
    layout.prop(holder, attribute, **kwargs)


def _summary(offset: float) -> str:
    """The offset of a level in the scene's units, for its header: '+3 cm', '-2.5 cm'."""
    units = bpy.context.scene.unit_settings
    length = bpy.utils.units.to_string(units.system, "LENGTH", abs(offset) * units.scale_length, precision=3)
    return ("-" if offset < 0 else "+") + length


def _roomy(units: float = 13.0) -> bool:
    """Whether the region being drawn has room for a level's preview and offset; a narrow sidebar keeps the names."""
    region = bpy.context.region
    if region is None:
        return True
    return region.width >= units * 20.0 * bpy.context.preferences.system.ui_scale


def draw(layout, mod) -> None:
    """The stack, the level nearest to the text first. Each level folds; its row has the eye, the preview of
    its material, its offset and remove. One main action, Add Level; what is rarely needed sits in the menu."""
    if pyclipper is None:
        layout.label_multiline(text="Levels need pyclipper. Easy Text ships none for this system.", icon="ERROR")
        return
    last = count(mod)
    row = layout.row(align=True)
    cell = row.row(align=True)
    cell.enabled = last < SLOTS
    cell.operator(EASYTEXT_OT_level_add.bl_idname, icon="ADD")
    row.operator_menu_enum(EASYTEXT_OT_level_preset.bl_idname, "preset", text="Presets")
    if not last:
        layout.label_multiline(text="A level is a wider or narrower copy of the text.", icon="INFO")
        return
    row.menu(EASYTEXT_MT_level_specials.__name__, text="", icon="DOWNARROW_HLT")
    if mod.id_data.name in _failed:
        alert = layout.row()
        alert.label(text="Outlines out of date", icon="ERROR")
        action = alert.row()
        action.alignment = "RIGHT"
        action.operator(EASYTEXT_OT_level_refresh.bl_idname, text="Refresh")
    roomy = _roomy()
    for slot in range(1, last + 1):
        on = bool(get(mod, slot, ""))
        material = get(mod, slot, "Material")
        header, body = layout.panel(f"easytext/levels/{slot}", default_closed=slot != last)
        _prop(header, mod, slot, "", text="", icon="HIDE_OFF" if on else "HIDE_ON", emboss=False)
        title = header.row()
        title.active = on
        if material is not None and roomy:
            title.label(text=f"Level {slot}", icon_value=layout.icon(material))
        else:
            title.label(text=f"Level {slot}")
        if roomy:
            note = header.row()
            note.alignment = "RIGHT"
            note.active = False
            note.label(text=_summary(float(get(mod, slot, "Offset"))))
        header.operator(EASYTEXT_OT_level_remove.bl_idname, text="", icon="X", emboss=False).slot = slot
        if body is None:
            continue
        col = body.column(align=True)
        col.active = on
        _prop(col, mod, slot, "Offset", text="Offset")
        _prop(col, mod, slot, "Round", text="Round Corners")
        col.separator()
        _prop(col, mod, slot, "Shift", text="Shift")
        _prop(col, mod, slot, "Depth", text="Depth")
        _prop(col, mod, slot, "Scale", text="Scale")
        col.separator()
        row = col.row(align=True)
        _prop(row, mod, slot, "Material", text="")
        materials.draw_button(row, field(slot, "Material"))


CLASSES = (
    EASYTEXT_OT_level_add,
    EASYTEXT_OT_level_remove,
    EASYTEXT_OT_level_preset,
    EASYTEXT_OT_level_refresh,
    EASYTEXT_OT_level_clear,
    EASYTEXT_MT_level_specials,
)
