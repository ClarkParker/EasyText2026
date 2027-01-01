"""Letter rule: which letters, words or lines a layer paints (C4 function library, order 28).

`.ET Layers` carried this rule once per slot, eight times. The rule is a menu with seven options over the four
indices the text mesh writes per point (et_letter_index, et_word_index, et_line_index, et_char_index): Every
Letter; Every Nth Letter, Word or Line with Step and Offset; Letter Range and Word Range with Start and End
(inclusive); Random with a Probability and a Seed, keyed by the character index. The result is a boolean field.
`.ET Select` answers the same question for the animation and the effects with its own rule set (Basis × Rule);
§4 item 17 of docs/08 asks whether one of the two should go.
"""

from ..core import GroupBuilder

NAME = ".ET Letter Rule"
RULES = (
    "Every Letter",
    "Every Nth Letter",
    "Every Nth Word",
    "Every Nth Line",
    "Letter Range",
    "Word Range",
    "Random",
)


def build():
    g = GroupBuilder(
        NAME,
        description="Which letters a layer paints: Every Letter, Every Nth Letter, Word or Line, Letter or Word "
        "Range, Random (function library).",
        default_width=240,
    )
    g.input("Rule", "menu", description="Which letters the layer paints.")
    g.input("Letter", "int", 0, description="Visible letter index of the element (et_letter_index).")
    g.input("Word", "int", 0, description="Word index of the element (et_word_index).")
    g.input("Line", "int", 0, description="Line index of the element (et_line_index).")
    g.input("Character", "int", 0, description="Character index including spaces (et_char_index); the ID of Random.")
    g.input("Step", "int", 2, min=1, max=1000, description="N of the Every Nth rules.")
    g.input("Offset", "int", 0, min=0, max=1000, description="Shift of the Every Nth rules; 0 starts with the first.")
    g.input("Start", "int", 0, min=0, max=10000, description="First letter or word of the range.")
    g.input("End", "int", 0, min=0, max=10000, description="Last letter or word of the range, inclusive.")
    g.input("Probability", "float", 0.5, min=0.0, max=1.0, subtype="FACTOR", description="Share of Random.")
    g.input("Seed", "int", 0, min=0, max=10000, description="Seed of Random.")
    g.output("Picked", "bool", description="True for the elements the rule picks.")
    g.menu_default("Rule", "Every Letter")

    gi = g.inputs(
        "Rule",
        "Letter",
        "Word",
        "Line",
        "Character",
        "Step",
        "Offset",
        "Start",
        "End",
        "Probability",
        "Seed",
        label="Rule",
    )
    letter, word, line, char = gi["Letter"], gi["Word"], gi["Line"], gi["Character"]
    # the menu as an index, the element index the rule counts, then the three rule families
    rule = g.menu("Rule", {name: i for i, name in enumerate(RULES)}, type="INT", select=gi["Rule"])[0]
    element = g.index_switch("INT", rule, [letter, letter, word, line, letter, word, char], name="Element")[0]
    shifted = g.int_math("ADD", element, gi["Offset"], name="Index + Offset")[0]
    remainder = g.int_math("FLOORED_MODULO", shifted, gi["Step"], name="mod N")[0]
    nth = g.compare("EQUAL", remainder, 0, data_type="INT", name="Nth")[0]
    in_range = g.boolean(
        "AND",
        g.compare("GREATER_EQUAL", element, gi["Start"], data_type="INT", name="≥ Start")[0],
        g.compare("LESS_EQUAL", element, gi["End"], data_type="INT", name="≤ End")[0],
        name="In Range",
    )[0]
    random = g.node(
        "FunctionNodeRandomValue",
        "Random",
        props={"data_type": "BOOLEAN"},
        inputs={"Probability": gi["Probability"], "ID": element, "Seed": gi["Seed"]},
    )["Value"]
    picked = g.index_switch("BOOLEAN", rule, [True, nth, nth, nth, in_range, in_range, random], name="Picked")[0]
    g.set_output("Picked", picked)
    return g.finish()
