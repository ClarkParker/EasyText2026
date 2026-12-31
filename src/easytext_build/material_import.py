"""Import the selected third-party materials into the bundled library, assets/easytext_materials.blend.

Run: python -m easytext_build.material_import       (inside Blender, through tools/blender_run.py)

The environment variable EASYTEXT_COLLECTION names the toolset collection. It holds ``sources/<pot>/<toolset>/``
with the source .blend files, ``library/<pot>/licenses/<toolset>/`` with their licence texts, ``sources.tsv``
(repository, licence and commit per toolset) and optionally ``inventory/files.csv`` (Blender version per file).
Nothing in the collection is written. Which materials are taken is listed in assets/materials/selection.csv.
Besides the library the tool writes library.json, CREDITS.md and licenses/ into assets/materials/. If
EASYTEXT_MATERIAL_SHEETS names a folder, contact sheets of the materials are rendered into it.
"""

from __future__ import annotations

import csv
import json
import math
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import bpy
from mathutils import Matrix

from . import paths

LIBRARY_FILE = paths.ASSET_DIR / "easytext_materials.blend"
MATERIAL_DIR = paths.ASSET_DIR / "materials"
SELECTION_FILE = MATERIAL_DIR / "selection.csv"
INDEX_KEYS = {  # key in library.json: custom property of the material
    "name": "easytext_library",
    "category": "easytext_category",
    "licence": "source_licence",
    "toolset": "source_toolset",
    "repo": "source_repo",
    "commit": "source_commit",
    "source_name": "source_name",
}
RAYTRACE_CHANGE = "raytraced refraction on"
CREDITS_INTRO = (
    "The materials in `easytext_materials.blend` come from the projects below and keep their licences. Each was "
    "imported unchanged from the named commit unless the last column says otherwise; in the file every material "
    "is named `ET <name>` and carries its source as custom properties. This file is written by "
    "`easytext_build.material_import`."
)
PREFIX = "ET "
SELECTION_COLUMNS = ("name", "category", "pot", "toolset", "source_name")
IMAGE_NODES = {"ShaderNodeTexImage", "ShaderNodeTexEnvironment"}
SHEET_COLUMNS = 5
SHEET_ROWS = 4
CELL_WIDTH = 1.8
CELL_HEIGHT = 1.40625
RESOLUTION = (1600, 1000)


@dataclass
class Facts:
    """What the node tree of one material contains, including all nested node groups."""

    nodes: int = 0
    image_nodes: int = 0
    images_unpacked: int = 0
    undefined_nodes: int = 0
    script_nodes: int = 0
    displacement_linked: bool = False
    volume_linked: bool = False
    uv_used: bool = False
    visited: set[str] = field(default_factory=set, repr=False)

    def as_dict(self) -> dict[str, Any]:
        """Return the reportable values."""
        return {key: value for key, value in vars(self).items() if key != "visited"}


