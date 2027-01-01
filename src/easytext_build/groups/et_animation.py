"""Animation ("Animation" on the control panel): per-letter, per-word or per-line animation of the finished mesh.

The engine (concept §3d, ideas 1 to 5): every element gets a rank from Order (who goes when), a delay from the
Stagger mode, and so a local progress from the scene frame. One easing family with a direction (In, Out, In-Out)
turns the progress into a time weight. A range selector (the six Lottie shapes) and a spatial falloff (from an
object: linear, sphere, box, noise) give a per-element weight; the two are combined and multiplied with the time
weight. The element then travels between its start state (Offset, Rotation, Scale) and its place:
`value = start offset × weight`. Direction "In and Out" plays the same motion as entrance and, from Out Start,
reversed as exit. Bounce adds a continuous wobble. The stage is the last one, so it also removes the et_* helper
attributes.

Works on the mesh with the attributes from .ET Text Source: et_char_index, et_word_index, et_line_index and
et_pivot (the typographic pivot of each glyph), carried through .ET Solid.

Sources (Blender v5.2.0, see docs/03): Menu Switch (one per group menu socket), Float Curve `ShaderNodeFloatCurve`
with `mapping.curves[0].points`, Object Info `transform_space`, Transform Direction, Noise Texture 4D, Map Range
with `interpolation_type` SMOOTHSTEP and `clamp`. The easing and the falloff are the library groups `.ET Ease`
and `.ET Falloff` (order 28).
"""

import math

from ..core import GroupBuilder, heading, subheading
from . import et_ease, et_falloff, et_range_shape

NAME = ".ET Animation"
# Attributes of the mesh build that leave with the text's output unless Keep Helper Attributes holds them; the
# letter data (et_char_index, et_letter_index, et_word_index, et_line_index, et_pivot, et_face_group, et_weight,
# et_color, et_layer) stays for the modifiers after the text (ET Effect) and the user's own nodes.
HELPER_ATTRIBUTES = ("et_u", "et_loop_len", "et_bevel_limit")
ANIMATION_INPUTS = (
    "Animate",
    "Start",
    "Duration",
    "Stagger",
    "Stagger Mode",
    "Order",
    "Basis",
    "Seed",
    "Origin",
    "Easing",
    "Ease Direction",
    "Spring Bounce",
    "Steps",
    "Direction",
    "Loop",
    "Out Start",
    "Out Length",
    "Offset",
    "Rotation",
    "Center",
    "Scale",
    "Selector",
    "Range Start",
    "Range End",
    "Range Offset",
    "Shape",
    "Amount",
    "Falloff",
    "Radius",
    "Feather",
    "Combine",
    "Hide Before Start",
    "Bounce",
    "Bounce Strength",
    "Bounce Speed",
    "Bounce Phase",
)
MENU_DEFAULTS = (
    ("Stagger Mode", "Frames per Element"),
    ("Order", "Left to Right"),
    ("Basis", "Letters"),
    ("Easing", "Quad"),
    ("Ease Direction", "Out"),
    ("Direction", "In"),
    ("Loop", "Once"),
    ("Center", "Letter"),
    ("Shape", "Square"),
    ("Falloff", "None"),
    ("Combine", "Multiply"),
)
EASINGS = et_ease.EASINGS  # the sixteen families, checked one by one by smoke


