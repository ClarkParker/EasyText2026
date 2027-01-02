"""Any number of lines for a text: a list in the sidebar, kept in the four line fields of the node groups.

The groups join their line fields with line breaks and leave empty fields out (`.ET Lines Join`), and a field may
hold line breaks itself, so a text has as many lines as its fields hold (measured in 5.3.1 with 400 lines). The
first lines keep a field each, as before; the last field takes the rest. A field of a modifier takes any length.
A node socket of the control panel keeps 1023 bytes (measured in 5.3.1), so there the lines are packed from the
first field on when they need the room, and a text that does not fit is not written.

Nothing is stored twice: a row of the list reads and writes the fields, and the collection on the object has as
many items as the text has lines, no more."""

from __future__ import annotations

import bpy
from bpy.props import CollectionProperty, EnumProperty, IntProperty, StringProperty

from . import assets, rigs

MODIFIER_FIELDS = ("Text", "Line 2", "Line 3", "Line 4")
PANEL_FIELDS = ("Line 1", "Line 2", "Line 3", "Line 4")
SOCKET_BYTES = 1023  # what the default value of a string socket keeps
TOO_LONG = "Too long for the control panel: four fields of 1023 characters"

_refused: set[int] = set()  # session ids of the texts whose last change did not fit
_late: set[int] = set()  # session ids of the objects whose list waits for the timer


# ---------------------------------------------------------------------------------------------- the fields
def _fields(mod) -> list[tuple] | None:
    """[(owner, property, room in bytes or None)] of the line fields in their order; None for a text without
    them, or with one fed by a wire."""
    if mod is None or mod.id_data.library is not None:
        return None
    names = PANEL_FIELDS if rigs.is_panel(mod.node_group) else MODIFIER_FIELDS
    try:
        holders = [rigs.value_holder(mod, name) for name in names]
    except (KeyError, AttributeError):
        return None
    return [(owner, prop, SOCKET_BYTES if prop == "default_value" else None) for owner, prop in holders]


def available(mod) -> bool:
    return _fields(mod) is not None


def names(mod) -> tuple[str, ...]:
    """The names of the line fields of this kind of text, the first one first."""
    return PANEL_FIELDS if rigs.is_panel(mod.node_group) else MODIFIER_FIELDS


def _split(text: str) -> list[str]:
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def pasted(text: str) -> list[str]:
    """The lines of a pasted text, without the empty lines around it and the blanks at the end of a line."""
    return [line.rstrip() for line in _split(text.strip("\r\n"))]


def read(mod) -> list[str]:
    """The lines of a text, empty ones too; [] for a text without line fields."""
    fields = _fields(mod)
    if fields is None:
        return []
    return "\n".join(value for owner, prop, _room in fields if (value := getattr(owner, prop))).split("\n")


def _chunks(lines: list[str]) -> list[str]:
    """The lines as pieces that can each stand in a field: a field that is empty is left out by the groups, so an
    empty line goes to the end of the piece before it, and the empty lines at the top to the front of the first."""
    chunks: list[str] = []
    top = 0
    for line in lines:
        if line:
            chunks.append("\n" * top + line if not chunks else line)
        elif chunks:
            chunks[-1] += "\n"
        else:
            top += 1
    return chunks or ["\n" * (len(lines) - 1)]


def _placed(chunks: list[str], rooms: list[int | None]) -> list[str] | None:
    """What each field gets: a piece each and the rest in the last field; packed from the first field on where
    that does not fit; None where the text does not fit at all."""

    def fits(text: str, room: int | None) -> bool:
        return room is None or len(text.encode()) <= room

    last = len(rooms) - 1
    plain = chunks[:last] + ["\n".join(chunks[last:])]
    plain += [""] * (len(rooms) - len(plain))
    if all(map(fits, plain, rooms)):
        return plain
    packed, rest = [], list(chunks)
    for room in rooms:
        text = ""
        while rest and fits(f"{text}\n{rest[0]}" if text else rest[0], room):
            text = f"{text}\n{rest[0]}" if text else rest[0]
            del rest[0]
        packed.append(text)
    return None if rest else packed


