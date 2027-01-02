"""The glyph cache: the mesh chain builds every different glyph of a text once, each on its own.

A text repeats its glyphs: the 132 letters of a credits block are 22 different ones. `reduce` keeps, of the
realized curves of a text, the first letter of every different glyph and sets the kept letters apart on a grid
of free cells, so that none is built next to another; it also makes the letter table: one point per letter
that is there, placed at the way from the cell of its glyph to the letter. The chain (.ET Outline Clean to
.ET Dense Caps) then builds the kept letters only, and `expand` puts their result on every letter: split by
letter, one instance per point of the table, realized. The numbers and the pivot of each letter come from the
table.

A letter is therefore the same wherever it stands. Before the cache the chain built the letters where they
stood, and where two of them overlapped (tight spacing, script fonts) the wall of the neighbour narrowed the
bevel of a letter; that is gone. Letters that do not overlap are built as before.

.ET Levels does the same with the baked outlines of every level, whose glyph numbers the add-on's bake writes.

Measured in Blender 5.3.1 (docs/03-development.md, "Glyph cache"): Instance Reference gives the same index for
the same glyph. Split to Instances gives its instances in no order of the Group ID (22 letters came as 0, 1, 2,
3, 4, 5, 89, 9, ...), so they are sorted by it. On Realize an attribute of the instances lands on the point
domain of a mesh and on the curve domain of curves, and the geometry's own attribute of the same name wins, so
the kept letter's numbers are removed from it first.
"""

import os

from ..core import GroupBuilder

GLYPH = "et_glyph"  # on the instances of String to Curves and the realized curves: the same glyph, the same number
RANK = "et_glyph_rank"  # on the letter table only: which instance of the split a letter takes
# A build without the cache, for comparisons: EASYTEXT_GLYPH_CACHE=0 python -m easytext_build.build
ENABLED = os.environ.get("EASYTEXT_GLYPH_CACHE", "1") != "0"
COLUMNS = 8  # cells per row of the grid the kept letters are built on
SPREAD = 1.5  # cell size in units of the largest glyph, measured around the pivot
LETTER_ATTRIBUTES = ("et_char_index", "et_word_index", "et_line_index", "et_letter_index", "et_pivot")


