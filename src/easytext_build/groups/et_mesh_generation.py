"""Mesh generation ("Mesh Generation" on the control panel): glyph curves -> clean, export-ready mesh.

Nine stages, left to right, each a frame with one sub-group node: Outline Clean, Solid, Bevel, Dense Caps (Fill
Mode Grid only, order 26), Text UV, Finish, Levels, Plate, Layers. The outline probe of the levels is joined last, so
the plate and the layers never see it. A level runs the same stages with the text's bevel and UV settings and its own
depth (order 22). The last node, Freeze, is a Bake node: the add-on bakes the finished still mesh there.
The inputs are organised in panels so the node itself reads like a settings panel."""

from .. import materials
from ..core import GroupBuilder, heading, subheading
from . import (
    et_bevel,
    et_dense_caps,
    et_finish,
    et_layers,
    et_levels,
    et_outline,
    et_plate,
    et_profile,
    et_solid,
    et_uv,
    glyph_cache,
)

NAME = ".ET Mesh Generation"
FREEZE = "Freeze"  # the Bake node; the add-on (freeze.py) finds it by this name
MESH_INPUTS = (
    "Resolution",
    "Simplify",
    "Fill Mode",
    "Fill Rule",
    "Grid Cells",
    "Depth",
    "Bevel",
    "Bevel Width",
    "Segments",
    "Profile",
    "Profile Type",
    "Profile Curve",
    "Smooth Angle",
    "Front Material",
    "Side Material",
    "Bevel Material",
    "UV",
    "Normalize to Text",
    "UV Scale",
    *et_plate.PLATE_INPUTS,
    *et_layers.LAYER_INPUTS,
    *et_levels.LEVEL_INPUTS,
)