def write(mod, lines: list[str]) -> bool:
    """Set the lines of a text. False, with nothing changed, for a text without line fields or when the lines do
    not fit into a control panel."""
    fields = _fields(mod)
    if fields is None:
        return False
    ob = mod.id_data
    placed = _placed(_chunks(_split("\n".join(lines))), [room for _owner, _prop, room in fields])
    if placed is None:
        _refused.add(ob.session_uid)
        return False
    _refused.discard(ob.session_uid)
    for (owner, prop, _room), text in zip(fields, placed, strict=True):
        if getattr(owner, prop) != text:
            setattr(owner, prop, text)
    ob.update_tag()
    sync(ob)
    return True


# ---------------------------------------------------------------------------------------------- the list
def sync(ob) -> None:
    """As many rows as the text has lines, and the selected row among them."""
    if not hasattr(ob, "easytext_lines"):
        return  # the add-on's classes are not registered
    count = len(read(assets.text_modifier(ob)))
    rows = ob.easytext_lines
    while len(rows) < count:
        rows.add()
    while len(rows) > count:
        rows.remove(len(rows) - 1)
    if ob.easytext_line >= count:
        ob.easytext_line = max(count - 1, 0)


def _sync_late():
    """Timer: the panel found a list that does not match its text (a field changed elsewhere, undo, a new file).
    Drawing must not write, so the rows are put right here."""
    uids = set(_late)
    _late.clear()
    for ob in bpy.data.objects:
        if ob.session_uid in uids and ob.library is None:
            sync(ob)
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()
    return None


class EASYTEXT_Line(bpy.types.PropertyGroup):
    """One row of the list: it holds nothing itself, its text is the line of the same number."""

    def _index(self) -> int:
        return int(self.path_from_id().rsplit("[", 1)[1][:-1])

    def _get(self) -> str:
        lines = read(assets.text_modifier(self.id_data))
        index = EASYTEXT_Line._index(self)
        return lines[index] if index < len(lines) else ""

    def _set(self, value: str) -> None:
        mod = assets.text_modifier(self.id_data)
        lines = read(mod)
        index = EASYTEXT_Line._index(self)
        if index < len(lines):
            lines[index : index + 1] = _split(value)  # text pasted with line breaks becomes lines
            write(mod, lines)

    text: StringProperty(name="Line", description="One line of the text", get=_get, set=_set)


class EASYTEXT_UL_lines(bpy.types.UIList):
    def draw_item(self, _context, layout, _data, item, _icon, _active_data, _active_property, index=0, _flag=0):
        row = layout.row(align=True)
        number = row.row()
        number.alignment = "RIGHT"
        number.ui_units_x = 1.5
        number.active = False
        number.label(text=str(index + 1))
        row.prop(item, "text", text="", emboss=False)

    def filter_items(self, _context, data, propname):
        if not self.filter_name:
            return [], []
        rows = getattr(data, propname)
        return bpy.types.UI_UL_list.filter_items_by_name(self.filter_name, self.bitflag_filter_item, rows, "text"), []


# ---------------------------------------------------------------------------------------------- operators
class _LineOperator(bpy.types.Operator):
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return available(assets.text_modifier(context.active_object))

    def change(self, lines: list[str], index: int, context) -> tuple[list[str], int] | None:
        """(the new lines, the row selected after it), or None for nothing to do."""
        raise NotImplementedError

    def execute(self, context):
        ob = context.active_object
        mod = assets.text_modifier(ob)
        lines = read(mod)
        changed = self.change(lines, min(ob.easytext_line, len(lines) - 1), context)
        if changed is None:
            return {"CANCELLED"}
        lines, index = changed
        if not write(mod, lines):
            self.report({"ERROR"}, TOO_LONG)
            return {"CANCELLED"}
        ob.easytext_line = index
        if getattr(self, "done", ""):
            self.report({"INFO"}, self.done)
        return {"FINISHED"}


class EASYTEXT_OT_line_add(_LineOperator):
    """Add a line below the selected one"""

    bl_idname = "easytext.line_add"
    bl_label = "Add Line"

    def change(self, lines, index, _context):
        return lines[: index + 1] + [""] + lines[index + 1 :], index + 1


