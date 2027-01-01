"""Order of the group builders. Dependencies (sub-groups) come before their users."""

from . import (
    et_animation,
    et_bevel,
    et_dense_caps,
    et_dense_fill,
    et_easy_text,
    et_effects,
    et_finish,
    et_functions,
    et_layers,
    et_levels,
    et_light_rig,
    et_lines_join,
    et_mesh_generation,
    et_outline,
    et_plate,
    et_profile,
    et_select,
    et_solid,
    et_text_mesh,
    et_text_source,
    et_uv,
)

MODULES = [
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
    *et_functions.FUNCTIONS,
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