def build():
    mats = materials.ensure_all()
    g = GroupBuilder(
        NAME,
        description="Glyph curves to a clean mesh: outline, extrusion, bevel, materials, export-ready UVs.",
        color_tag="GEOMETRY",
        default_width=320,
    )

    # ------------------------------------------------------------------ Interface (order defines identifiers)
    g.input("Curves", "geometry", description="Glyph outlines from Text Settings.")
    with g.panel(heading("Shape")):
        g.input("Depth", "float", 0.1, min=0.0, max=10.0, subtype="DISTANCE", description="Extrusion depth.")
        with g.panel(subheading("Bevel"), description="Rounded front and back edges."):
            g.input("Bevel", "bool", False, panel_toggle=True)
            g.input(
                "Bevel Width",
                "float",
                0.01,
                min=0.0,
                max=1.0,
                subtype="DISTANCE",
                description="Bevel width, at most half the depth.",
            )
            g.input("Segments", "int", 3, min=1, max=16, description="Bevel subdivisions.")
            g.input("Profile", "float", 0.5, min=0.0, max=1.0, subtype="FACTOR", description="Round: 0.5 = circular.")
            g.input("Profile Type", "menu", description=et_profile.TYPE_DESCRIPTION)
            g.input("Profile Curve", "object", description=et_profile.CURVE_DESCRIPTION)
        g.input(
            "Smooth Angle",
            "float",
            30.0,
            min=0.0,
            max=180.0,
            description="Edges above this angle (degrees) stay sharp.",
        )
    with g.panel(heading("Material")):
        g.input("Front Material", "material", mats["ET Front"], description="Also used for the back face.")
        g.input("Side Material", "material", mats["ET Side"])
        g.input("Bevel Material", "material", mats["ET Bevel"])
    with g.panel(heading("UV"), description="UV map 'UVMap': planar caps, sides and bevel along the outline."):
        g.input("UV", "bool", True, panel_toggle=True)
        g.input(
            "Normalize to Text",
            "bool",
            True,
            description="Scale the caps into 0..1; off = Blender units (tileable).",
        )
        g.input("UV Scale", "float", 1.0, min=0.0001, max=1000.0, description="Additional UV factor.")
    et_plate.declare_inputs(g, decorated=True)
    et_layers.declare_inputs(g, decorated=True)
    with g.panel(heading("Outline"), description="Quality of the glyph outlines.", default_closed=True):
        g.input("Resolution", "int", 12, min=1, max=64, description="Points per curve segment.")
        g.input(
            "Simplify",
            "float",
            0.5,
            min=0.0,
            max=10.0,
            description="Remove points whose direction changes less than this angle (degrees). 0 = off.",
        )
        g.input(
            "Fill Mode",
            "menu",
            description="Caps as n-gons, triangles or Grid: even small quads that deformers and displacement can bend.",
        )
        g.input("Fill Rule", "menu", description="Even-Odd or Non-Zero for overlapping outlines.")
        g.input("Grid Cells", "int", 48, min=2, max=200, description=et_solid.GRID_CELLS_DESCRIPTION)
    et_levels.declare_inputs(g, decorated=True)  # last: the identifiers of the inputs before it stay
    g.output("Mesh", "geometry")
    for name, value in (("Fill Mode", "N-gons"), ("Fill Rule", "Even-Odd"), ("Profile Type", "Round")):
        g.menu_default(name, value)

    # ------------------------------------------------------------------ Stages
    cached = None  # True where the chain builds every glyph once (glyph_cache)
    if glyph_cache.ENABLED:
        with g.frame("Glyph Cache"):
            gi = g.inputs("Curves", "Fill Mode", label="Glyph Cache")
            cache = glyph_cache.reduce(g, gi["Curves"])
            # Grid cuts every letter from one grid over the whole text, so no two letters are the same there.
            # A menu can be read in one place only (two Menu Switch nodes on one input are a conflict), so a
            # second node of .ET Solid reads it: asked for its output Grid alone, it computes nothing else.
            is_grid = g.group(et_solid.NAME, "Fill Mode of Solid", inputs={"Fill Mode": gi["Fill Mode"]})["Grid"]
            no_grid = g.boolean("NOT", is_grid, name="No Grid Fill")[0]
            cached = no_grid
            to_build = g.switch("GEOMETRY", cached, gi["Curves"], cache["Curves"], name="Letters to Build")[0]

    with g.frame("Outline"):
        gi = g.inputs("Curves", "Resolution", "Simplify", "Bevel", label="Outline")
        outline = g.group(
            et_outline.NAME,
            inputs={
                "Curves": gi["Curves"] if cached is None else to_build,
                "Resolution": gi["Resolution"],
                "Simplify": gi["Simplify"],
                "Bevel": gi["Bevel"],
            },
        )["Curves"]
        glyph_outline = outline  # as built, before it is put on every letter: the levels wait for it

    with g.frame("Solid"):
        gi = g.inputs(
            "Fill Mode", "Fill Rule", "Grid Cells", "Bevel", "Bevel Width", "Front Material", "Depth", label="Solid"
        )
        solid_node = g.group(
            et_solid.NAME,
            inputs={
                "Curves": outline,
                "Fill Mode": gi["Fill Mode"],
                "Fill Rule": gi["Fill Rule"],
                "Grid Cells": gi["Grid Cells"],
                "Bevel Width": g.switch("FLOAT", gi["Bevel"], 0.0, gi["Bevel Width"], name="Width if Bevel")[0],
                "Front Material": gi["Front Material"],
                "Depth": gi["Depth"],
            },
        )
        solid = solid_node["Mesh"]

    with g.frame("Bevel"):
        gi = g.inputs(
            "Bevel", "Bevel Width", "Segments", "Profile", "Profile Type", "Profile Curve", "Depth", label="Bevel"
        )
        bevel = g.group(
            et_bevel.NAME,
            inputs={
                "Mesh": solid,
                "Bevel": gi["Bevel"],
                "Width": gi["Bevel Width"],
                "Segments": gi["Segments"],
                "Profile": gi["Profile"],
                "Profile Type": gi["Profile Type"],
                "Profile Curve": gi["Profile Curve"],
                "Depth": gi["Depth"],
            },
        )

    with g.frame("Dense Caps"):
        gi = g.inputs("Front Material", label="Dense Caps")
        # Fill Mode Grid: the caps the bevel left become small quads; the other modes pass through
        capped = g.group(
            et_dense_caps.NAME,
            inputs={
                "Mesh": bevel["Mesh"],
                "Grid": solid_node["Grid"],
                "Cell Size": solid_node["Cell"],
                "Front Material": gi["Front Material"],
            },
        )["Mesh"]

    if cached is not None:
        with g.frame("Every Letter"):
            # the UV, the finish and everything behind them work on the whole text, as before
            def on_every_letter(built, domain: str, label: str):
                every = glyph_cache.expand(g, built, cache["Letters"], domain=domain, label=label)
                return g.switch("GEOMETRY", cached, built, every, name=f"{label} of Text")[0]

            capped = on_every_letter(capped, "FACE", "Mesh")
            solid = on_every_letter(solid, "FACE", "Reference")
            outline = on_every_letter(outline, "CURVE", "Outline")

    with g.frame("UV"):
        gi = g.inputs("UV", "Normalize to Text", "UV Scale", "Depth", label="UV")
        mesh = g.group(
            et_uv.NAME,
            inputs={
                "Mesh": capped,
                "Reference": solid,
                "UV": gi["UV"],
                "Depth": gi["Depth"],
                "Radius": bevel["Radius"],
                "Profile": bevel["Profile"],
                "Profile Length": bevel["Profile Length"],
                "Segments": bevel["Segments"],
                "Normalize to Text": gi["Normalize to Text"],
                "Scale": gi["UV Scale"],
            },
        )["Mesh"]

    with g.frame("Finish"):
        gi = g.inputs("Side Material", "Bevel Material", "Smooth Angle", label="Finish")
        final = g.group(
            et_finish.NAME,
            inputs={
                "Mesh": mesh,
                "Side Material": gi["Side Material"],
                "Bevel Material": gi["Bevel Material"],
                "Smooth Angle": gi["Smooth Angle"],
            },
        )["Mesh"]

    with g.frame("Levels"):
        names = (*et_levels.SHARED_INPUTS, *et_levels.LEVEL_INPUTS)
        gi = g.inputs(*names, label="Levels")
        # Order of work, not a value (docs/03 "Glyph cache"): the levels read their count first, and the count
        # waits for the outlines of the glyphs. So the outlines are cleaned before the first level starts, the
        # worker threads are awake when the levels and the text are handed out, and both run side by side.
        # Without it this thread takes a level and the text one after the other (measured: 200 against 130 ms).
        waited = g.node(
            "GeometryNodeAttributeDomainSize",
            "Glyph Outlines Built",
            props={"component": "CURVE"},
            inputs={"Geometry": glyph_outline},
        )["Spline Count"]
        count = g.int_math("ADD", gi[et_levels.COUNT], waited, name="Count + Outlines")[0]
        count = g.int_math("SUBTRACT", count, waited, name="Level Count after the Outlines")[0]
        levels = g.group(
            et_levels.NAME,
            inputs={"Mesh": final, "Outline": outline, **{name: gi[name] for name in names}, et_levels.COUNT: count},
        )
        final = levels["Mesh"]

    with g.frame("Plate"):
        gi = g.inputs(*et_plate.PLATE_INPUTS, label="Plate")
        final = g.group(et_plate.NAME, inputs={"Mesh": final, **{name: gi[name] for name in et_plate.PLATE_INPUTS}})[
            "Mesh"
        ]

    with g.frame("Layers"):
        gi = g.inputs(*et_layers.LAYER_INPUTS, label="Layers")
        final = g.group(et_layers.NAME, inputs={"Mesh": final, **{name: gi[name] for name in et_layers.LAYER_INPUTS}})[
            "Mesh"
        ]

    with g.frame("Probe"):
        # the probe rides along as an instance; .ET Animation sets it aside and hands it on untouched
        final = g.node("GeometryNodeJoinGeometry", "Mesh + Probe", inputs={"Geometry": [final, levels["Probe"]]})[0]

    with g.frame("Freeze"):
        # The end of the still build: behind it only .ET Animation reads the time. Not baked, the node hands the
        # mesh on; the add-on's "Freeze for Playback" bakes it, and then nothing before it is computed. It sits
        # here, not in ET Text Mesh, because this group is what both kinds of text share, and because every
        # version has to keep the nodes of the control panel (the update compares edited copies by them).
        freeze = g.node("GeometryNodeBake", FREEZE)
        freeze.node.bake_items.clear()
        freeze.node.bake_items.new("GEOMETRY", "Mesh")
        g.set_input(freeze, "Mesh", final)
        # A bake is made in the viewport, so it holds the probe; a render gets the mesh alone, as without a bake.
        mesh_only = g.node("GeometryNodeSeparateComponents", "Mesh without Probe", inputs={"Geometry": freeze["Mesh"]})
        final = g.switch(
            "GEOMETRY",
            g.node("GeometryNodeIsViewport", "Is Viewport")[0],
            mesh_only["Mesh"],
            freeze["Mesh"],
            name="Probe in Viewport",
        )[0]
    g.set_output("Mesh", final)
    return g.finish()
