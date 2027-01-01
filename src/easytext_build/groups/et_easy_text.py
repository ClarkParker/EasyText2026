"""Easy Text: the control panel in the node editor.

Built from the user's point of view, in reading order: 1. type the text, 2. choose font and size, 3. shape the
mesh, 4. animate, then the result. The group nodes themselves are the panels: every control is an input widget on
one of four nodes, grouped by what the user does, not by how the mesh is computed.

Layout: one outer frame with the title, inside it four columns of cards (frames) that share one top and one
bottom edge. Short steps are stacked, so the block stays compact:

    1. Text Input      3. Mesh Settings    4. Animation    Result
    2. Font Settings      (export note)                    Tips

A card grows with its node when a folded panel is opened, so nothing may sit in the way: the room under
Mesh Generation is for Plate, Layers and Outline, and the export note at the bottom of that card is a frame, which a
node covers instead of colliding with it.

Style elements, all drawn by Blender 5.2 itself (frames, nodes, reroutes, wires):
  - cards of fixed size on one grid; the notes (tips, export) are boxes nested in the cards,
  - panel nodes without custom colour: their headers show Blender's node-class colours (``color_tag``),
  - wires between stacked cards run at right angles through reroutes; a link between two points on one
    horizontal or one vertical line is drawn straight, so the route reads as a bus and crosses nothing,
  - one labelled reroute per wire as a marker (text, glyphs, mesh, final).

Colours come from Blender's default theme, see ``style.py``.

Use ET Text Mesh as the modifier instead when you prefer the properties editor: same nodes, inputs as panels."""

from __future__ import annotations

from .. import catalog, materials, style
from ..core import GroupBuilder, NodeRef, builtin_font, group_socket, heading
from . import et_animation, et_layers, et_lines_join, et_mesh_generation, et_text_source

NAME = "Easy Text"
TITLE = "Easy Text Geometry Node 3"

# ---- grid --------------------------------------------------------------------------------------------------
NODE_W = 300.0  # Text Lines and Text Settings; text fields and sliders need the room
WIDE_W = 320.0  # the nodes with nested panels, and the notes column
PAD = 40.0  # card padding left and right of its content
CHANNEL = 80.0  # free strip between two columns; the glyph wire rises in it
X = (0.0, 460.0, 940.0, 1420.0)  # left edge of the content of each column
W = (NODE_W, WIDE_W, WIDE_W, WIDE_W)

HEAD = 64.0  # card edge above its content: room for the card title
FOOT = 30.0  # card edge below its content
STACK = 30.0  # gap between two stacked cards; the text wire runs in it

# Node heights as Blender 5.2 draws them at 100 % (measured in a window); the grid is computed from them.
H_TEXT, H_FONT, H_MESH, H_ANIM, H_OUT, H_JOIN = 135.0, 344.0, 455.0, 882.0, 72.0, 100.0
SOCKET_OUT = 35.0  # first output row below the node top
SOCKET_IN = 57.0  # first input row below the node top, on a node that has one output row

TOP = HEAD  # top edge of the first card of every column
RESULT_BOTTOM = -(H_JOIN + STACK + H_OUT + FOOT)  # the Result card: the join of mesh and outline export, the output
OBJECT_MESH_TOP = -(H_MESH + 40.0)  # the Group Input (the object's mesh) under Mesh Generation, above the export note
BOTTOM = -(H_ANIM + FOOT)  # bottom edge of the last card of every column: the Animation node sets the height
BUS = BOTTOM - 60.0  # y of the outline-export wire under the cards (the footer ends 50 below BOTTOM)
FONT_TOP = -(H_TEXT + FOOT) - STACK - HEAD  # top of the Text Settings node, in the card under Text Input
TEXT_BUS = -(H_TEXT + FOOT) - STACK / 2  # y of the text wire between the two stacked cards
TIP_GAP = 4.0
TIP_HEAD = 46.0  # the tips start closer to the card title than a node does: every box needs 126 for three lines

# Two lines per tip, at most 40 characters each: a box is 320 wide and has room for three lines. Where a line
# wraps depends on the zoom of the editor, so the third line is the reserve for one that does.
TIPS = (
    ("1. Text Input", "Four lines; empty lines are skipped.\nNew line = new row of text."),
    ("2. Font Settings", "Size is in metres.\nText Box: Box Width > 0 wraps lines."),
    ("3. Mesh Settings", "Bevel Width: at most half the Depth.\nUV: planar caps, seamless side band."),
    ("4. Animation", "Start pose: Offset, Rotation, Scale.\nStart, Duration, Stagger are in frames."),
)
EXPORT = "Apply the modifier on the modifier tab.\nThe mesh keeps UVMap and materials."
EXPORT_H = 128.0  # label, two lines and the reserve for a third
FOOTER = "Easy Text 2026  ·  Blender 5.3  ·  GPL-3.0-or-later"
FOOTER_SIZE = (WIDE_W + 2 * PAD, 30.0)