def read_selection(path: Path) -> list[dict[str, str]]:
    """Read the selection CSV and check its header and the uniqueness of the names."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != SELECTION_COLUMNS:
            raise ValueError(f"{path}: header must be {','.join(SELECTION_COLUMNS)}")
        rows = list(reader)
    names = [row["name"] for row in rows]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise ValueError(f"{path}: duplicate names {duplicates}")
    return rows


def read_sources(collection: Path) -> dict[str, dict[str, str]]:
    """Map toolset folder to its row of ``sources.tsv``."""
    with (collection / "sources.tsv").open(encoding="utf-8-sig", newline="") as handle:
        return {row["folder"]: row for row in csv.DictReader(handle, delimiter="\t")}


def read_versions(collection: Path) -> dict[tuple[str, str, str], str]:
    """Map (pot, toolset, file) to the Blender version from ``inventory/files.csv``, if present."""
    path = collection / "inventory" / "files.csv"
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {
            (row["pot"], row["toolset"], row["file"].replace("\\", "/")): row["blender_file_version"]
            for row in csv.DictReader(handle)
            if row.get("blender_file_version")
        }


def index_materials(directory: Path) -> dict[str, Path]:
    """Map every material name below ``directory`` to the first file (sorted by path) that has it."""
    index: dict[str, Path] = {}
    files = sorted(directory.rglob("*.blend"), key=lambda item: item.relative_to(directory).as_posix())
    for path in files:
        try:
            with bpy.data.libraries.load(str(path), link=False) as (source, _target):
                names = list(source.materials)
        except OSError as error:
            print(f"[materials] unreadable file {path}: {error}")
            continue
        for name in names:
            index.setdefault(name, path)
    return index


def append_material(path: Path, name: str) -> bpy.types.Material:
    """Append one material datablock from a .blend file."""
    with bpy.data.libraries.load(str(path), link=False) as (_source, target):
        target.materials = [name]
    material = target.materials[0]
    if material is None:
        raise RuntimeError(f"could not append material {name!r} from {path}")
    return material


def walk_tree(tree: bpy.types.NodeTree, facts: Facts) -> None:
    """Add the content of ``tree`` to ``facts``; every node group is counted once."""
    for node in tree.nodes:
        facts.nodes += 1
        kind = node.bl_idname
        if kind == "NodeUndefined":
            facts.undefined_nodes += 1
        elif kind == "ShaderNodeScript":
            facts.script_nodes += 1
        elif kind in IMAGE_NODES:
            facts.image_nodes += 1
            image = node.image
            if image is not None and image.packed_file is None and not image.packed_files:
                facts.images_unpacked += 1
        elif kind == "ShaderNodeTexCoord":
            facts.uv_used |= node.outputs["UV"].is_linked
        elif kind == "ShaderNodeUVMap":
            facts.uv_used |= any(output.is_linked for output in node.outputs)
        group = getattr(node, "node_tree", None)
        if group is not None and group.name_full not in facts.visited:
            facts.visited.add(group.name_full)
            walk_tree(group, facts)


def active_output(tree: bpy.types.NodeTree) -> bpy.types.Node | None:
    """Return the active Material Output node."""
    outputs = [node for node in tree.nodes if node.bl_idname == "ShaderNodeOutputMaterial"]
    for target in ("ALL", "EEVEE", "CYCLES"):
        for node in outputs:
            if node.target == target and node.is_active_output:
                return node
    return outputs[0] if outputs else None


def inspect_material(material: bpy.types.Material) -> Facts:
    """Collect the facts of one material."""
    facts = Facts()
    tree = material.node_tree
    if tree is None:
        return facts
    walk_tree(tree, facts)
    output = active_output(tree)
    if output is not None:
        facts.displacement_linked = output.inputs["Displacement"].is_linked
        facts.volume_linked = output.inputs["Volume"].is_linked
    return facts


def rejection_reason(facts: Facts) -> str:
    """Return why a material cannot be shipped, or an empty string."""
    reasons = []
    if facts.undefined_nodes:
        reasons.append(f"{facts.undefined_nodes} undefined node(s)")
    if facts.script_nodes:
        reasons.append(f"{facts.script_nodes} script node(s)")
    if facts.images_unpacked:
        reasons.append(f"{facts.images_unpacked} image(s) without packed file")
    return ", ".join(reasons)


def import_materials(
    collection: Path, selection: list[dict[str, str]]
) -> tuple[list[dict[str, Any]], dict[str, bpy.types.Material]]:
    """Append all selected materials; return the report rows and the kept materials by Easy Text name."""
    sources = read_sources(collection)
    versions = read_versions(collection)
    indexes: dict[tuple[str, str], dict[str, Path]] = {}
    report: list[dict[str, Any]] = []
    kept: dict[str, bpy.types.Material] = {}
    for row in selection:
        entry: dict[str, Any] = {**row, "status": "missing", "reason": "", "source_file": None}
        report.append(entry)
        pot, toolset = row["pot"], row["toolset"]
        directory = collection / "sources" / pot / toolset
        if (pot, toolset) not in indexes:
            indexes[pot, toolset] = index_materials(directory)
        path = indexes[pot, toolset].get(row["source_name"])
        if path is None:
            entry["reason"] = "material in no file of the toolset"
            continue

        material = append_material(path, row["source_name"])
        material.name = PREFIX + row["name"]
        if material.name != PREFIX + row["name"]:
            raise RuntimeError(f"name {PREFIX + row['name']!r} is taken or too long")
        material.use_fake_user = True
        origin = sources[toolset]
        properties = {
            "easytext_library": row["name"],
            "easytext_category": row["category"],
            "source_toolset": toolset,
            "source_pot": pot,
            "source_name": row["source_name"],
            "source_file": path.relative_to(collection).as_posix(),
            "source_repo": origin["repo"],
            "source_licence": origin["licence"],
            "source_commit": origin["commit"],
        }
        version = versions.get((pot, toolset, path.relative_to(directory).as_posix()))
        if version:
            properties["source_blender_version"] = version
        # EEVEE shows refraction only with this setting; the sources predate it.
        if row["category"] == "Glass" and hasattr(material, "use_raytrace_refraction"):
            material.use_raytrace_refraction = True
            properties["easytext_changed"] = RAYTRACE_CHANGE
        for key, value in properties.items():
            material[key] = value
        facts = inspect_material(material)
        reason = rejection_reason(facts)
        entry.update(properties)
        entry.update(facts.as_dict())
        entry["status"] = "rejected" if reason else "ok"
        entry["reason"] = reason
        if reason:
            bpy.data.materials.remove(material)
        else:
            kept[row["name"]] = material
    return report, kept


def strip_unneeded(kept: list[bpy.types.Material]) -> None:
    """Remove every datablock that the kept materials do not use."""
    for collection in (bpy.data.objects, bpy.data.collections, bpy.data.worlds, bpy.data.texts):
        for item in list(collection):
            collection.remove(item)
    for material in list(bpy.data.materials):
        if material not in kept:
            bpy.data.materials.remove(material)
    # Appended helpers carry fake users and asset marks which would protect them from the purge.
    for item in list(bpy.data.user_map()):
        if isinstance(
            item,
            (
                bpy.types.Material,
                bpy.types.Scene,
                bpy.types.WindowManager,
                bpy.types.Screen,
                bpy.types.WorkSpace,
                bpy.types.Library,
            ),
        ):
            continue
        if item.asset_data is not None:
            item.asset_clear()
        item.use_fake_user = False
    bpy.data.orphans_purge(do_recursive=True)
    linked = sorted(item.name for item in bpy.data.user_map() if item.library)
    if linked:
        print(f"[materials] warning: linked datablocks remain: {linked}")


def forget_local_paths(kept: dict[str, bpy.types.Material]) -> None:
    """Keep absolute paths of this computer out of the saved file.

    Appended datablocks remember the file they came from (``library_weak_reference``, read only); a copy does not.
    """
    appended = [item for item in bpy.data.user_map() if getattr(item, "library_weak_reference", None)]
    for item in appended:
        name, fake_user = item.name, item.use_fake_user
        duplicate = item.copy()
        item.user_remap(duplicate)
        bpy.data.batch_remove([item])
        duplicate.name = name
        duplicate.use_fake_user = fake_user
    for label in kept:
        kept[label] = bpy.data.materials[PREFIX + label]
    # The file browsers of the factory screens point into the user's home directory.
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    # Fixed size buffer: overwrite all of it first, or the old path stays behind the terminator.
                    space.params.directory = b"/" * 1000
                    space.params.directory = b"//"


def emission_material(name: str, value: float) -> bpy.types.Material:
    """Create a plain grey or white emission material."""
    material = bpy.data.materials.new(name)
    tree = material.node_tree
    tree.nodes.clear()
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (value, value, value, 1.0)
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return material


def build_world() -> bpy.types.World:
    """Create a world lit by a sky texture, or by a vertical gradient if no sky node is available."""
    world = bpy.data.worlds.new("sheet world")
    tree = world.node_tree
    tree.nodes.clear()
    background = tree.nodes.new("ShaderNodeBackground")
    output = tree.nodes.new("ShaderNodeOutputWorld")
    tree.links.new(background.outputs["Background"], output.inputs["Surface"])
    try:
        sky = tree.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "PREETHAM"
        sky.sun_direction = (-0.4, -0.6, 0.7)
        sky.turbidity = 3.0
        # Mostly desaturated, so that the sky does not tint the metals.
        neutral = tree.nodes.new("ShaderNodeHueSaturation")
        neutral.inputs["Saturation"].default_value = 0.25
        tree.links.new(sky.outputs["Color"], neutral.inputs["Color"])
        # The sky is black below the horizon; a floor tone keeps downward reflections readable.
        floor = tree.nodes.new("ShaderNodeMix")
        floor.data_type = "RGBA"
        floor.blend_type = "ADD"
        floor.inputs["Factor"].default_value = 1.0
        floor.inputs["B"].default_value = (0.12, 0.12, 0.12, 1.0)
        tree.links.new(neutral.outputs["Color"], floor.inputs["A"])
        tree.links.new(floor.outputs["Result"], background.inputs["Color"])
        background.inputs["Strength"].default_value = 0.8
    except RuntimeError:
        coordinates = tree.nodes.new("ShaderNodeTexCoord")
        separate = tree.nodes.new("ShaderNodeSeparateXYZ")
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.05, 0.05, 0.05, 1.0)
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        tree.links.new(coordinates.outputs["Generated"], separate.inputs["Vector"])
        tree.links.new(separate.outputs["Z"], ramp.inputs["Fac"])
        tree.links.new(ramp.outputs["Color"], background.inputs["Color"])
    return world


def add_object(scene: bpy.types.Scene, name: str, data: bpy.types.ID | None) -> bpy.types.Object:
    """Create an object and link it into the scene."""
    item = bpy.data.objects.new(name, data)
    scene.collection.objects.link(item)
    return item


def add_text(scene: bpy.types.Scene, body: str, size: float, material: bpy.types.Material) -> bpy.types.Object:
    """Create a centred font object carrying ``material``."""
    curve = bpy.data.curves.new(body, type="FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.materials.append(material)
    return add_object(scene, body, curve)


def build_stage() -> bpy.types.Scene:
    """Set up camera, lights, backdrop and render settings. The camera looks along +Y."""
    scene = bpy.context.scene
    engines = [item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    scene.render.resolution_x, scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.world = build_world()

    camera = bpy.data.cameras.new("sheet camera")
    camera.type = "ORTHO"
    camera.ortho_scale = CELL_WIDTH * SHEET_COLUMNS
    eye = add_object(scene, "sheet camera", camera)
    eye.location = (0.0, -20.0, 0.0)
    eye.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.camera = eye

    sun = bpy.data.lights.new("sheet sun", type="SUN")
    sun.energy = 2.0
    sun.angle = math.radians(10.0)
    add_object(scene, "sheet sun", sun).rotation_euler = (math.radians(45.0), 0.0, math.radians(-35.0))
    # Two soft boxes in front give metals and glossy paint a defined reflection.
    for index, (x, z, energy) in enumerate(((-6.0, 3.0, 150.0), (7.0, -1.0, 80.0))):
        light = bpy.data.lights.new(f"sheet area {index}", type="AREA")
        light.energy = energy
        light.size = 4.0
        area = add_object(scene, light.name, light)
        area.location = (x, -5.0, z)
        area.rotation_euler = (-area.location).to_track_quat("-Z", "Y").to_euler()

    backdrop = bpy.data.meshes.new("sheet backdrop")
    backdrop.from_pydata([(-12, 0, -8), (12, 0, -8), (12, 0, 8), (-12, 0, 8)], [], [(0, 1, 2, 3)])
    backdrop.materials.append(emission_material("sheet backdrop", 0.025))
    add_object(scene, "sheet backdrop", backdrop).location.y = 1.0
    # Thin stripes behind the samples make transparency and refraction visible.
    stripe = bpy.data.meshes.new("sheet stripe")
    stripe.from_pydata([(-12, 0, -0.03), (12, 0, -0.03), (12, 0, 0.03), (-12, 0, 0.03)], [], [(0, 1, 2, 3)])
    stripe.materials.append(emission_material("sheet stripe", 0.12))
    for index in range(-14, 15):
        item = add_object(scene, f"sheet stripe {index}", stripe)
        item.location = (0.0, 0.9, index * 0.29)
        item.rotation_euler = (0.0, math.radians(8.0), 0.0)
    return scene


def render_sheets(
    directory: Path, report: list[dict[str, Any]], kept: dict[str, bpy.types.Material]
) -> dict[str, list[str]]:
    """Render the kept materials, 20 per sheet, ordered by category then selection order."""
    directory.mkdir(parents=True, exist_ok=True)
    categories = list(dict.fromkeys(entry["category"] for entry in report))
    names = [
        entry["name"]
        for entry in sorted(report, key=lambda item: categories.index(item["category"]))
        if entry["status"] == "ok"
    ]
    if not names:
        return {}
    scene = build_stage()
    white = emission_material("sheet label", 0.8)
    # Upright text, turned to show one side and tipped to show the top edge.
    orientation = (
        Matrix.Rotation(math.radians(14.0), 4, "X")
        @ Matrix.Rotation(math.radians(30.0), 4, "Z")
        @ Matrix.Rotation(math.radians(90.0), 4, "X")
    ).to_euler()
    per_sheet = SHEET_COLUMNS * SHEET_ROWS
    sheets: dict[str, list[str]] = {}
    for number, start in enumerate(range(0, len(names), per_sheet), start=1):
        batch = names[start : start + per_sheet]
        objects = []
        for position, name in enumerate(batch):
            row, column = divmod(position, SHEET_COLUMNS)
            x = (column - (SHEET_COLUMNS - 1) / 2) * CELL_WIDTH
            z = ((SHEET_ROWS - 1) / 2 - row) * CELL_HEIGHT
            sample = add_text(scene, "Ag", 1.0, kept[name])
            sample.data.extrude = 0.12
            sample.data.bevel_depth = 0.03
            sample.data.bevel_resolution = 3
            sample.location = (x, 0.0, z + 0.14)
            sample.rotation_euler = orientation
            label = add_text(scene, name, 0.13, white)
            label.location = (x, -0.5, z - 0.54)
            label.rotation_euler = (math.radians(90.0), 0.0, 0.0)
            objects += [sample, label]
        filename = f"sheet_{number:02d}.png"
        scene.render.filepath = str(directory / filename)
        bpy.ops.render.render(write_still=True)
        sheets[filename] = batch
        for item in objects:
            curve = item.data
            bpy.data.objects.remove(item)
            bpy.data.curves.remove(curve)
    return sheets


def library_index(report: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The entries of library.json, in selection order."""
    return [
        {**{key: entry[prop] for key, prop in INDEX_KEYS.items()}, "changed": entry.get("easytext_changed", "")}
        for entry in report
    ]


