"""Variants of a text: an independent second text beside the original, and a grid of varied copies from a seed.

A variant shares the node groups and the materials with its original and nothing else. On the modifier its values
are its own with the object's copy; on the control panel they sit in the panel's tree, so a variant gets a copy
of that tree. Actions are copied, and a text with levels gets a helper object of its own.

Variants live in the collection Easy Text Variants and remember the original's name. Places are measured along
the original's own axes, so a turned text has its variants beside it too. A variant of a variant counts as one
more variant of the same original. Removing the variants of a text takes with them what belongs to them only:
helper objects, copies of the control panel, meshes and actions."""

from __future__ import annotations

import itertools
import random

import bpy
from bpy.props import BoolProperty, IntProperty
from bpy_extras.anim_utils import action_get_channelbag_for_slot
from mathutils import Vector

from . import assets, levels, ops, rigs

COLLECTION = "Easy Text Variants"
ORIGINAL_KEY = "et_variant_of"  # on a variant: the name of the original
SEED_KEY = "et_variant_seed"  # on a variant of the generator: [seed, index]
COLUMN_STEP, ROW_STEP = 1.15, 1.3  # from text to text, as a share of the original's width and height
GAP = 1e-4  # bounds that only touch, within rounding, do not overlap
DEPTH_RANGE = (0.6, 1.5)
BEVEL_RANGE = (0.5, 1.5)
LOOKS = dict(ops.PRESET_GROUPS)["Look"]
# What a look preset may set but a variant keeps from its original: the size and the whole motion.
KEPT = ("Size", *(name for name in ops._MOTION_BASE if name != "Plate"))


# ---------------------------------------------------------------------------------------------- the copy
def _collection(context) -> bpy.types.Collection:
    """The collection of the variants, in the scene and visible: a variant nobody sees looks like a failure."""
    coll = bpy.data.collections.get(COLLECTION) or bpy.data.collections.new(COLLECTION)
    root = context.scene.collection
    if coll not in root.children_recursive:
        root.children.link(coll)
    coll.hide_viewport = False
    stack = [context.view_layer.layer_collection]
    while stack:
        layer = stack.pop()
        stack.extend(layer.children)
        if layer.collection == coll:
            layer.exclude = layer.hide_viewport = False
    return coll


def _animated(item: bpy.types.ID) -> list:
    """What holds an action on a data-block: its animation data and the strips of its NLA tracks."""
    data = item.animation_data
    if data is None:
        return []
    strips = [strip for track in data.nla_tracks for strip in track.strips]
    return [holder for holder in (data, *strips) if holder.action is not None]


def _own_actions(*items: bpy.types.ID) -> None:
    """Give copied data-blocks copies of their actions: Blender's copy shares them with the original."""
    copies: dict[bpy.types.Action, bpy.types.Action] = {}  # an object and its data can share one action
    for item in items:
        if item.animation_data is not None:
            item.animation_data.use_tweak_mode = False  # in NLA tweak mode the action is read-only
        for holder in _animated(item):
            action, slot = holder.action, holder.action_slot
            identifier = slot.identifier if slot is not None else None
            if action not in copies:
                copies[action] = action.copy()
            holder.action = copies[action]
            holder.action_slot = copies[action].slots[identifier] if identifier is not None else None


def _animated_paths(item: bpy.types.ID) -> set[str]:
    """The data paths that keyframes (also in NLA strips) or drivers write on a data-block."""
    curves = list(item.animation_data.drivers) if item.animation_data is not None else []
    for holder in _animated(item):
        bag = action_get_channelbag_for_slot(holder.action, holder.action_slot)
        curves += bag.fcurves if bag is not None else ()
    return {curve.data_path for curve in curves}


def _original(context, ob: bpy.types.Object) -> bpy.types.Object:
    """The text that `ob` is a variant of, or `ob` itself (also when that text is gone or was renamed)."""
    found = context.scene.objects.get(ob.get(ORIGINAL_KEY, ""))
    return found if assets.text_modifier(found) is not None else ob


def _own_helper(variant: bpy.types.Object, mod: bpy.types.NodesModifier) -> None:
    """Give a copied text its own copy of the baked level outlines; `_bake` renews them where they differ."""
    found = rigs.get_modifier_input(mod, levels.SOURCE) if levels.available(mod) else None
    if not levels._ours(found):
        return
    own = found.copy()
    own.data = found.data.copy()
    own.name = own.data.name = f"{variant.name} Levels"
    own[levels.OWNER_KEY] = variant.name
    rigs.set_modifier_input(mod, levels.SOURCE, own)