def _card(g: GroupBuilder, column: int, title: str, top: float, bottom: float):
    """One card: a frame of fixed size. Cards of a column share its width, columns share top and bottom."""
    return g.frame(
        heading(title),
        color=style.CARD_COLOR,
        size=(W[column] + 2 * PAD, top - bottom),
        location=(X[column] - PAD, top),
    )


def _panel_node(g: GroupBuilder, module, name: str, width: float, inputs: dict | None = None) -> NodeRef:
    ref = g.group(module.NAME, name, inputs=inputs)
    ref.node.width = width
    ref.node.show_options = False  # no data-block selector on a panel node
    return ref


def _route(g: GroupBuilder, source, points: tuple, *, label: str, label_at: int):
    """A wire through reroutes at the given points; one of them carries the label. Returns the last output.

    Blender repeats a reroute's label, dimmed, on the unlabelled reroutes after it. On a corner that copy sits on
    the wire, so the reroute right after the labelled one gets a blank label, which the rest then repeat."""
    for index, (x, y) in enumerate(points):
        text = label if index == label_at else " " if index == label_at + 1 else ""
        rr = g.node("NodeReroute", label if index == label_at else f"{label} {index + 1}", label=text)
        g.set_input(rr, 0, source)
        g.place(rr, x, y)
        source = rr[0]
    return source


