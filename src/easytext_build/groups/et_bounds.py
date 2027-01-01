"""Bounds: Min, Max, Center and Size of a geometry (C4 function library, order 28).

`.ET Plate` (Fit to Text) and `ET Light Rig` (aim at the target's centre) each computed the centre and the size
from the Bounding Box node's Min and Max on their own. This group gives the four vectors for any geometry, so
that every consumer reads the same definition: Center = (Min + Max) / 2, Size = Max - Min. The owner's FN Bounds
(FN-Felder.blend: Min, Max, Center, Size, Anchor Point, Relative Position, Move to Origin; 29 nodes) was checked
first: it fits, but it costs 29 nodes where 4 do and would travel inside the public ET Light Rig asset.
"""

from ..core import GroupBuilder

NAME = ".ET Bounds"


def build():
    g = GroupBuilder(
        NAME, description="Bounds of a geometry: Min, Max, Center and Size (function library).", default_width=200
    )
    g.input("Geometry", "geometry", description="The geometry whose bounds are measured.")
    g.output("Min", "vector", description="Smallest corner.")
    g.output("Max", "vector", description="Largest corner.")
    g.output("Center", "vector", description="(Min + Max) / 2.")
    g.output("Size", "vector", description="Max - Min per axis.")

    gi = g.inputs("Geometry", label="Bounds")
    bbox = g.node("GeometryNodeBoundBox", "Bounding Box", inputs={"Geometry": gi["Geometry"]})
    center = g.vmath("SCALE", g.vmath("ADD", bbox["Min"], bbox["Max"], name="Min + Max")[0], scale=0.5, name="Center")[
        0
    ]
    size = g.vmath("SUBTRACT", bbox["Max"], bbox["Min"], name="Size")[0]
    g.set_output("Min", bbox["Min"])
    g.set_output("Max", bbox["Max"])
    g.set_output("Center", center)
    g.set_output("Size", size)
    return g.finish()