def _copy(context, source: bpy.types.Object, original: bpy.types.Object) -> bpy.types.Object:
    """An independent copy of `source` in the variants' collection, at the place of `source`."""
    variant = source.copy()
    variant.name = f"{original.name} Variant"
    variant.data = source.data.copy()
    variant[ORIGINAL_KEY] = original.name
    if SEED_KEY in variant:
        del variant[SEED_KEY]
    mod = assets.text_modifier(variant)
    parts = [variant, variant.data]
    if rigs.is_panel(mod.node_group):
        mod.node_group = mod.node_group.copy()
        parts.append(mod.node_group)
    _own_actions(*parts)
    _own_helper(variant, mod)
    _collection(context).objects.link(variant)
    return variant


# ---------------------------------------------------------------------------------------------- the place
def _axes(original: bpy.types.Object) -> tuple[Vector, Vector, Vector]:
    """The original's local axes as directions in the world: its columns go along X, its rows up along Y."""
    return tuple(original.matrix_world.col[axis].xyz.normalized() for axis in (0, 1, 2))


def _extents(original: bpy.types.Object, objects: list[bpy.types.Object]) -> list[list[tuple[float, float]]]:
    """Of every object its (lowest, highest) place along the original's local X, Y and Z.

    Measured with the animation off: letters that have not appeared yet count, whatever the frame is."""
    paused = []
    for mod in filter(None, map(assets.text_modifier, objects)):
        try:
            if rigs.get_modifier_input(mod, "Animate"):
                rigs.set_modifier_input(mod, "Animate", False)
                paused.append(mod)
        except KeyError:
            continue
    try:
        corners = [rigs.world_corners(ob) for ob in objects]
    finally:
        for mod in paused:
            rigs.set_modifier_input(mod, "Animate", True)
    found = []
    for ob, points in zip(objects, corners, strict=True):
        mod = assets.text_modifier(ob)
        sides = []
        for axis in _axes(original):
            along = [point.dot(axis) for point in points]
            low, high = min(along), max(along)
            if high == low and mod is not None:  # without letters: its Size keeps the others away
                high += levels.size(mod)
            sides.append((low, high))
        found.append(sides)
    return found


def _place(variant: bpy.types.Object, source: bpy.types.Object, spot: Vector) -> None:
    """Move a fresh copy of `source` to `spot`, a point in the world. Rotation, scale and parent stay."""
    parent = (source.matrix_world @ source.matrix_basis.inverted_safe()).to_3x3()
    shift = parent.inverted_safe() @ (spot - source.matrix_world.translation)
    if "location" in _animated_paths(variant):  # the animation writes the location; the delta adds to it
        variant.delta_location += shift
    else:
        variant.location += shift


def _bake(context, variants: list[bpy.types.Object]) -> None:
    depsgraph = context.evaluated_depsgraph_get()
    depsgraph.update()
    for variant in variants:
        levels.refresh(variant, depsgraph)


# ---------------------------------------------------------------------------------------------- variants
def make_variant(context, ob: bpy.types.Object) -> bpy.types.Object:
    """An independent copy of the text `ob` beside its original; it becomes the active and only selected object.

    It takes the first spot, in steps from the original, where it overlaps neither that text nor a variant."""
    original = _original(context, ob)
    others = [other for other in context.scene.objects if ORIGINAL_KEY in other]
    variant = _copy(context, ob, original)
    _bake(context, [variant])
    own, fresh, *rest = _extents(original, [original, variant, *others])
    start = original.matrix_world.translation.copy()
    axes = _axes(original)
    offset = [(start - ob.matrix_world.translation).dot(axis) for axis in axes]  # from the copy to the original
    step = (own[0][1] - own[0][0]) * COLUMN_STEP

    def free(number: int) -> bool:
        moved = (offset[0] + step * number, *offset[1:])
        there = [(low + by, high + by) for (low, high), by in zip(fresh, moved, strict=True)]
        return not any(
            all(low < end - GAP and begin < high - GAP for (low, high), (begin, end) in zip(there, taken, strict=True))
            for taken in (own, *rest)
        )

    _place(variant, ob, start + axes[0] * step * next(filter(free, itertools.count(1))))
    for other in context.selected_objects:
        other.select_set(False)
    variant.select_set(True)
    context.view_layer.objects.active = variant
    return variant


def _variants_of(original: bpy.types.Object) -> list[bpy.types.Object]:
    return [ob for ob in bpy.data.objects if ob.get(ORIGINAL_KEY) == original.name and ob != original]


def _shown_only(item: bpy.types.ID) -> bool:
    """True when no data uses `item`: at most an editor still shows it."""
    editors = (bpy.types.Screen, bpy.types.WorkSpace, bpy.types.WindowManager)
    return all(isinstance(user, editors) for user in bpy.data.user_map(subset=[item])[item])