def write_index(entries: list[dict[str, str]]) -> None:
    """Write library.json and CREDITS.md."""
    text = json.dumps({"materials": entries}, indent=2, ensure_ascii=False) + "\n"
    (MATERIAL_DIR / "library.json").write_text(text, encoding="utf-8", newline="\n")
    lines = [
        "# Materials bundled with Easy Text",
        "",
        CREDITS_INTRO,
        "",
        "| Material | Category | Project | Licence | Commit | Original name | Changed |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {e['name']} | {e['category']} | [{e['toolset']}]({e['repo']}) | {e['licence']} | {e['commit']} "
        f"| {e['source_name']} | {e['changed']} |"
        for e in entries
    ]
    (MATERIAL_DIR / "CREDITS.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def licence_folders(collection: Path, selection: list[dict[str, str]]) -> dict[str, Path]:
    """Map every toolset of the selection to the folder with its licence texts."""
    folders = {row["toolset"]: collection / "library" / row["pot"] / "licenses" / row["toolset"] for row in selection}
    empty = [str(folder) for folder in folders.values() if not folder.is_dir() or not any(folder.iterdir())]
    if empty:
        raise FileNotFoundError(f"licence folders missing or empty: {empty}")
    return folders


def copy_licences(folders: dict[str, Path]) -> None:
    """Replace assets/materials/licenses/<toolset>/ with the collection's licence texts."""
    for toolset, folder in folders.items():
        target = MATERIAL_DIR / "licenses" / toolset
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(folder, target)


def main() -> int:
    """Build the material library with its index, credits and licence texts."""
    source = os.environ.get("EASYTEXT_COLLECTION", "")
    if not source or not Path(source).is_dir():
        print(f"[materials] set EASYTEXT_COLLECTION to the toolset collection folder (now: {source!r})")
        return 1
    collection = Path(source).resolve()
    selection = read_selection(SELECTION_FILE)
    folders = licence_folders(collection, selection)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    report, kept = import_materials(collection, selection)
    counts = {status: sum(entry["status"] == status for entry in report) for status in ("ok", "missing", "rejected")}
    print(f"[materials] {counts['ok']} ok, {counts['missing']} missing, {counts['rejected']} rejected")
    if counts["ok"] != len(selection):
        for entry in report:
            if entry["status"] != "ok":
                print(f"[materials] {entry['status']}: {entry['name']} ({entry['toolset']}): {entry['reason']}")
        print("[materials] no library file written")
        return 1
    strip_unneeded(list(kept.values()))
    forget_local_paths(kept)
    bpy.ops.wm.save_as_mainfile(filepath=str(LIBRARY_FILE), compress=True)
    write_index(library_index(report))
    copy_licences(folders)
    size = LIBRARY_FILE.stat().st_size / 1e6
    print(f"[materials] -> {LIBRARY_FILE.relative_to(paths.ROOT).as_posix()} ({size:.1f} MB)")
    sheets = os.environ.get("EASYTEXT_MATERIAL_SHEETS")
    if sheets:  # rendered after saving: the stage is not part of the library
        render_sheets(Path(sheets).resolve(), report, kept)
    return 0


if __name__ == "__main__":
    sys.exit(main())
