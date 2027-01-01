"""Order of the group builders. Dependencies (sub-groups) come before their users."""

from . import (
    et_animation,
    et_bevel,
    et_bounds,
    et_dense_caps,
    et_dense_fill,
    et_ease,
    et_easy_text,
    et_effects,
    et_falloff,
    et_finish,
    et_layer_color,
    et_layers,
    et_letter_rule,
    et_levels,
    et_light_rig,
    et_lines_join,
    et_mesh_generation,
    et_outline,
    et_plate,
    et_profile,
    et_range_shape,
    et_select,
    et_solid,
    et_text_mesh,
    et_text_source,
    et_uv,
)

MODULES = [
    # the function library (C4, order 28): no dependencies, used by the groups below
    et_bounds,
    et_ease,
    et_falloff,
    et_letter_rule,
    et_layer_color,
    et_range_shape,
    et_lines_join,
    et_text_source,
    et_outline,
    et_plate,
    et_dense_fill,
    et_solid,
    et_profile,
    et_bevel,
    et_dense_caps,
    et_uv,
    et_finish,
    et_levels,
    et_layers,
    et_mesh_generation,
    et_select,
    et_effects,
    et_animation,
    et_text_mesh,
    et_easy_text,
    et_light_rig,
]
PANEL = et_easy_text.NAME
MAIN = et_text_mesh.NAME


def names() -> list[str]:
    return [m.NAME for m in MODULES]


def build_all() -> list:
    return [m.build() for m in MODULES]