def remove_variants(context, ob: bpy.types.Object) -> int:
    """Remove the variants of the text `ob` (or of its original) and what only they used; returns their number.

    The original becomes the active and only selected object."""
    if ob.mode != "OBJECT":  # removing an object that is being edited leaks its edit data
        bpy.ops.object.mode_set(mode="OBJECT")
    original = _original(context, ob)
    found = _variants_of(original)
    names = {variant.name for variant in found}
    # by the owner's name, and by the input: a renamed variant's helper still has the old name
    helpers = {item for item in bpy.data.objects if item.get(levels.OWNER_KEY) in names and levels._ours(item)}
    trees, data, actions = set(), set(), set()
    for variant in found:
        parts = [variant, variant.data]
        mod = assets.text_modifier(variant)
        if mod is not None:
            held = rigs.get_modifier_input(mod, levels.SOURCE) if levels.available(mod) else None
            if levels._ours(held) and held.get(levels.OWNER_KEY) != original.name:
                helpers.add(held)
            if rigs.is_panel(mod.node_group) and mod.node_group.name != assets.PANEL_GROUP:
                trees.add(mod.node_group)
                parts.append(mod.node_group)
        data.add(variant.data)
        actions.update(holder.action for part in parts for holder in _animated(part))
    bpy.data.batch_remove(found)
    # the copies of the panel go before the helpers: on the control panel the tree holds the helper
    bpy.data.batch_remove([tree for tree in trees if _shown_only(tree)])
    unused = [item for item in helpers if _shown_only(item)]
    data.update(item.data for item in unused)
    bpy.data.batch_remove(unused)
    bpy.data.batch_remove([item for item in (*data, *actions) if item.users == 0])
    coll = bpy.data.collections.get(COLLECTION)
    if coll is not None and not coll.objects and not coll.children:
        bpy.data.collections.remove(coll)
    for other in context.selected_objects:
        other.select_set(False)
    if original.name in context.view_layer.objects:
        original.select_set(True)
        context.view_layer.objects.active = original
    return len(found)


def _vary(mod, draws: tuple, presets: bool, depth: bool, bevel: bool, fonts: list) -> None:
    """Change the values of one variant. `draws` are four numbers from 0 to 1: preset, depth, bevel, font.
    An input with keyframes or a driver is left alone."""
    look, deep, wide, face = draws

    def fixed(name: str) -> bool:
        holder, attribute = rigs.value_holder(mod, name)
        return holder.path_from_id(attribute) in _animated_paths(holder.id_data)

    original_depth = rigs.get_modifier_input(mod, "Depth")
    if presets:
        key = LOOKS[int(look * len(LOOKS))]
        before = {}
        for name in {**dict.fromkeys(KEPT), **ops.PRESETS[key][2]}:
            try:
                if name in KEPT or fixed(name):
                    before[name] = ops._own(rigs.get_modifier_input(mod, name))
            except KeyError:  # an older text lacks this input
                continue
        ops.apply_preset(mod, key)
        for name, value in before.items():
            rigs.set_modifier_input(mod, name, value)
    if depth and not fixed("Depth"):
        low, high = DEPTH_RANGE
        rigs.set_modifier_input(mod, "Depth", original_depth * (low + (high - low) * deep))
    if bevel and rigs.get_modifier_input(mod, "Bevel") and not fixed("Bevel Width"):
        low, high = BEVEL_RANGE
        width = rigs.get_modifier_input(mod, "Bevel Width")
        rigs.set_modifier_input(mod, "Bevel Width", width * (low + (high - low) * wide))
    if fonts and not fixed("Font"):
        rigs.set_modifier_input(mod, "Font", fonts[int(face * len(fonts))])


