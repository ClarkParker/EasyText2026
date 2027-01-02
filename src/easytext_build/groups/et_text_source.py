"""Text source ("Text Settings" on the control panel): String to Curves with every option exposed in panels,
the character index stored per glyph, glyphs realized. Takes the already joined text (see .ET Lines Join), or
makes the text itself: with Source = Number the string is a value that runs from From to To over Number Duration
frames from Start Frame (Scene Time, Map Range clamped), written as a number with Decimals, a percent, or a
timecode (mm:ss, or hh:mm:ss:ff with the frame part from the scene's frame rate), between Prefix and Suffix
(order 23)."""

from ..core import GroupBuilder, builtin_font, heading
from . import glyph_cache

NAME = ".ET Text Source"
TYPOGRAPHY_INPUTS = (
    "Font",
    "Size",
    "Align X",
    "Align Y",
    "Pivot",
    "Character Spacing",
    "Word Spacing",
    "Line Spacing",
    "Box Width",
    "Box Height",
    "Overflow",
)
NUMBER_INPUTS = (
    "Source",
    "From",
    "To",
    "Start Frame",
    "Number Duration",  # not "Duration": ET Text Mesh has the animation's under that name
    "Decimals",
    "Rounding",
    "Format",
    "Prefix",
    "Suffix",
)
ROUNDING_DESCRIPTION = (
    "How Number and Percent are cut to Decimals. Nearest: the closest step. Down: a step shows once it is "
    "reached. Up: a countdown shows each number for its whole step and 0 only at the end."
)
SOURCE_DESCRIPTION = "Text: the typed lines. Number: a value that runs from From to To over Number Duration frames."
FORMAT_DESCRIPTION = (
    "Number or Percent with Decimals; Timecode mm:ss or hh:mm:ss:ff takes the value as seconds "
    "(ff = frames at the scene's frame rate)."
)


def declare_number_inputs(g: GroupBuilder, *, decorated: bool = True) -> None:
    """The number inputs as a closed panel; shared by this group (decorated) and ET Text Mesh. Appended last in
    both interfaces, so the identifiers and indices of the older inputs stay and the update keeps every value."""
    h = heading if decorated else (lambda name: name)
    with g.panel(
        h("Number"), description="A number that runs by itself: counter, countdown, timecode.", default_closed=True
    ):
        g.input("Source", "menu", description=SOURCE_DESCRIPTION)
        g.input("From", "float", 0.0, min=-1000000.0, max=1000000.0, description="Value at Start Frame.")
        g.input("To", "float", 100.0, min=-1000000.0, max=1000000.0, description="Value after Number Duration.")
        g.input("Start Frame", "int", 1, min=-1000000, max=1000000, description="Frame where the number starts to run.")
        g.input("Number Duration", "int", 100, min=1, max=1000000, description="Frames from From to To.")
        g.input("Decimals", "int", 0, min=0, max=6, description="Decimal places of Number and Percent.")
        g.input("Rounding", "menu", description=ROUNDING_DESCRIPTION)
        g.input("Format", "menu", description=FORMAT_DESCRIPTION)
        g.input("Prefix", "string", "", description="Text before the number.")
        g.input("Suffix", "string", "", description="Text after the number.")