def declare_inputs(g: GroupBuilder, *, decorated: bool) -> None:
    """The animation inputs as panels; shared by this group (decorated headings) and ET Text Mesh (plain)."""
    h = heading if decorated else (lambda name: name)
    sub = subheading if decorated else (lambda name: name)
    with g.panel(h("Animate"), description="Per-letter animation driven by the scene frame."):
        g.input("Animate", "bool", False, panel_toggle=True)
        with g.panel(sub("Timing")):
            g.input("Start", "int", 1, min=-10000, max=100000, description="Frame at which the first element starts.")
            g.input("Duration", "int", 24, min=1, max=10000, description="Frames one element needs.")
            g.input(
                "Stagger",
                "float",
                2.0,
                min=0.0,
                max=1000.0,
                description="Delay between elements; what the number means is set by Stagger Mode.",
            )
            g.input(
                "Stagger Mode",
                "menu",
                description="Frames per Element: frames between two starts. Total Frames: from the first to the "
                "last start. Fraction of Duration: Stagger × Duration between two starts (1 = one after the other).",
            )
            g.input("Order", "menu", description="Which element starts first. From Object: nearest to Origin first.")
            g.input("Basis", "menu", description="What counts as one element.")
            g.input("Seed", "int", 0, min=0, max=10000, description="Seed for the Random order and the Noise falloff.")
            g.input("Origin", "object", description="Object for the order From Object and for the Falloff.")
        with g.panel(sub("Speed Curve")):
            g.input(
                "Easing",
                "menu",
                description="Speed curve family. Material curves follow the Material 3 motion tokens; Custom Curve is "
                "the Float Curve in the node group .ET Ease.",
            )
            g.input("Ease Direction", "menu", description="In: slow start. Out: slow end. In-Out: both.")
            g.input("Spring Bounce", "float", 0.3, min=0.0, max=1.0, description="Spring only: 0 = no overshoot.")
            g.input("Steps", "int", 4, min=1, max=100, description="Steps only: number of steps.")
        with g.panel(sub("Play")):
            g.input(
                "Direction",
                "menu",
                description="In: from the start state into place. Out: from place away. In and Out: in at Start, "
                "the same motion reversed from Out Start.",
            )
            g.input(
                "Loop",
                "menu",
                description="Play once, repeat, or go back and forth (entrance only). Loop and Ping-Pong are exact: "
                "a delayed letter keeps its phase in every cycle, so it moves before its start too; "
                "Hide Before Start hides it until then.",
            )
            g.input("Out Start", "int", 72, min=-10000, max=100000, description="In and Out: frame of the first exit.")
            g.input("Out Length", "float", 0.7, min=0.1, max=3.0, description="In and Out: exit duration as a factor.")
        with g.panel(sub("Move")):
            g.input(
                "Offset",
                "vector",
                (0.0, -1.0, 0.0),
                subtype="TRANSLATION",
                description="Where an element starts, relative to its place.",
            )
        with g.panel(sub("Rotate")):
            g.input("Rotation", "vector", (0.0, 0.0, 0.0), subtype="EULER", description="Start rotation.")
            g.input("Center", "menu", description="Rotation and scale centre: glyph pivot, word, line or text.")
        with g.panel(sub("Scale")):
            g.input("Scale", "vector", (1.0, 1.0, 1.0), subtype="XYZ", description="Start scale.")
        with g.panel(
            sub("Selector"),
            description="Which elements the motion reaches, by their position in the order (0 = first, 1 = last).",
            default_closed=True,
        ):
            g.input("Selector", "bool", False, panel_toggle=True)
            g.input("Range Start", "float", 0.0, min=-1.0, max=2.0, description="Start of the range, 0 to 1.")
            g.input("Range End", "float", 1.0, min=-1.0, max=2.0, description="End of the range, 0 to 1.")
            g.input("Range Offset", "float", 0.0, min=-2.0, max=2.0, description="Moves the range; animate it.")
            g.input(
                "Shape",
                "menu",
                description="Weight across the range: Square, Ramp Up, Ramp Down, Triangle, Round, Smooth.",
            )
            g.input("Amount", "float", 1.0, min=0.0, max=1.0, description="How much of the motion the range gets.")
        with g.panel(
            sub("Distance"),
            description="Weight by distance from Origin (Falloff), combined with the Selector.",
            default_closed=True,
        ):
            g.input("Falloff", "menu", description="None, Linear (along the object's X), Sphere, Box or Noise.")
            g.input("Radius", "float", 1.0, min=0.0, max=1000.0, description="Full weight inside, none outside.")
            g.input("Feather", "float", 0.5, min=0.0, max=1000.0, description="Soft edge of the falloff.")
            g.input("Combine", "menu", description="Falloff × Selector, Falloff + Selector, or Selector − Falloff.")
        with g.panel(sub("Reveal"), default_closed=True):
            g.input(
                "Hide Before Start",
                "bool",
                False,
                description="Elements are invisible before they start and, with In and Out, after their exit.",
            )
        with g.panel(sub("Bounce"), description="Continuous wobble, independent of the timing.", default_closed=True):
            g.input("Bounce", "bool", False, panel_toggle=True)
            g.input(
                "Bounce Strength",
                "vector",
                (0.0, 0.1, 0.0),
                subtype="TRANSLATION",
                description="Amplitude per axis.",
            )
            g.input("Bounce Speed", "float", 1.0, min=0.0, max=100.0, description="Cycles per second.")
            g.input("Bounce Phase", "float", 0.1, min=0.0, max=10.0, description="Cycle offset per element.")
    for name, value in MENU_DEFAULTS:
        g.menu_default(name, value)