def variations(
    context,
    ob: bpy.types.Object,
    count: int = 6,
    columns: int = 3,
    seed: int = 1,
    *,
    vary_preset: bool = True,
    vary_depth: bool = True,
    vary_bevel: bool = True,
    vary_font: bool = False,
) -> list[bpy.types.Object]:
    """A grid of `count` varied copies of the text `ob` beside its original; the same seed gives the same grid.

    The steps are measured on the finished copies, so the largest of them has room. The rows go up from the
    original's row: a text stands upright as a rule, and below it is the floor. When the original has variants
    already, the grid starts above the highest of them.
    The copies are selected, so the grid can be moved; `ob` stays active, so the next grid starts from it."""
    original = _original(context, ob)
    earlier = [other for other in context.scene.objects if other.get(ORIGINAL_KEY) == original.name]
    fonts = list(bpy.data.fonts) if vary_font else []
    generator = random.Random(seed)
    made = []
    for index in range(count):
        # all four are drawn whatever is switched on: a switch does not change what the others give
        draws = tuple(generator.random() for _ in range(4))
        variant = _copy(context, ob, original)
        variant[SEED_KEY] = [seed, index]
        _vary(assets.text_modifier(variant), draws, vary_preset, vary_depth, vary_bevel, fonts)
        made.append(variant)
    _bake(context, made)
    own, *rest = _extents(original, [original, *made, *earlier])
    run, before = rest[:count], rest[count:]
    column = max(high - low for (low, high), *_rest in run) * COLUMN_STEP
    row = max(high - low for _columns, (low, high), _depth in run) * ROW_STEP
    left = max(column, (own[0][1] - own[0][0]) * COLUMN_STEP)  # an original wider than its variants has room too
    start = original.matrix_world.translation.copy()
    right, up, _depth = _axes(original)
    lift = 0.0
    if before:
        # how far a copy reaches below its own origin (they still stand where `ob` does), and the room between rows
        reach = ob.matrix_world.translation.dot(up) - min(low for _columns, (low, _high), _depth in run)
        highest = max(high for _columns, (_low, high), _depth in before)
        lift = highest - start.dot(up) + row * (1.0 - 1.0 / ROW_STEP) + reach
    for index, variant in enumerate(made):
        _place(variant, ob, start + right * (left + index % columns * column) + up * (lift + index // columns * row))
    for other in context.selected_objects:
        other.select_set(False)
    for variant in made:
        variant.select_set(True)
    context.view_layer.objects.active = ob
    return made


# ---------------------------------------------------------------------------------------------- operators
class _VariantOperator:
    @classmethod
    def poll(cls, context):
        return assets.text_modifier(context.active_object) is not None


class EASYTEXT_OT_make_variant(_VariantOperator, bpy.types.Operator):
    """Make an independent copy of the active text beside it, with the same materials"""

    bl_idname = "easytext.make_variant"
    bl_label = "Make Variant"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        make_variant(context, context.active_object)
        return {"FINISHED"}


class EASYTEXT_OT_variations(_VariantOperator, bpy.types.Operator):
    """Make a grid of varied copies of the active text; the same seed gives the same grid"""

    bl_idname = "easytext.variations"
    bl_label = "Variations"
    bl_options = {"REGISTER", "UNDO"}

    count: IntProperty(name="Count", description="Number of variants", min=2, max=24, default=6)
    columns: IntProperty(name="Columns", description="Variants side by side in a row", min=1, max=8, default=3)
    seed: IntProperty(name="Seed", description="Another seed gives another grid", default=1)
    vary_preset: BoolProperty(name="Vary Preset", description="Give each variant one of the look presets", default=True)
    vary_depth: BoolProperty(
        name="Vary Depth", description="From 0.6 to 1.5 times the depth of the original", default=True
    )
    vary_bevel: BoolProperty(
        name="Vary Bevel", description="From 0.5 to 1.5 times the bevel width, where the bevel is on", default=True
    )
    vary_font: BoolProperty(
        name="Vary Font", description="Give each variant one of the fonts loaded in this file", default=False
    )

    def draw(self, _context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        col = layout.column()
        col.prop(self, "count")
        col.prop(self, "columns")
        col.prop(self, "seed")
        col = layout.column(heading="Vary")  # one heading for the four switches, as Blender's own dialogs do
        col.prop(self, "vary_preset", text="Preset")
        col.prop(self, "vary_depth", text="Depth")
        col.prop(self, "vary_bevel", text="Bevel")
        col.prop(self, "vary_font", text="Font")

    def execute(self, context):
        variations(
            context,
            context.active_object,
            self.count,
            self.columns,
            self.seed,
            vary_preset=self.vary_preset,
            vary_depth=self.vary_depth,
            vary_bevel=self.vary_bevel,
            vary_font=self.vary_font,
        )
        return {"FINISHED"}


class EASYTEXT_OT_remove_variants(_VariantOperator, bpy.types.Operator):
    """Remove all variants of this text, together with what only they used"""

    bl_idname = "easytext.remove_variants"
    bl_label = "Remove Variants"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return super().poll(context) and bool(_variants_of(_original(context, context.active_object)))

    def invoke(self, context, event):
        original = _original(context, context.active_object)
        count = len(_variants_of(original))
        return context.window_manager.invoke_confirm(
            self,
            event,
            title=self.bl_label,
            message=f"Remove {count} {'variant' if count == 1 else 'variants'} of {original.name}?",
            confirm_text="Remove",
        )

    def execute(self, context):
        count = remove_variants(context, context.active_object)
        self.report({"INFO"}, f"Removed {count} {'variant' if count == 1 else 'variants'}")
        return {"FINISHED"}


CLASSES = (EASYTEXT_OT_make_variant, EASYTEXT_OT_variations, EASYTEXT_OT_remove_variants)
