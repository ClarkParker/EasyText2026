"""Easy Text: typography and text animation with Geometry Nodes, as a sidebar tab in the 3D viewport.

The node assets (ET Text Mesh, the Easy Text control panel, ET Light Rig) ship inside the add-on and are appended
into the file on first use. Everything the sidebar shows comes from the node group interface, so the add-on and
the node assets never disagree."""

import bpy

from . import effects, freeze, layers, levels, lines, materials, ops, ui, user_presets, variants

CLASSES = (
    *ops.CLASSES,
    *layers.CLASSES,
    *levels.CLASSES,
    *lines.CLASSES,
    *effects.CLASSES,
    *freeze.CLASSES,
    *materials.CLASSES,
    *user_presets.CLASSES,
    *variants.CLASSES,
    *ui.CLASSES,
)


def register() -> None:
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    lines.register_properties()
    levels.register_handlers()
    freeze.register_handlers()


def unregister() -> None:
    freeze.unregister_handlers()
    levels.unregister_handlers()
    lines.unregister_properties()
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