def build():
    g = GroupBuilder(
        NAME,
        description="Per-letter animation engine: order, stagger, easing, selector, falloff, in/out, bounce; cleanup.",
        color_tag="VECTOR",
        default_width=320,
    )
    g.input("Mesh", "geometry")
    declare_inputs(g, decorated=True)
    with g.panel(heading("Output"), default_closed=True):
        g.input(
            "Keep Helper Attributes",
            "bool",
            False,
            description="Keep the mesh-building helpers (et_u, et_loop_len, et_bevel_limit) too. The letter data "
            "(et_char_index, et_letter_index, et_word_index, et_line_index, et_pivot, et_face_group, et_weight, "
            "et_color, et_layer) stays either way, for ET Effect and your own nodes.",
        )
    g.output("Mesh", "geometry")

    # ------------------------------------------------------------------ element index and count
    # The mesh may bring the outline probe of the levels along, as an instance (.ET Levels). Every node below
    # would reach into it, so it is set aside here and joined again at the end, untouched.
    with g.frame("Parts"):
        gi = g.inputs("Mesh", label="Parts")
        parts = g.node("GeometryNodeSeparateComponents", "Mesh and Probe", inputs={"Geometry": gi["Mesh"]})
        body, probe = parts["Mesh"], parts["Instances"]

    with g.frame("Elements"):
        gi = g.inputs("Basis", label="Elements")
        char = g.named("et_char_index", "INT", name="Letter Index")["Attribute"]
        word = g.named("et_word_index", "INT", name="Word Index")["Attribute"]
        line = g.named("et_line_index", "INT", name="Line Index")["Attribute"]
        idx = g.menu("Basis", {"Letters": char, "Words": word, "Lines": line}, type="INT", select=gi["Basis"])[0]
        last = g.node(
            "GeometryNodeAttributeStatistic",
            "Last Index",
            inputs={"Geometry": body, "Attribute": idx},
            props={"data_type": "FLOAT", "domain": "POINT"},
        )["Max"]  # highest index; the count is one more
        span = g.math("MAXIMUM", last, 1.0, name="Index Span")[0]
        glyph_pivot = g.named("et_pivot", "FLOAT_VECTOR", name="Glyph Pivot")["Attribute"]

    # ------------------------------------------------------------------ origin object: location and axis
    with g.frame("Origin"):
        gi = g.inputs("Origin", label="Origin")
        info = g.node(
            "GeometryNodeObjectInfo",
            "Origin Info",
            props={"transform_space": "RELATIVE"},
            inputs={"Object": gi["Origin"]},
        )
        rel = g.vmath("SUBTRACT", glyph_pivot, info["Location"], name="Pivot - Origin")[0]
        d_sphere = g.vmath("LENGTH", rel, name="Distance")["Value"]
        d_max = g.node(
            "GeometryNodeAttributeStatistic",
            "Farthest Element",
            inputs={"Geometry": body, "Attribute": d_sphere},
            props={"data_type": "FLOAT", "domain": "POINT"},
        )["Max"]

    # ------------------------------------------------------------------ order: rank of every element
    with g.frame("Order"):
        gi = g.inputs("Order", "Seed", label="Order")
        rtl = g.math("SUBTRACT", last, idx, name="Right to Left")[0]
        half = g.math("MULTIPLY", last, 0.5, name="Middle")[0]
        from_middle = g.math("ABSOLUTE", g.math("SUBTRACT", idx, half, name="Index - Middle")[0], name="Center Out")[0]
        edges_in = g.math("SUBTRACT", half, from_middle, name="Edges In")[0]
        rnd = g.node(
            "FunctionNodeRandomValue",
            "Random Order",
            props={"data_type": "FLOAT"},
            inputs={"Min": 0.0, "Max": span, "ID": idx, "Seed": gi["Seed"]},
        )["Value"]
        by_object = g.math(
            "MULTIPLY",
            g.math("DIVIDE", d_sphere, g.math("MAXIMUM", d_max, 1e-6, name="Farthest (min)")[0], name="Distance 0..1")[
                0
            ],
            span,
            name="From Object",
        )[0]
        rank = g.menu(
            "Order",
            {
                "Left to Right": idx,
                "Right to Left": rtl,
                "Center Out": from_middle,
                "Edges In": edges_in,
                "Random": rnd,
                "From Object": by_object,
            },
            type="FLOAT",
            select=gi["Order"],
        )[0]
        position_in_order = g.math("DIVIDE", rank, span, name="Position in Order 0..1")[0]

    # ------------------------------------------------------------------ local time per element
    with g.frame("Time"):
        gi = g.inputs("Start", "Duration", "Stagger", "Stagger Mode", "Loop", "Out Start", "Out Length", label="Timing")
        time = g.node("GeometryNodeInputSceneTime", "Scene Time")
        duration = g.math("MAXIMUM", gi["Duration"], 1.0, name="Duration (min 1)")[0]
        per_element = g.math("MULTIPLY", rank, gi["Stagger"], name="Rank × Stagger")[0]
        total = g.math("MULTIPLY", position_in_order, gi["Stagger"], name="Position × Total")[0]
        fraction = g.math("MULTIPLY", per_element, duration, name="Rank × Stagger × Duration")[0]
        delay = g.menu(
            "Stagger Mode",
            {"Frames per Element": per_element, "Total Frames": total, "Fraction of Duration": fraction},
            type="FLOAT",
            select=gi["Stagger Mode"],
        )[0]
        begin = g.math("ADD", gi["Start"], delay, name="Element Start")[0]
        elapsed = g.math("SUBTRACT", time["Frame"], begin, name="Elapsed")[0]
        t_raw = g.math("DIVIDE", elapsed, duration, name="Time Raw")[0]
        # Once clamps the time at 0 and 1. Loop and Ping-Pong wrap the unclamped time (Fraction and Ping-Pong are
        # floor-based, so a negative time wraps too): a delayed letter keeps its phase shift in every cycle, and
        # frame f equals frame f + Duration. With the clamp a delayed letter stood still in its first cycle only,
        # so the loop jumped at the wrap (owner's decision 2026-12-31: periodic; Hide Before Start covers "still").
        t_positive = g.math("MAXIMUM", t_raw, 0.0, name="Time ≥ 0")[0]
        once = g.math("MINIMUM", t_positive, 1.0, name="Once")[0]
        loop = g.math("FRACT", t_raw, name="Loop")[0]
        ping = g.math("PINGPONG", t_raw, 1.0, name="Ping-Pong")[0]
        t_in = g.menu("Loop", {"Once": once, "Loop": loop, "Ping-Pong": ping}, type="FLOAT", select=gi["Loop"])[0]
        out_begin = g.math("ADD", gi["Out Start"], delay, name="Element Exit")[0]
        out_duration = g.math(
            "MAXIMUM",
            g.math("MULTIPLY", duration, gi["Out Length"], name="Duration × Out Length")[0],
            1.0,
            name="Exit Duration",
        )[0]
        out_elapsed = g.math("SUBTRACT", time["Frame"], out_begin, name="Exit Elapsed")[0]
        p_out = g.math("DIVIDE", out_elapsed, out_duration, name="Exit Progress", clamp=True)[0]
        out_active = g.compare("GREATER_EQUAL", out_elapsed, 0.0, name="Exit Started")[0]
        out_done = g.compare("GREATER_EQUAL", p_out, 1.0, name="Exit Done")[0]

    # ------------------------------------------------------------------ play direction: In, Out, In and Out
    with g.frame("Play"):
        gi = g.inputs("Direction", label="Play")
        dir_code = g.menu(
            "Direction", {"In": 0.0, "Out": 1.0, "In and Out": 2.0}, type="FLOAT", select=gi["Direction"]
        )[0]
        is_out = g.compare("EQUAL", dir_code, 1.0, name="Plays Out")[0]
        is_both = g.compare("EQUAL", dir_code, 2.0, name="Plays In and Out")[0]
        exiting = g.boolean("AND", is_both, out_active, name="Exiting")[0]
        p_exit = g.math("SUBTRACT", 1.0, p_out, name="1 - Exit Progress")[0]
        progress = g.switch("FLOAT", exiting, t_in, p_exit, name="Progress")[0]

    # ------------------------------------------------------------------ easing: one family, one direction
    with g.frame("Easing"):
        gi = g.inputs("Easing", "Ease Direction", "Spring Bounce", "Steps", label="Easing")
        ease_value = g.group(
            et_ease.NAME,
            "Ease",
            inputs={
                "Factor": progress,
                "Easing": gi["Easing"],
                "Ease Direction": gi["Ease Direction"],
                "Spring Bounce": gi["Spring Bounce"],
                "Steps": gi["Steps"],
            },
        )["Eased"]
        weight_in = g.math("SUBTRACT", 1.0, ease_value, name="Weight In")[0]
        time_weight = g.switch("FLOAT", is_out, weight_in, ease_value, name="Time Weight")[0]

    # ------------------------------------------------------------------ selector: range over the order
    with g.frame("Selector"):
        gi = g.inputs("Selector", "Range Start", "Range End", "Range Offset", "Shape", "Amount", label="Selector")
        s = g.math("ADD", gi["Range Start"], gi["Range Offset"], name="Range Start + Offset")[0]
        e = g.math("ADD", gi["Range End"], gi["Range Offset"], name="Range End + Offset")[0]
        shape = g.group(
            et_range_shape.NAME,
            "Range Shape",
            inputs={"Position": position_in_order, "Start": s, "End": e, "Shape": gi["Shape"]},
        )["Weight"]
        selector = g.switch(
            "FLOAT",
            gi["Selector"],
            1.0,
            g.math("MULTIPLY", shape, gi["Amount"], name="Shape × Amount")[0],
            name="Selector Weight",
        )[0]

    # ------------------------------------------------------------------ falloff: weight by distance from Origin
    with g.frame("Falloff"):
        gi = g.inputs("Falloff", "Origin", "Radius", "Feather", "Combine", "Seed", label="Falloff")
        falloff = g.group(
            et_falloff.NAME,
            "Falloff",
            inputs={
                "Falloff": gi["Falloff"],
                "Position": glyph_pivot,
                "Origin": gi["Origin"],
                "Radius": gi["Radius"],
                "Feather": gi["Feather"],
                "Seed": gi["Seed"],
            },
        )
        fw = falloff["Weight"]
        combined = g.menu(
            "Combine",
            {
                "Multiply": g.math("MULTIPLY", selector, fw, name="Selector × Falloff")[0],
                "Add": g.math("ADD", selector, fw, name="Selector + Falloff", clamp=True)[0],
                "Subtract": g.math("SUBTRACT", selector, fw, name="Selector - Falloff", clamp=True)[0],
            },
            type="FLOAT",
            select=gi["Combine"],
        )[0]
        element_weight = g.switch("FLOAT", falloff["Active"], selector, combined, name="Element Weight")[0]
        weight = g.math("MULTIPLY", time_weight, element_weight, name="Weight")[0]

    # ------------------------------------------------------------------ pivot per element
    with g.frame("Pivot"):
        gi = g.inputs("Center", label="Pivot")

        def group_mean(group, label):
            total = g.node(
                "GeometryNodeAccumulateField",
                f"{label} Pivot Sum",
                props={"data_type": "FLOAT_VECTOR", "domain": "POINT"},
                inputs={"Value": glyph_pivot, "Group ID": group},
            )["Total"]
            n = g.node(
                "GeometryNodeAccumulateField",
                f"{label} Point Count",
                props={"data_type": "FLOAT", "domain": "POINT"},
                inputs={"Value": 1.0, "Group ID": group},
            )["Total"]
            return g.vmath(
                "DIVIDE", total, g.combine_xyz(n, n, n, name=f"{label} Count XYZ")[0], name=f"{label} Pivot"
            )[0]

        word_pivot = group_mean(word, "Word")
        line_pivot = group_mean(line, "Line")
        text_pivot = g.node(
            "GeometryNodeAttributeStatistic",
            "Text Pivot",
            inputs={"Geometry": body, "Attribute": glyph_pivot},
            props={"data_type": "FLOAT_VECTOR", "domain": "POINT"},
        )["Mean"]
        pivot = g.menu(
            "Center",
            {"Letter": glyph_pivot, "Word": word_pivot, "Line": line_pivot, "Text": text_pivot},
            type="VECTOR",
            select=gi["Center"],
        )[0]

    # ------------------------------------------------------------------ transform: scale, rotate, move
    with g.frame("Transform"):
        gi = g.inputs("Offset", "Rotation", "Scale", label="Transform")
        position = g.node("GeometryNodeInputPosition", "Position")[0]
        relative = g.vmath("SUBTRACT", position, pivot, name="From Pivot")[0]
        scale_delta = g.vmath("SUBTRACT", gi["Scale"], (1.0, 1.0, 1.0), name="Scale - 1")[0]
        scale_now = g.vmath(
            "ADD", g.vmath("SCALE", scale_delta, scale=weight, name="Scale Δ × w")[0], (1.0, 1.0, 1.0), name="Scale Now"
        )[0]
        scaled = g.vmath("MULTIPLY", relative, scale_now, name="Scaled")[0]
        rotation_now = g.vmath("SCALE", gi["Rotation"], scale=weight, name="Rotation Now")[0]
        rotated = g.node(
            "ShaderNodeVectorRotate",
            "Rotated",
            props={"rotation_type": "EULER_XYZ"},
            inputs={"Vector": scaled, "Rotation": rotation_now},
        )["Vector"]
        offset_now = g.vmath("SCALE", gi["Offset"], scale=weight, name="Offset Now")[0]
        moved = g.vmath("ADD", g.vmath("ADD", pivot, rotated, name="Back to Pivot")[0], offset_now, name="Moved")[0]

    # ------------------------------------------------------------------ bounce: continuous wobble
    with g.frame("Bounce"):
        gi = g.inputs("Bounce", "Bounce Strength", "Bounce Speed", "Bounce Phase", label="Bounce")
        cycles = g.math(
            "ADD",
            g.math("MULTIPLY", time["Seconds"], gi["Bounce Speed"], name="Seconds × Speed")[0],
            g.math("MULTIPLY", idx, gi["Bounce Phase"], name="Index × Phase")[0],
            name="Cycles",
        )[0]
        wave = g.math("SINE", g.math("MULTIPLY", cycles, 2.0 * math.pi, name="Angle")[0], name="Wave")[0]
        bounce_offset = g.vmath("SCALE", gi["Bounce Strength"], scale=wave, name="Bounce Offset")[0]
        bounce_on = g.switch("VECTOR", gi["Bounce"], (0.0, 0.0, 0.0), bounce_offset, name="Bounce?")[0]
        final_position = g.vmath("ADD", moved, bounce_on, name="Final Position")[0]

    # ------------------------------------------------------------------ apply, reveal, cleanup
    with g.frame("Apply"):
        gi = g.inputs("Animate", "Hide Before Start", "Keep Helper Attributes", label="Apply")
        is_letter = g.compare("GREATER_EQUAL", char, 0, data_type="INT", name="Is Letter")[0]  # the plate is -1
        animated = g.node(
            "GeometryNodeSetPosition",
            "Animate Position",
            inputs={"Geometry": body, "Selection": is_letter, "Position": final_position},
        )[0]
        animated = g.store(animated, "et_weight", weight, name="Store et_weight")[0]
        not_started = g.compare("LESS_EQUAL", t_raw, 0.0, name="Not Started")[0]
        gone = g.boolean("AND", is_both, out_done, name="Exit Finished")[0]
        hide = g.boolean(
            "AND", gi["Hide Before Start"], g.boolean("OR", not_started, gone, name="Out of Sight")[0], name="Hide"
        )[0]
        hide = g.boolean("AND", hide, is_letter, name="Hide Letter")[0]
        revealed = g.node(
            "GeometryNodeDeleteGeometry",
            "Hide Elements",
            inputs={"Geometry": animated, "Selection": hide},
            props={"domain": "POINT", "mode": "ALL"},
        )[0]
        # The letter's pivot goes with its letter (the same transform, applied to the pivot itself), so a
        # modifier after the text (ET Effect) still has the letter's frame where the letter is now. Stored last:
        # the weight, the order and the hide above read the pivot at rest through et_pivot.
        pivot_rel = g.vmath("SUBTRACT", glyph_pivot, pivot, name="Pivot From Center")[0]
        pivot_rot = g.node(
            "ShaderNodeVectorRotate",
            "Pivot Rotated",
            props={"rotation_type": "EULER_XYZ"},
            inputs={
                "Vector": g.vmath("MULTIPLY", pivot_rel, scale_now, name="Pivot Scaled")[0],
                "Rotation": rotation_now,
            },
        )["Vector"]
        pivot_moved = g.vmath(
            "ADD",
            g.vmath("ADD", g.vmath("ADD", pivot, pivot_rot, name="Pivot Back")[0], offset_now, name="Pivot Offset")[0],
            bounce_on,
            name="Pivot Moved",
        )[0]
        revealed = g.store(
            revealed, "et_pivot", pivot_moved, data_type="FLOAT_VECTOR", selection=is_letter, name="Move et_pivot"
        )[0]
        mesh = g.switch("GEOMETRY", gi["Animate"], body, revealed, name="Animate?")[0]
        # The letter data stays on the mesh for the modifiers after the text (ET Effect, order 26) and for the
        # user's nodes; only the helpers of the mesh build go, unless Keep Helper Attributes holds them too.
        stripped = mesh
        for name in HELPER_ATTRIBUTES:
            stripped = g.node(
                "GeometryNodeRemoveAttribute",
                f"Remove {name}",
                inputs={"Geometry": stripped, "Pattern Mode": "Exact", "Name": name},
            )[0]
        final = g.switch("GEOMETRY", gi["Keep Helper Attributes"], stripped, mesh, name="Keep Attributes")[0]
        final = g.node("GeometryNodeJoinGeometry", "Mesh + Probe", inputs={"Geometry": [final, probe]})[0]
    g.set_output("Mesh", final)
    return g.finish()