class EASYTEXT_OT_line_remove(_LineOperator):
    """Remove the selected line"""

    bl_idname = "easytext.line_remove"
    bl_label = "Remove Line"

    def change(self, lines, index, _context):
        rest = lines[:index] + lines[index + 1 :]
        return rest or [""], max(min(index, len(rest) - 1), 0)


class EASYTEXT_OT_line_move(_LineOperator):
    """Move the selected line up or down"""

    bl_idname = "easytext.line_move"
    bl_label = "Move Line"

    direction: EnumProperty(items=(("UP", "Up", ""), ("DOWN", "Down", "")), default="UP")

    def change(self, lines, index, _context):
        other = index + (-1 if self.direction == "UP" else 1)
        if not 0 <= other < len(lines):
            return None
        lines[index], lines[other] = lines[other], lines[index]
        return lines, other


class EASYTEXT_OT_lines_paste(_LineOperator):
    """Replace the lines with the text in the clipboard, a line each"""

    bl_idname = "easytext.lines_paste"
    bl_label = "Paste Lines"

    def change(self, _lines, _index, context):
        new = pasted(context.window_manager.clipboard)
        if not any(new):
            self.report({"WARNING"}, "The clipboard holds no text")
            return None
        self.done = f"{len(new)} lines"
        return new, 0


# ---------------------------------------------------------------------------------------------- the panel
def draw(layout, ob, mod) -> None:
    """The lines of a text, in place of its line fields."""
    count = len(read(mod))
    if len(ob.easytext_lines) != count or ob.easytext_line >= count:
        _late.add(ob.session_uid)
        if not bpy.app.timers.is_registered(_sync_late):
            bpy.app.timers.register(_sync_late, first_interval=0.0)
    row = layout.row()
    row.template_list("EASYTEXT_UL_lines", "", ob, "easytext_lines", ob, "easytext_line", rows=4, maxrows=8)
    col = row.column(align=True)
    col.operator(EASYTEXT_OT_line_add.bl_idname, text="", icon="ADD")
    col.operator(EASYTEXT_OT_line_remove.bl_idname, text="", icon="REMOVE")
    col.separator()
    col.operator(EASYTEXT_OT_lines_paste.bl_idname, text="", icon="PASTEDOWN")
    if count > 1:
        col.separator()
        col.operator(EASYTEXT_OT_line_move.bl_idname, text="", icon="TRIA_UP").direction = "UP"
        col.operator(EASYTEXT_OT_line_move.bl_idname, text="", icon="TRIA_DOWN").direction = "DOWN"
    if ob.easytext_line < len(ob.easytext_lines):
        layout.prop(ob.easytext_lines[ob.easytext_line], "text", text=f"Line {ob.easytext_line + 1}")
    if ob.session_uid in _refused:
        layout.label(text=TOO_LONG, icon="ERROR")


def custom(ob, mod) -> dict:
    """For the sidebar: {name of a line field: what to draw in its place, or None for nothing}. Empty for a text
    whose fields cannot be written; its fields are drawn as they are."""
    if not available(mod) or not hasattr(ob, "easytext_lines"):
        return {}
    first, *others = names(mod)
    return {first: lambda layout: draw(layout, ob, mod), **dict.fromkeys(others)}


CLASSES = (
    EASYTEXT_Line,
    EASYTEXT_UL_lines,
    EASYTEXT_OT_line_add,
    EASYTEXT_OT_line_remove,
    EASYTEXT_OT_line_move,
    EASYTEXT_OT_lines_paste,
)


def register_properties() -> None:
    bpy.types.Object.easytext_lines = CollectionProperty(type=EASYTEXT_Line, options={"HIDDEN"})
    bpy.types.Object.easytext_line = IntProperty(name="Selected Line", min=0, options={"HIDDEN"})


def unregister_properties() -> None:
    if bpy.app.timers.is_registered(_sync_late):
        bpy.app.timers.unregister(_sync_late)
    del bpy.types.Object.easytext_line
    del bpy.types.Object.easytext_lines
