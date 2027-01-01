"""The owner's node modules (`assets/modules/`, CC0) as operators of the effect stage.

The ten files there are the source of truth and are never edited (CREDITS.md). A build appends the groups it
needs from them into the build file, unchanged, so the asset file ships them inside easytext_v3.blend and the
add-on zip needs no second file. FN-Natur.blend holds unmarked copies of FN Displace, FN Scatter and FN Noise
for its own groups; the marked originals are taken from their own files.
"""

import bpy

from . import paths

MODULE_DIR = paths.ASSET_DIR / "modules"
FILES = {  # group -> the file that holds its marked original (assets/modules/CREDITS.md)
    "FN Deform": "FN-Operatoren.blend",
    "FN Scatter": "FN-Operatoren.blend",
    "FN Displace": "FN-Mesh-Kurve.blend",
}


def ensure(*names: str) -> dict[str, bpy.types.NodeTree]:
    """The named module groups, appended from their files when the build file does not hold them yet."""
    by_file: dict[str, list[str]] = {}
    for name in names:
        if bpy.data.node_groups.get(name) is None:
            by_file.setdefault(FILES[name], []).append(name)
    for file_name, wanted in by_file.items():
        path = MODULE_DIR / file_name
        with bpy.data.libraries.load(str(path), link=False) as (source, target):
            absent = [name for name in wanted if name not in source.node_groups]
            if absent:
                raise KeyError(f"{path.name} holds no group {absent}")
            target.node_groups = wanted
    return {name: bpy.data.node_groups[name] for name in names}
