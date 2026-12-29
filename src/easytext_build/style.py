"""Look of the control panel and of the material notes: one palette and the frame helper that uses it.

The palette is read from Blender's default theme instead of being invented, so the panel looks like a part of the
node editor: the theme's neutral greys for the surfaces and its selection blue as the only accent. The panel nodes
carry no custom colour; their headers get Blender's node-class colours through the ``color_tag`` of their groups.

    OUTER   #111111  the default frame colour (#0f0f0f at 80 %) on the node editor background (#1a1a1a)
    CARD    #242424  the theme's menu outline grey, one step below the node body (#303030)
    NOTE    #1f242c  the node editor background with 12 % of the selection blue (#4772b3): a recessed, tinted box

Frames cannot be thinner than 30 high or 100 wide, so there are no hairlines or accent bars: colour sits on
surfaces only.
"""

from __future__ import annotations

import bpy

OUTER_COLOR = (0.067, 0.067, 0.067)
CARD_COLOR = (0.141, 0.141, 0.141)
NOTE_COLOR = (0.123, 0.143, 0.174)

NOTE_TEXT_SIZE = 14  # frame text follows the label size
# Blender draws frame text from below the label line down to 30 above the bottom edge and clips the rest:
# a note with a label shows (height - 75) / 17 lines, one without a label (height - 58) / 17.


def caption(tree, name: str, text: str, size: tuple, location: tuple, *, parent=None, color=OUTER_COLOR):
    """One line of small print: a frame that shows only its label."""
    node = tree.nodes.new("NodeFrame")
    node.name = f"[{name}]"
    node.label = text
    node.label_size = NOTE_TEXT_SIZE
    node.shrink = False
    node.width, node.height = size
    node.use_custom_color = True
    node.color = color
    node.parent = parent
    node.location_absolute = location
    return node


def note(
    tree,
    name: str,
    text: str,
    size: tuple,
    location: tuple,
    *,
    parent=None,
    label: str = "",
    color=NOTE_COLOR,
    text_name: str | None = None,
):
    """A note box: a frame of fixed size with frame text as content and an optional label."""
    node = tree.nodes.new("NodeFrame")
    node.name = f"[{name}]"
    node.label = label
    node.label_size = NOTE_TEXT_SIZE
    node.shrink = False
    node.width, node.height = size
    node.use_custom_color = True
    node.color = color
    block = bpy.data.texts.new(text_name or f"{tree.name} – {name}")
    block.write(text)
    node.text = block
    node.parent = parent
    node.location_absolute = location
    return node