def build():
    mats = materials.ensure_all()
    g = GroupBuilder(
        NAME,
        description="Easy Text control panel: four settings nodes with all controls, laid out as cards.",
        is_modifier=True,
        catalog=catalog.ROOT,
        color_tag="GEOMETRY",
        default_width=int(NODE_W),
        compact=False,
        arrange=False,
    )
    g.input(
        "Geometry",
        "geometry",
        description="The object's own mesh: the outlines of the levels, baked by the add-on; empty otherwise.",
    )
    g.output("Geometry", "geometry")

    with g.frame(TITLE, label_size=32, color=style.OUTER_COLOR) as outer:
        # ---------------------------------------------------------- 1. text
        with _card(g, 0, "1. Text Input", TOP, -(H_TEXT + FOOT)):
            lines = _panel_node(g, et_lines_join, "Text Lines", NODE_W)
            lines.node.inputs["Line 1"].default_value = "Easy Text"
            lines.node.inputs["Line 2"].default_value = "Geometry Node 3"

        # the text wire: out to the right, down, back under the card, down the left side into Text Settings
        right, left = X[0] + NODE_W + PAD / 2, X[0] - PAD / 2
        text_wire = _route(
            g,
            lines["String"],
            (
                (right, -SOCKET_OUT),
                (right, TEXT_BUS),
                (X[0] + NODE_W / 2, TEXT_BUS),
                (left, TEXT_BUS),
                (left, FONT_TOP - SOCKET_IN),
            ),
            label="text",
            label_at=2,  # the middle of the run between the two cards
        )

        # ---------------------------------------------------------- 2. font
        with _card(g, 0, "2. Font Settings", FONT_TOP + HEAD, BOTTOM):
            text = _panel_node(g, et_text_source, "Text Settings", NODE_W, {"Text": text_wire})
            text.node.inputs["Font"].default_value = builtin_font()
            text.node.outputs["Character Count"].hide = True  # information for builders, not for the panel
            for name, value in (
                ("Align X", "Center"),
                ("Align Y", "Middle"),
                ("Pivot", "Midpoint"),
                ("Overflow", "Overflow"),
            ):
                text.node.inputs[name].default_value = value

        # the glyph wire: out of the lower card, up the channel between the columns, into Mesh Generation
        riser = X[0] + NODE_W + PAD + CHANNEL / 2
        glyph_wire = _route(
            g,
            text["Curves"],
            ((riser, FONT_TOP - SOCKET_OUT), (riser, -SOCKET_IN)),
            label="glyphs",
            label_at=1,
        )

        # ---------------------------------------------------------- 3. mesh
        with _card(g, 1, "3. Mesh Settings", TOP, BOTTOM) as card:
            # the export note sits at the bottom; the room above it is for the folded Plate, Layers and Outline panels
            box = (X[1], BOTTOM + FOOT + EXPORT_H)
            style.note(g.tree, "Export Note", EXPORT, (WIDE_W, EXPORT_H), box, parent=card, label="Export")
            mesh = _panel_node(g, et_mesh_generation, "Mesh Generation", WIDE_W, {"Curves": glyph_wire})
            group_socket(mesh.node, "Bevel").default_value = True  # the good-looking default
            # the object's own mesh (the baked level outlines) comes in under the settings node
            object_mesh = NodeRef(g.group_in)
            g.group_in.parent = card
            g.group_in.label = "Object Mesh (levels)"
            g.group_in.width = WIDE_W
            g.set_input(mesh, "Geometry", object_mesh["Geometry"])
            for name, value in (
                ("Fill Mode", "N-gons"),
                ("Fill Rule", "Even-Odd"),
                ("Profile Type", "Round"),
                *et_layers.MENU_DEFAULTS,
            ):
                mesh.node.inputs[name].default_value = value
            for name, mat in (
                ("Front Material", "ET Front"),
                ("Side Material", "ET Side"),
                ("Bevel Material", "ET Bevel"),
                ("Plate Material", "ET Plate"),
            ):
                mesh.node.inputs[name].default_value = mats[mat]

        # ---------------------------------------------------------- 4. animation
        mesh_wire = _route(
            g,
            mesh["Mesh"],
            ((X[1] + WIDE_W + PAD + CHANNEL / 2, -(SOCKET_OUT + SOCKET_IN) / 2),),
            label="mesh",
            label_at=0,
        )
        with _card(g, 2, "4. Animation", TOP, BOTTOM):
            anim = _panel_node(g, et_animation, "Animation", WIDE_W, {"Mesh": mesh_wire})
            for name, value in et_animation.MENU_DEFAULTS:
                anim.node.inputs[name].default_value = value

        # ---------------------------------------------------------- result
        final_wire = _route(
            g, anim["Mesh"], ((X[2] + WIDE_W + PAD + CHANNEL / 2, -SOCKET_OUT),), label="final", label_at=0
        )
        # the outline export (invisible instances for the level bake) runs under the cards into the result,
        # after the animation, so it stays in rest position
        left_channel = X[1] + WIDE_W + PAD + CHANNEL / 2 - 24.0
        right_channel = X[2] + WIDE_W + PAD + CHANNEL / 2 - 24.0
        export_wire = _route(
            g,
            mesh["Outline Export"],
            (
                (left_channel, -(SOCKET_OUT + 22.0)),
                (left_channel, BUS),
                (right_channel, BUS),
                (right_channel, -(SOCKET_IN + 12.0)),
            ),
            label="outline",
            label_at=1,
        )
        with _card(g, 3, "Result", TOP, RESULT_BOTTOM) as card:
            result = g.node(
                "GeometryNodeJoinGeometry", "Result", inputs={"Geometry": [final_wire, export_wire]}, width=WIDE_W
            )
            g.group_out.parent = card
            g.group_out.label = "Easy Text Mesh"
            g.group_out.width = WIDE_W
        g.set_output("Geometry", result[0])

        # ---------------------------------------------------------- tips: one box per step, in one card
        tips_top = RESULT_BOTTOM - STACK
        with _card(g, 3, "Tips", tips_top, BOTTOM) as card:
            first = tips_top - TIP_HEAD
            height = (first - (BOTTOM + FOOT) - TIP_GAP * (len(TIPS) - 1)) / len(TIPS)
            for index, (label, tip) in enumerate(TIPS):
                top = first - index * (height + TIP_GAP)
                style.note(g.tree, f"Tip {index + 1}", tip, (WIDE_W, height), (X[3], top), parent=card, label=label)

        # ---------------------------------------------------------- footer: small print under the last column
        style.caption(g.tree, "Footer", FOOTER, FOOTER_SIZE, (X[3] - PAD, BOTTOM - 10.0), parent=outer)

    # ---------------------------------------------------------------- positions: node tops on the grid
    g.place(lines, X[0], 0.0)
    g.place(text, X[0], FONT_TOP)
    g.place(mesh, X[1], 0.0)
    g.place(object_mesh, X[1], OBJECT_MESH_TOP)
    g.place(anim, X[2], 0.0)
    g.place(result, X[3], 0.0)
    g.place(NodeRef(g.group_out), X[3], -(H_JOIN + STACK))
    return g.finish()
