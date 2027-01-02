"""Any number of lines for a text: one text box in the sidebar, kept in the four line fields of the node groups.

The groups join their line fields with line breaks and leave empty fields out (`.ET Lines Join`), and a field may
hold line breaks itself, so a text has as many lines as its fields hold (measured in 5.3.1 with 400 lines). The
first lines keep a field each, as before; the last field takes the rest. A field of a modifier takes any length.
A node socket of the control panel keeps 1023 bytes (`bNodeSocketValueString`), so there the lines are packed
from the first field on when they need the room, and a text that does not fit is not written.

The box is Blender's own multi-line text box (`UILayout.textbox`, 5.3): Shift Enter starts a line, Enter ends the
edit, a pasted text keeps its lines. Nothing is stored twice: the box reads and writes the fields."""

from __future__ import annotations

import bisect
import functools
import time

import bpy
from bpy.props import StringProperty

from . import assets, rigs

MODIFIER_FIELDS = ("Text", "Line 2", "Line 3", "Line 4")
PANEL_FIELDS = ("Line 1", "Line 2", "Line 3", "Line 4")
SOCKET_BYTES = 1023  # what the default value of a string socket keeps
TOO_LONG = "Too long for the control panel"  # it keeps four fields of 1023 bytes
SHOWN = 30.0  # seconds the panel says that a text did not fit

_refused: dict[int, float] = {}  # session id of a text whose last change did not fit: when


# ---------------------------------------------------------------------------------------------- the fields
def names(mod) -> tuple[str, ...]:
    """The names of the line fields of this kind of text, the first one first."""
    return PANEL_FIELDS if rigs.is_panel(mod.node_group) else MODIFIER_FIELDS


def _local(item) -> bool:
    """True for data of this file that is no override: what is written to it is saved."""
    return item.library is None and item.override_library is None


def _fields(mod) -> list[tuple] | None:
    """[(owner, property, room in bytes or None)] of the line fields in their order. None for a text without
    them, with one fed by a wire, with the fields on two nodes, or whose object or control panel is linked from
    another file or an override: Blender does not save what is written there."""
    if mod is None or not _local(mod.id_data):
        return None
    try:
        holders = [rigs.value_holder(mod, name) for name in names(mod)]
    except (KeyError, AttributeError):
        return None
    if not all(_local(owner.id_data) for owner, _prop in holders):
        return None
    if len({getattr(owner, "node", None) for owner, _prop in holders}) != 1:
        return None
    return [(owner, prop, SOCKET_BYTES if prop == "default_value" else None) for owner, prop in holders]


def available(mod) -> bool:
    return _fields(mod) is not None


def _split(text: str) -> list[str]:
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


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


def _fits(text: str, room: int | None) -> bool:
    return room is None or len(text.encode()) <= room


def _packed(text: str, rooms: list[int]) -> list[str] | None:
    """The text cut at line breaks into a piece per field, the first fields as full as they can be; None when no
    cutting fits. The groups put a line break between two fields, so a cut takes one away, and no piece may be
    empty: an empty field is left out."""
    data = text.encode()
    if len(data) > sum(rooms) + len(rooms) - 1:
        return None
    breaks = [at for at, byte in enumerate(data) if byte == 10]  # in UTF-8 a line break is this one byte only

    @functools.cache
    def cuts(start: int, field: int) -> tuple[int, ...] | None:
        """Where to cut the text from `start` on for the fields from `field` on."""
        if len(data) - start <= rooms[field]:
            return ()
        if field == len(rooms) - 1:
            return None
        first = bisect.bisect_right(breaks, start)  # a cut at `start` would leave an empty piece
        last = bisect.bisect_right(breaks, start + rooms[field])
        for at in reversed(breaks[first:last]):
            if at < len(data) - 1 and (rest := cuts(at + 1, field + 1)) is not None:
                return (at, *rest)
        return None

    found = cuts(0, 0)
    if found is None:
        return None
    starts = [0, *(at + 1 for at in found)]
    pieces = [data[start:end].decode() for start, end in zip(starts, [*found, len(data)], strict=True)]
    return pieces + [""] * (len(rooms) - len(pieces))


def _placed(lines: list[str], rooms: list[int | None]) -> list[str] | None:
    """What each field gets: a line each and the rest in the last field; packed from the first field on where
    that does not fit; None where the text does not fit at all."""
    chunks = _chunks(lines)
    last = len(rooms) - 1
    plain = chunks[:last] + ["\n".join(chunks[last:])]
    plain += [""] * (len(rooms) - len(plain))
    if all(map(_fits, plain, rooms)):
        return plain
    return _packed("\n".join(lines), rooms)


def write(mod, lines: list[str]) -> bool:
    """Set the lines of a text. False, with nothing changed, for a text without line fields or when the lines do
    not fit into a control panel."""
    fields = _fields(mod)
    if fields is None:
        return False
    ob = mod.id_data
    placed = _placed(_split("\n".join(lines)), [room for _owner, _prop, room in fields])
    if placed is None:
        _refused[ob.session_uid] = time.monotonic()
        return False
    _refused.pop(ob.session_uid, None)
    for (owner, prop, _room), text in zip(fields, placed, strict=True):
        if getattr(owner, prop) != text:
            setattr(owner, prop, text)
    ob.update_tag()
    return True


# ---------------------------------------------------------------------------------------------- the text box
def _get(ob) -> str:
    return "\n".join(read(assets.text_modifier(ob)))


def _set(ob, value: str) -> None:
    write(assets.text_modifier(ob), _split(value))


def draw(layout, ob) -> None:
    """The lines of a text in one box, in place of its line fields."""
    layout.textbox(ob, "easytext_text", text="", initial_visible_lines=4, placeholder="Text")
    if time.monotonic() - _refused.get(ob.session_uid, -SHOWN) < SHOWN:
        layout.label(text=TOO_LONG, icon="ERROR")


def custom(ob, mod) -> tuple[dict, bpy.types.Node | None]:
    """For the sidebar: {name of a line field: what to draw in its place, or None for nothing}, and the node of
    a control panel that holds these fields. Empty for a text whose fields cannot be written: they are drawn
    as they are."""
    fields = _fields(mod)
    if fields is None or not hasattr(ob, "easytext_text"):
        return {}, None
    first, *others = names(mod)
    return {first: lambda layout: draw(layout, ob), **dict.fromkeys(others)}, getattr(fields[0][0], "node", None)


def register_properties() -> None:
    bpy.types.Object.easytext_text = StringProperty(
        name="Text",
        description="The lines of the text. Shift Enter starts a new line, Enter ends the edit",
        get=_get,
        set=_set,
    )


def unregister_properties() -> None:
    del bpy.types.Object.easytext_text