def reduce(g: GroupBuilder, curves, *, label: str = "") -> dict:
    """The kept letters, each in a cell of its own ("Curves"), and the letter table ("Letters").

    `curves` carry LETTER_ATTRIBUTES and GLYPH, their letters in rising order of et_char_index. `label` goes
    before the names of the nodes, for a group that holds more than one cache."""

    def n(name: str) -> str:
        return f"{label} {name}" if label else name

    char = g.named("et_char_index", "INT", name=n("Letter"))["Attribute"]
    glyph = g.named(GLYPH, "INT", name=n("Glyph"))["Attribute"]
    pivot = g.named("et_pivot", "FLOAT_VECTOR", name=n("Pivot"))["Attribute"]

    def running(name: str, value, group=None, data_type: str = "INT"):
        inputs = {"Value": value}
        if group is not None:
            inputs["Group Index"] = group
        return g.node(
            "GeometryNodeAccumulateField", n(name), props={"data_type": data_type, "domain": "POINT"}, inputs=inputs
        )

    # Realize keeps the letters in character order, so the first point of a glyph belongs to its first letter.
    first_of_glyph = g.compare(
        "EQUAL", running("Points of Glyph Before", 1, glyph)["Trailing"], 0, data_type="INT", name=n("First of Glyph")
    )[0]
    first_of_letter = g.compare(
        "EQUAL", running("Points of Letter Before", 1, char)["Trailing"], 0, data_type="INT", name=n("First of Letter")
    )[0]
    kept = running("Kept Letter", g.switch("INT", first_of_glyph, 0, char, name=n("Letter if First"))[0], glyph)[
        "Total"
    ]
    is_kept = g.compare("EQUAL", char, kept, data_type="INT", name=n("Is Kept Letter"))[0]
    kept_pivot = running(
        "Pivot of Kept Letter",
        g.switch("VECTOR", first_of_glyph, (0.0, 0.0, 0.0), pivot, name=n("Pivot if First"))[0],
        glyph,
        "FLOAT_VECTOR",
    )["Total"]
    # Split to Instances gives the kept letters in no order; sorted by letter, a kept letter is found by its
    # rank among them (see expand)
    counted = g.switch(
        "INT", g.boolean("AND", first_of_letter, is_kept, name=n("Kept Letter Starts"))[0], 0, 1, name=n("Count Kept")
    )[0]
    kept_before = running("Kept Letters Before", counted)["Trailing"]
    rank = running("Rank", g.switch("INT", first_of_glyph, 0, kept_before, name=n("Rank if First"))[0], glyph)["Total"]

    # A cell for every kept letter. All letters laid on their pivots show how far a glyph reaches around its
    # pivot; cells of one and a half times that keep the letters apart (the pivot of a glyph is the same in
    # every letter of it: node_geo_string_to_curves.cc, v5.3.1, create_curve_instances keeps it per character).
    position = g.node("GeometryNodeInputPosition", n("Position"))[0]
    on_pivots = g.node(
        "GeometryNodeSetPosition",
        n("Letters on their Pivots"),
        inputs={"Geometry": curves, "Position": g.vmath("SUBTRACT", position, pivot, name=n("Around Pivot"))[0]},
    )[0]
    reach = g.node("GeometryNodeBoundBox", n("Glyph Reach"), inputs={"Geometry": on_pivots})
    size = g.separate_xyz(g.vmath("SUBTRACT", reach["Max"], reach["Min"], name=n("Reach Size"))[0], name=n("Reach XY"))
    cell = g.math(
        "MULTIPLY", g.math("MAXIMUM", size["X"], size["Y"], name=n("Largest Glyph"))[0], SPREAD, name=n("Cell")
    )[0]
    column = g.int_math("FLOORED_MODULO", rank, COLUMNS, name=n("Column"))[0]
    row = g.int_math("DIVIDE_FLOOR", rank, COLUMNS, name=n("Row"))[0]
    cell_of_glyph = g.combine_xyz(
        g.math("MULTIPLY", column, cell, name=n("Cell X"))[0],
        g.math("MULTIPLY", g.math("MULTIPLY", row, cell, name=n("Row × Cell"))[0], -1.0, name=n("Cell Y"))[0],
        0.0,
        name=n("Cell of Glyph"),
    )[0]
    in_cell = g.vmath("ADD", g.vmath("SUBTRACT", position, kept_pivot, name=n("Around Kept Pivot"))[0], cell_of_glyph)[
        0
    ]
    way = g.vmath("SUBTRACT", pivot, cell_of_glyph, name=n("Way from Cell"))[0]

    ranked = g.store(curves, RANK, rank, domain="POINT", data_type="INT", name=n("Store Rank"))[0]
    placed = g.node("GeometryNodeSetPosition", n("Ways"), inputs={"Geometry": ranked, "Position": way})[0]
    firsts = g.node(
        "GeometryNodeSeparateGeometry",
        n("First Points"),
        props={"domain": "POINT"},
        inputs={"Geometry": placed, "Selection": first_of_letter},
    )["Selection"]
    table = g.node(
        "GeometryNodeCurveToPoints", n("Letter Table"), props={"mode": "EVALUATED"}, inputs={"Curve": firsts}
    )["Points"]
    table = g.node("GeometryNodeRemoveAttribute", n("Table without Glyph"), inputs={"Geometry": table, "Name": GLYPH})[
        0
    ]
    kept_curves = g.node(
        "GeometryNodeSeparateGeometry",
        n("Kept Letters"),
        props={"domain": "CURVE"},
        inputs={"Geometry": curves, "Selection": is_kept},
    )["Selection"]
    kept_curves = g.node(
        "GeometryNodeSetPosition", n("Kept Letters in Cells"), inputs={"Geometry": kept_curves, "Position": in_cell}
    )[0]
    return {"Curves": kept_curves, "Letters": table}


def expand(g: GroupBuilder, geometry, letters, *, domain: str, label: str):
    """What the chain built of the kept letters, on every letter of the table. `domain`: FACE or CURVE."""
    letter = g.named("et_char_index", "INT", name=f"{label}: Letter")["Attribute"]
    by_letter = g.node(
        "GeometryNodeSplitToInstances",
        f"{label} by Letter",
        props={"domain": domain},
        inputs={"Geometry": geometry, "Group ID": letter},
    )
    # the rank of the table counts the kept letters in character order: the instances in that order
    split = g.node(
        "GeometryNodeSortElements",
        f"{label} in Letter Order",
        props={"domain": "INSTANCE"},
        inputs={"Geometry": by_letter["Instances"], "Sort Weight": by_letter["Group ID"]},
    )[0]
    for name in LETTER_ATTRIBUTES:
        split = g.node(
            "GeometryNodeRemoveAttribute", f"{label} without {name}", inputs={"Geometry": split, "Name": name}
        )[0]
    placed = g.node(
        "GeometryNodeInstanceOnPoints",
        f"{label} on Letters",
        inputs={
            "Points": letters,
            "Instance": split,
            "Pick Instance": True,
            "Instance Index": g.named(RANK, "INT", name=f"{label}: Rank")["Attribute"],
        },
    )["Instances"]
    realized = g.node("GeometryNodeRealizeInstances", f"{label} Realized", inputs={"Geometry": placed})[0]
    return g.node("GeometryNodeRemoveAttribute", f"{label} without Rank", inputs={"Geometry": realized, "Name": RANK})[
        0
    ]
