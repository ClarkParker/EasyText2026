# Node layout rules

How the generated node groups are laid out so they stay readable and pleasant in the node editor.
Sources: Blender 5.2 manual, the bundled Essentials node groups (measured), Node Arrange / nodebpy layout,
community practice. See the research notes in the commit history for details.

## Conventions taken from Blender's own assets (5.2 Essentials)

1. Data flows left to right; one Group Output in the last column.
2. Group Input copies sit next to their consumers, one per stage, unused sockets hidden, width 140.
   They are the only custom-coloured nodes: input colour (0.510, 0.208, 0.298), the theme's Input class.
3. Frames per stage, 10–25 nodes each, nested at most two deep, `shrink` on, label size 20, no custom colour.
   Labels are short Title Case stage names ("Transfer Attributes", "Band V"); explanations go into a frame text.
4. Reroutes are bus lines, not decoration: only where a link would cut across other nodes; the first reroute of a
   bus carries the data name as label ("Radius", "Mesh").
5. Only trivial math and logic nodes are collapsed (Math, Vector Math, Compare, Boolean Math); their width fits the text.
   Nodes a user may tweak stay open.
6. Node labels are rare and intentional: constants and intent ("Half Depth", "Is Straight"). Built-in titles otherwise.
7. Utility groups start with "." so they stay out of menus; user-facing names are Title Case without abbreviations.
8. Group appearance is set on the group: `color_tag` by role (GEOMETRY transforms geometry, INPUT provides fields or
   constants, ATTRIBUTE stores or captures attributes, CONVERTER is math utility), a description, and a default node width.
9. Group sockets live in panels; advanced panels default to closed; a panel toggle only where a boolean truly gates the panel.
10. No viewer nodes, no muted nodes, no unused nodes in shipped groups.

## Layout algorithm

The builder lays out every group headless (Blender has not drawn the nodes, so sizes are estimated from the rows a node
draws). The pipeline follows Node Arrange, the add-on the Geometry Nodes team intends to port into Blender:

1. Columns by longest path from the group inputs; sources are pulled next to their consumers.
2. Long links get reroute stations only at bend points (one after the source, one before the target).
3. Order within a column: the geometry trunk first, then by the barycentre of the predecessors.
4. Vertical placement keeps the primary link of every node horizontal (socket to socket), the rest stacks below.
5. Frames are stages: a frame comes after the frames that feed it; independent frames stack vertically.
6. Positions snap to the 20 px node grid.

Theme-level looks (noodle curving, wire colours, dashed field links) are not stored in the asset and are left alone.

## Control panel (Easy Text)

The node-editor front end follows the v2.1 GUI (see `docs/01-analysis-v2.1.md`) and uses what Blender 5.2 draws
itself: frames, group nodes with their input widgets, reroutes and wires.

1. The group nodes are the panels. Every control is an input of one of four nodes, shown as a widget on the node
   (text field, slider, dropdown, checkbox, font and material picker). No value nodes, no wire per control.
2. Reading order is the user's order: `1. Text Input` (four line fields), `2. Font Settings` (font, alignment,
   spacing, text box), `3. Mesh Settings` (shape with bevel, material, UV; outline closed), `4. Animation`
   (animate switch with timing, move, rotate, scale; reveal, bounce and output closed), `Result`.
   Panels inside a node are ordered the same way: what is touched most comes first, advanced panels start closed.
   The pipeline stays inside the nodes; Tab shows it.
3. Headings in the ASCII style of v2.1: panel and frame titles read `-=| Name |=-`, nested panels `-- Name --`
   (`core.heading`, `core.subheading`). In 5.2 they are real panels: collapsible, nested, with a switch in the
   header where a boolean gates the panel (Bevel, UV).
4. The steps are cards: frames of fixed size on one grid, in four columns that share one top and one bottom edge.
   Short steps are stacked so the block stays compact: Text Input above Font Settings, Mesh Settings with the
   Export note at its bottom, Animation alone (its node sets the height), Result above the Tips. The grid is
   computed from the node heights Blender 5.2 draws (`et_easy_text.py`). A card grows with its node when a
   folded panel is opened, so no card sits under a node that has folded panels; the Export note is a frame, which
   the Mesh Generation node covers when Plate and Outline are both open.
5. Four wires, each with one labelled reroute as a marker (`text`, `glyphs`, `mesh`, `final`). Between stacked
   cards the wires run at right angles through reroutes: Blender draws a link between two points on one
   horizontal or one vertical line straight, so the route reads as a bus. The text wire leaves Text Lines, runs
   back between the two cards and enters Text Settings from the left; the glyph wire rises in the free strip
   between the first two columns.
6. Colours come from Blender's default theme, not from an own palette (`style.py`): outer frame #111111 (the
   default frame colour on the editor background), cards #242424, note boxes #1f242c (the editor background with
   12 % of the selection blue). The panel nodes have no custom colour; their headers show Blender's node-class
   colours through the `color_tag` of their groups (Text Lines: Input, Text Settings: Converter, Mesh Generation:
   Geometry, Animation: Vector). Frames cannot be thinner than 30 or narrower than 100, so there are no rules or
   accent bars.
7. Notes are fixed-size frames with frame text, text size 14. Blender clips frame text 30 above the bottom edge:
   a tip has two lines of at most 40 characters and room for a third. The small print under the last column is a
   frame that shows only its label.
8. Panel nodes hide what a user does not need: the data-block selector (`show_options` off), unlinked outputs
   meant for builders (Character Count), the "Named Attributes" overlay. Nothing is selected when the file opens,
   the sidebar is off, the view is framed on the panel. The bevel is on by default because that is the look people
   want first.
9. `ET Text Mesh` is the same nodes with Group Input copies instead of widgets, so both trees are always
   wired identically; its interface keeps plain panel names for the properties editor.

## Materials

The four default materials (`materials.py`) have a small shader tree each: Principled BSDF and Material Output in
a frame that carries the material's name, and a note that says what the material is for, where to change it and
where the text is edited. A text object gets the materials as slots (demo scene and the add-on's Create Text), so
the Shader Editor shows them; the slots do not feed the mesh, the node tree assigns the materials.