def build():
    g = GroupBuilder(
        NAME,
        description="Text as realized glyph curves with et_char_index; font, alignment, spacing and text box.",
        color_tag="CONVERTER",
        default_width=300,
    )
    g.input("Text", "string", "Easy Text", description="The text; line breaks start new lines.")
    with g.panel(heading("Font")):
        g.input("Font", "font", builtin_font(), description="Font data-block.")
        g.input("Size", "float", 1.0, min=0.001, max=100.0, subtype="DISTANCE", description="Font size.")
    with g.panel(heading("Alignment")):
        g.input("Align X", "menu", description="Horizontal alignment of the lines.")
        g.input("Align Y", "menu", description="Vertical alignment of the text block.")
        g.input("Pivot", "menu", description="Origin of the text block.")
    with g.panel(heading("Spacing")):
        g.input("Character Spacing", "float", 1.0, min=0.0, max=10.0, description="Spacing factor between characters.")
        g.input("Word Spacing", "float", 1.0, min=0.0, max=10.0, description="Spacing factor between words.")
        g.input("Line Spacing", "float", 1.0, min=0.0, max=10.0, description="Spacing factor between lines.")
    with g.panel(heading("Text Box"), description="Wrapping and overflow.", default_closed=True):
        g.input("Box Width", "float", 0.0, min=0.0, max=1000.0, subtype="DISTANCE", description="0 = no wrapping.")
        g.input("Box Height", "float", 0.0, min=0.0, max=1000.0, subtype="DISTANCE", description="0 = unlimited.")
        g.input("Overflow", "menu", description="What happens when the text does not fit the box.")
    declare_number_inputs(g)
    g.output("Curves", "geometry")
    g.output("Character Count", "int", description="Number of characters in the text.")
    for name, value in (
        ("Align X", "Center"),
        ("Align Y", "Middle"),
        ("Pivot", "Midpoint"),
        ("Overflow", "Overflow"),
        ("Source", "Text"),
        ("Rounding", "Nearest"),
        ("Format", "Number"),
    ):
        g.menu_default(name, value)

    with g.frame("Text"):
        gi = g.inputs("Text")
        typed = gi["Text"]

    with g.frame("Number"):
        # The value runs from From to To between Start Frame and Start Frame + Number Duration, held outside (Map
        # Range, clamped; a duration of 0 is kept out by the input's minimum). Scene Time gives the frame and the
        # seconds of the scene; their ratio is the scene's frame rate (node_geo_input_scene_time.cc, v5.3.1:
        # Seconds = frame / (frs_sec / frs_sec_base)), 0 at frame 0 where the Math node's divide is safe.
        gn = g.inputs(*NUMBER_INPUTS, label="Number")
        time = g.node("GeometryNodeInputSceneTime", "Scene Time")
        end_frame = g.math("ADD", gn["Start Frame"], gn["Number Duration"], name="End Frame")[0]
        value = g.node(
            "ShaderNodeMapRange",
            "Run",
            props={"data_type": "FLOAT", "interpolation_type": "LINEAR", "clamp": True},
            inputs={
                "Value": time["Frame"],
                "From Min": gn["Start Frame"],
                "From Max": end_frame,
                "To Min": gn["From"],
                "To Max": gn["To"],
            },
        )["Result"]
        # Rounding to Decimals places. Nearest is Value to String's own rounding. Down and Up cut the value
        # first, in steps of the last decimal place: floor(steps + 0.001) and floor(steps + 0.999), so a value
        # that is a whole step in float stays on it (a thousandth of a step of slack) and a result of 0 is never
        # the negative zero that would print as "-0".
        steps_per_unit = g.math("POWER", 10.0, gn["Decimals"], name="Steps per Unit")[0]
        in_steps = g.math("MULTIPLY", value, steps_per_unit, name="Value in Steps")[0]
        down = g.math("FLOOR", g.math("ADD", in_steps, 0.001, name="Down Slack")[0], name="Steps Down")[0]
        up = g.math("FLOOR", g.math("ADD", in_steps, 0.999, name="Up Slack")[0], name="Steps Up")[0]
        shown = g.menu(
            "Rounding",
            {
                "Nearest": value,
                "Down": g.math("DIVIDE", down, steps_per_unit, name="Rounded Down")[0],
                "Up": g.math("DIVIDE", up, steps_per_unit, name="Rounded Up")[0],
            },
            type="FLOAT",
            select=gn["Rounding"],
        )[0]
        # Number and Percent: Value to String writes the float with std::fixed and Decimals places
        # (node_fn_value_to_string.cc, v5.3.1).
        plain = g.node(
            "FunctionNodeValueToString",
            "Number",
            props={"data_type": "FLOAT"},
            inputs={"Value": shown, "Decimals": gn["Decimals"]},
        )["String"]
        percent_sign = g.node("FunctionNodeInputString", "Percent Sign", props={"string": "%"})["String"]
        percent = g.node(
            "GeometryNodeStringJoin", "Percent", inputs={"Delimiter": "", "Strings": [plain, percent_sign]}
        )["String"]
        # Timecode: the value is seconds, never below 0. Whole seconds split into hours, minutes, seconds with
        # Integer Math; the frame part is the fraction times the frame rate, floored with a thousandth of a frame
        # of slack so a value that is a whole number of frames does not fall to the frame before.
        seconds = g.math("MAXIMUM", value, 0.0, name="Seconds")[0]
        whole = g.node(
            "FunctionNodeFloatToInt", "Whole Seconds", props={"rounding_mode": "FLOOR"}, inputs={"Float": seconds}
        )["Integer"]
        fraction = g.math("SUBTRACT", seconds, whole, name="Fraction")[0]
        frame_rate = g.math("DIVIDE", time["Frame"], time["Seconds"], name="Frame Rate")[0]
        frame_part = g.node(
            "FunctionNodeFloatToInt",
            "Frames",
            props={"rounding_mode": "FLOOR"},
            inputs={"Float": g.math("MULTIPLY_ADD", fraction, frame_rate, 0.001, name="Fraction in Frames")[0]},
        )["Integer"]
        minutes = g.int_math("DIVIDE_FLOOR", whole, 60, name="Minutes")[0]
        second_of_minute = g.int_math("MODULO", whole, 60, name="Second of Minute")[0]
        minute_of_hour = g.int_math("MODULO", minutes, 60, name="Minute of Hour")[0]
        hours = g.int_math("DIVIDE_FLOOR", minutes, 60, name="Hours")[0]

        def two_digits(socket, name):
            # Value to String (INT) with Padding 2 zero-pads to two characters; a larger value keeps its digits
            return g.node(
                "FunctionNodeValueToString", name, props={"data_type": "INT"}, inputs={"Value": socket, "Padding": 2}
            )["String"]

        mm_ss = g.node(
            "GeometryNodeStringJoin",
            "mm:ss",
            inputs={
                "Delimiter": ":",
                "Strings": [two_digits(minutes, "Minutes Text"), two_digits(second_of_minute, "Seconds Text")],
            },
        )["String"]
        hh_mm_ss_ff = g.node(
            "GeometryNodeStringJoin",
            "hh:mm:ss:ff",
            inputs={
                "Delimiter": ":",
                "Strings": [
                    two_digits(hours, "Hours Text"),
                    two_digits(minute_of_hour, "Minutes of Hour Text"),
                    two_digits(second_of_minute, "Seconds of Minute Text"),
                    two_digits(frame_part, "Frames Text"),
                ],
            },
        )["String"]
        formatted = g.menu(
            "Format",
            {"Number": plain, "Percent": percent, "Timecode mm:ss": mm_ss, "Timecode hh:mm:ss:ff": hh_mm_ss_ff},
            type="STRING",
            select=gn["Format"],
        )[0]
        number_text = g.node(
            "GeometryNodeStringJoin",
            "Prefix + Number + Suffix",
            inputs={"Delimiter": "", "Strings": [gn["Prefix"], formatted, gn["Suffix"]]},
        )["String"]
        text = g.menu("Source", {"Text": typed, "Number": number_text}, type="STRING", select=gn["Source"])[0]
        char_count = g.node("FunctionNodeStringLength", "Character Count", inputs={"String": text})["Length"]

    with g.frame("Font"):
        gi = g.inputs("Font")
        # Blender 5.2.0 does not copy interface font defaults into the modifier: fall back inside the tree.
        font = g.fallback("FONT", gi["Font"], builtin_font(), name="Font")

    with g.frame("Typeset"):
        gi = g.inputs(*TYPOGRAPHY_INPUTS[1:], label="Typography")
        curves_inst = g.node(
            "GeometryNodeStringToCurves",
            "String to Curves",
            inputs={
                "String": text,
                "Size": gi["Size"],
                "Font": font,
                "Align X": gi["Align X"],
                "Align Y": gi["Align Y"],
                "Pivot Point": gi["Pivot"],
                "Character Spacing": gi["Character Spacing"],
                "Word Spacing": gi["Word Spacing"],
                "Line Spacing": gi["Line Spacing"],
                "Overflow": gi["Overflow"],
                "Text Box Width": gi["Box Width"],
                "Text Box Height": gi["Box Height"],
            },
        )

    with g.frame("Instances"):
        # One instance per glyph: character, word and line index plus the typographic pivot travel with the
        # points through realize, fill and extrude (see .ET Solid) and drive the per-letter animation.
        index = g.node("GeometryNodeInputIndex", "Index")[0]
        inst = g.store(
            curves_inst["Curve Instances"],
            "et_char_index",
            index,
            domain="INSTANCE",
            data_type="INT",
            name="Store et_char_index",
        )[0]
        inst = g.store(
            inst, "et_word_index", curves_inst["Word"], domain="INSTANCE", data_type="INT", name="Store et_word_index"
        )[0]
        inst = g.store(
            inst, "et_line_index", curves_inst["Line"], domain="INSTANCE", data_type="INT", name="Store et_line_index"
        )[0]
        # String to Curves gives the pivot relative to the glyph; the instance position places the glyph.
        glyph_origin = g.node("GeometryNodeInputPosition", "Glyph Origin")[0]
        pivot = g.vmath("ADD", glyph_origin, curves_inst["Pivot Point"], name="Glyph Pivot")[0]
        inst = g.store(inst, "et_pivot", pivot, domain="INSTANCE", data_type="FLOAT_VECTOR", name="Store et_pivot")[0]
        # the same glyph is the same reference of the instances: the glyph cache builds each of them once
        reference = g.node("GeometryNodeInputInstanceReference", "Glyph Reference")[0]
        inst = g.store(inst, glyph_cache.GLYPH, reference, domain="INSTANCE", data_type="INT", name="Store et_glyph")[0]
        curves = g.node("GeometryNodeRealizeInstances", "Realize Glyphs", inputs={"Geometry": inst})[0]

    with g.frame("Letters"):
        # String to Curves makes an instance for every character, a space included, with an empty reference
        # (node_geo_string_to_curves.cc, v5.2.0: create_curve_instances), so et_char_index counts spaces and
        # Realize drops them. et_letter_index counts the glyphs that are there: the rank of the glyph among the
        # realized curves, which Realize keeps in character order (the instance attributes land on the curve
        # domain, realize_instances.cc). The rules of .ET Layers count letters by it.
        char_of_curve = g.named("et_char_index", "INT", name="Character of Curve")["Attribute"]
        rank_in_glyph = g.node(
            "GeometryNodeAccumulateField",
            "Curves of Glyph",
            props={"data_type": "INT", "domain": "CURVE"},
            inputs={"Value": 1, "Group Index": char_of_curve},
        )["Leading"]
        first_curve = g.compare("EQUAL", rank_in_glyph, 1, data_type="INT", name="First Curve of Glyph")[0]
        glyphs_so_far = g.node(
            "GeometryNodeAccumulateField",
            "Glyphs So Far",
            props={"data_type": "INT", "domain": "CURVE"},
            inputs={"Value": g.switch("INT", first_curve, 0, 1, name="Count Glyph")[0]},
        )["Leading"]
        letter_index = g.int_math("SUBTRACT", glyphs_so_far, 1, name="Letter Index")[0]
        curves = g.store(
            curves, "et_letter_index", letter_index, domain="POINT", data_type="INT", name="Store et_letter_index"
        )[0]

    with g.frame("Warning"):
        # Shown on the modifier (warnings of nested groups propagate). The pass-through switch only makes sure
        # the Warning node is evaluated.
        no_text = g.compare("EQUAL", char_count, 0, data_type="INT", name="No Text")[0]
        shown = g.node(
            "GeometryNodeWarning",
            "Warn Empty",
            inputs={"Show": no_text, "Message": "No text."},
            props={"warning_type": "WARNING"},
        )["Show"]
        curves = g.switch("GEOMETRY", shown, curves, curves, name="Curves")[0]
    g.set_output("Curves", curves)
    g.set_output("Character Count", char_count)
    return g.finish()
