"""Layer colour: the colour a layer's faces get in its three colour modes (C4 function library, order 28).

`.ET Layers` carried this mix once per slot, eight times. Mode Material paints with a material and needs no
colour (Material Mode tells the caller); Color is one colour; Gradient mixes Color into Color 2 along the
letters (Letter Position 0 on the first visible letter, 1 on the last); Random Hue takes a random hue per letter
with Color's saturation and value. The colour is stored as et_color by the caller and shown by the shared
material ET Tint.
"""

from ..core import GroupBuilder

NAME = ".ET Layer Color"
MODES = ("Material", "Color", "Gradient", "Random Hue")


def build():
    g = GroupBuilder(
        NAME,
        description="Colour of a layer's faces: Color, a Gradient along the letters or a Random Hue per letter "
        "(function library).",
        default_width=240,
    )
    g.input(
        "Mode",
        "menu",
        description="Material: its own material (no colour). Color, Gradient, Random Hue: a colour per face.",
    )
    g.input("Color", "color", (0.8, 0.8, 0.8, 1.0), description="Colour of the layer; start of the gradient.")
    g.input("Color 2", "color", (0.8, 0.8, 0.8, 1.0), description="End of the gradient, on the last letter.")
    g.input("Letter Position", "float", 0.0, description="0 on the first visible letter, 1 on the last.")
    g.input("Letter", "int", 0, description="Visible letter index (et_letter_index); the ID of Random Hue.")
    g.input("Seed", "int", 0, min=0, max=10000, description="Seed of Random Hue.")
    g.output("Face Color", "color", description="The colour of the face in the colour modes.")
    g.output("Material Mode", "bool", description="True in mode Material: paint with the material instead.")
    g.menu_default("Mode", "Material")

    gi = g.inputs("Mode", "Color", "Color 2", "Letter Position", "Letter", "Seed", label="Colour")
    mode = g.menu("Mode", {name: i for i, name in enumerate(MODES)}, type="INT", select=gi["Mode"])[0]
    is_material = g.compare("EQUAL", mode, 0, data_type="INT", name="Material Mode")[0]
    gradient = g.node(
        "ShaderNodeMix",
        "Gradient",
        props={"data_type": "RGBA"},
        inputs={"Factor_Float": gi["Letter Position"], "A_Color": gi["Color"], "B_Color": gi["Color 2"]},
    )["Result_Color"]
    hsv = g.node("FunctionNodeSeparateColor", "Color HSV", props={"mode": "HSV"}, inputs={"Color": gi["Color"]})
    hue = g.node(
        "FunctionNodeRandomValue",
        "Random Hue",
        props={"data_type": "FLOAT"},
        inputs={"Min": 0.0, "Max": 1.0, "ID": gi["Letter"], "Seed": gi["Seed"]},
    )["Value"]
    random_color = g.node(
        "FunctionNodeCombineColor",
        "Hue Color",
        props={"mode": "HSV"},
        inputs={"Red": hue, "Green": hsv["Green"], "Blue": hsv["Blue"], "Alpha": 1.0},
    )["Color"]
    color = g.index_switch("RGBA", mode, [gi["Color"], gi["Color"], gradient, random_color], name="Face Color")[0]
    g.set_output("Face Color", color)
    g.set_output("Material Mode", is_material)
    return g.finish()
