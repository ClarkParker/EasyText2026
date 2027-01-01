"""Compare the meshes of a fixed set of texts between two builds by shape, not by the order of the points.

Run inside Blender: tools/blender_run.py -- shape_check, on the built assets/easytext_v3.blend.

  EASYTEXT_SHAPE          record writes the reference; compare (the default) compares the build against it
  EASYTEXT_SHAPE_DIR      folder of the reference (default dist/shape-ref under the repository root)
  EASYTEXT_SHAPE_NUDGE    1: add 0.001 to Depth in every case (self-test: the check must report it)
                          2: swap et_pivot and et_line_index of the first two letters of what was measured
  EASYTEXT_SHAPE_SHUFFLE  1: permute vertices, faces and corners of what was measured (self-test: no difference)

Strict cases compare counts, areas, bounds, letters and their attribute values, sharp edges, material slots,
attribute layout and the nearest distances between the two sets of vertices and of (u, v, face group) corners. The
others (the Grid fill) compare bounds, the areas per face group and the number of letters; what else differs is
printed as information and does not fail the run.
"""

import json
import os
from pathlib import Path

import numpy as np

from . import paths, rigs
from .proto_check import _mesh, _positions, _text_object, _values

PLAIN = "Easy Text"
ACCENTS = "öÄ€&@ iij%"
TWO_LINES = "AV To."
REPEAT = "Hello Bello"  # l four times, e and o twice: the glyph cache builds five of its ten letters
CREDITS = "\n".join(
    (
        "DIRECTED BY",
        "ALEX MUSTERMANN",
        "WRITTEN BY",
        "SAM BEISPIEL",
        "PRODUCED BY",
        "KIM EXAMPLE",
        "DIRECTOR OF PHOTOGRAPHY",
        "ROBIN SAMPLE",
        "EDITED BY",
        "CHRIS MUSTER",
        "MUSIC BY",
        "PAT NIEMAND",
    )
)
BEVEL = {"Bevel": True}
MOTION = {
    "Bevel": True,
    "Animate": True,
    "Start": 1,
    "Duration": 20,
    "Stagger": 0.5,
    "Offset": (0.0, 0.0, 0.5),
    "Rotation": (0.0, 0.0, 1.0),
    "Scale": (0.5, 0.5, 0.5),
}

# id, text, settings, frames, strict
CASES = (
    ("plain", PLAIN, {}, (1,), True),
    ("bevel", PLAIN, {**BEVEL, "Bevel Width": 0.01, "Segments": 3}, (1,), True),
    ("bevel_wide", PLAIN, {**BEVEL, "Bevel Width": 0.03, "Segments": 6}, (1,), True),
    ("profile", PLAIN, {**BEVEL, "Profile Type": "Chamfer"}, (1,), True),
    ("two_lines", TWO_LINES, {"Line 2": "Line two", **BEVEL}, (1,), True),
    ("accents", ACCENTS, BEVEL, (1,), True),
    ("repeats", "AAAA BBBB AAAA", BEVEL, (1,), True),
    ("credits", CREDITS, BEVEL, (1,), True),
    ("credits_plain", CREDITS, {}, (1,), True),
    ("triangles", PLAIN, {"Fill Mode": "Triangles", **BEVEL}, (1,), True),
    ("grid", PLAIN, {"Fill Mode": "Grid", **BEVEL}, (1,), False),
    ("grid_plain", PLAIN, {"Fill Mode": "Grid"}, (1,), False),
    ("nonzero", "öÄ€&@", {"Fill Rule": "Non-Zero", **BEVEL}, (1,), True),
    ("flat", PLAIN, {"Depth": 0.0}, (1,), True),
    ("uv_units", PLAIN, {**BEVEL, "Normalize to Text": False, "UV Scale": 2.0}, (1,), True),
    ("no_uv", PLAIN, {"UV": False}, (1,), True),
    ("plate", PLAIN, {**BEVEL, "Plate": True}, (1,), True),
    ("spacing", PLAIN, {"Character Spacing": 0.8, **BEVEL}, (1,), True),
    ("box", CREDITS, {"Box Width": 2.0, "Overflow": "Scale To Fit", **BEVEL}, (1,), True),
    ("align", TWO_LINES, {"Line 2": "Line two", "Align X": "Center", "Size": 0.5}, (1,), True),
    ("motion", PLAIN, MOTION, (1, 10, 30), True),
    # the same settings on texts that repeat glyphs: there the chain builds each glyph once (glyph_cache)
    ("r_plain", REPEAT, {}, (1,), True),
    ("r_bevel", REPEAT, {**BEVEL, "Bevel Width": 0.01, "Segments": 3}, (1,), True),
    ("r_bevel_wide", REPEAT, {**BEVEL, "Bevel Width": 0.03, "Segments": 6}, (1,), True),
    ("r_profile", REPEAT, {**BEVEL, "Profile Type": "Chamfer"}, (1,), True),
    ("r_triangles", REPEAT, {"Fill Mode": "Triangles", **BEVEL}, (1,), True),
    ("r_grid", REPEAT, {"Fill Mode": "Grid", **BEVEL}, (1,), False),
    ("r_nonzero", "öÄÄö€&@@", {"Fill Rule": "Non-Zero", **BEVEL}, (1,), True),
    ("r_flat", REPEAT, {"Depth": 0.0}, (1,), True),
    ("r_uv_units", REPEAT, {**BEVEL, "Normalize to Text": False, "UV Scale": 2.0}, (1,), True),
    ("r_no_uv", REPEAT, {"UV": False}, (1,), True),
    ("r_plate", REPEAT, {**BEVEL, "Plate": True}, (1,), True),
    ("r_tight", REPEAT, {"Character Spacing": 0.8, **BEVEL}, (1,), True),
    ("r_overlap", REPEAT, {"Character Spacing": 0.5, **BEVEL}, (1,), True),
    ("r_wide", REPEAT, {"Character Spacing": 1.6, **BEVEL}, (1,), True),
    ("r_pivot", REPEAT, {"Pivot": "Bottom Left", **BEVEL}, (1,), True),
    ("r_align", REPEAT, {"Line 2": "Yellow Jello", "Align X": "Right", "Align Y": "Bottom", "Size": 0.5}, (1,), True),
    (
        "r_layer_hue",
        CREDITS,
        {"Layer 1": True, "Layer 1 Mode": "Random Hue", "Layer 1 Rule": "Every Letter"},
        (1,),
        True,
    ),
    (
        "r_layer_word",
        CREDITS,
        {"Layer 1": True, "Layer 1 Mode": "Gradient", "Layer 1 Rule": "Every Nth Word"},
        (1,),
        True,
    ),
    ("r_motion", REPEAT, MOTION, (1, 10, 30), True),
)

NUDGE = 0.001
AREA_REL, LOOSE_AREA_REL = 1e-4, 1e-3
BOUNDS_TOL, LOOSE_BOUNDS_TOL = 1e-5, 1e-4
CENTROID_TOL = 1e-5
PIVOT_TOL = WEIGHT_TOL = 1e-5
SHARP_REL = 1e-4
LETTER_VALUES = ("et_char_index", "et_word_index", "et_line_index")  # one integer per letter
POINT_VALUES = (*LETTER_VALUES, "et_pivot", "et_weight")
# A letter is built in a cell of the glyph cache and no longer where it stands, so rounding differs from the
# build before it: up to 6e-5 at sharp corners (0.1 % of the vertices), up to 1e-4 in a UV map of scale 2.
VERTEX_TOL = 1e-4
CORNER_TOL = 2e-4
GROUP_SCALE = 10.0  # corners of different face groups are never near each other


def _measure(mesh) -> dict:
    """The mesh as plain arrays. What depends on the order of a face's corners (areas) is taken here."""
    uv = mesh.attributes.get("UVMap")
    uvs = np.array([d.vector for d in uv.data], dtype=np.float64).reshape(-1, 2) if uv else None
    face_uv_area = np.zeros(len(mesh.polygons))
    corner_face = np.zeros(len(mesh.loops), dtype=np.int64)
    for poly in mesh.polygons:
        corners = list(poly.loop_indices)
        corner_face[corners] = poly.index
        if uvs is not None:
            u, v = uvs[corners, 0], uvs[corners, 1]
            face_uv_area[poly.index] = abs(np.dot(u, np.roll(v, -1)) - np.dot(v, np.roll(u, -1))) / 2
    positions = np.array(_positions(mesh), dtype=np.float32).reshape(-1, 3)
    sharp = None
    if "sharp_edge" in mesh.attributes:
        ends = np.array([e.vertices[:] for e in mesh.edges], dtype=np.int64).reshape(-1, 2)
        ends = ends[np.array(_values(mesh, "sharp_edge"), dtype=bool)]
        length = np.linalg.norm(positions[ends[:, 0]].astype(np.float64) - positions[ends[:, 1]], axis=1).sum()
        sharp = {"edges": len(ends), "length": float(length)}
    return {
        **{name: np.array(_values(mesh, name)) if name in mesh.attributes else None for name in POINT_VALUES},
        "sharp": sharp,
        "material_names": [m.name if m else None for m in mesh.materials],
        "positions": positions,
        "letter": np.array(_values(mesh, "et_letter_index"), dtype=np.int64),
        "edges": len(mesh.edges),
        "face_area": np.array([p.area for p in mesh.polygons], dtype=np.float64),
        "face_uv_area": face_uv_area,
        "face_group": np.array(_values(mesh, "et_face_group"), dtype=np.int64),
        "face_material": np.array([p.material_index for p in mesh.polygons], dtype=np.int64),
        "corner_face": corner_face,
        "corner_vertex": np.array([loop.vertex_index for loop in mesh.loops], dtype=np.int64),
        "corner_uv": uvs,
        "attributes": sorted([a.name, a.domain, a.data_type] for a in mesh.attributes if not a.name.startswith(".")),
    }


def _shuffle(raw: dict) -> dict:
    """The same mesh with vertices, faces and corners in another order; every element keeps its own values."""
    rng = np.random.default_rng(0)
    vertices = rng.permutation(len(raw["positions"]))  # new index -> old index
    faces = rng.permutation(len(raw["face_area"]))
    corners = rng.permutation(len(raw["corner_face"]))
    out = dict(raw)
    for key in ("positions", "letter", *POINT_VALUES):
        if raw[key] is not None:
            out[key] = raw[key][vertices]
    for key in ("face_area", "face_uv_area", "face_group", "face_material"):
        out[key] = raw[key][faces]
    out["corner_vertex"] = np.argsort(vertices)[raw["corner_vertex"]][corners]
    out["corner_face"] = np.argsort(faces)[raw["corner_face"]][corners]
    if raw["corner_uv"] is not None:
        out["corner_uv"] = raw["corner_uv"][corners]
    return out


def _swap(raw: dict) -> dict:
    """The first two letters trade their et_pivot and et_line_index."""
    letters = np.unique(raw["letter"][raw["letter"] >= 0])
    if len(letters) < 2:
        return raw
    first, second = (raw["letter"] == letter for letter in letters[:2])
    out = dict(raw)
    for key in ("et_pivot", "et_line_index"):
        if raw[key] is not None:
            out[key] = raw[key].copy()
            out[key][first] = raw[key][second][0]
            out[key][second] = raw[key][first][0]
    return out


def _letter_values(raw: dict, own) -> dict:
    """The attribute values of one letter's vertices; None where the mesh has no such attribute."""
    values = {name: None if raw[name] is None else np.unique(raw[name][own]).tolist() for name in LETTER_VALUES}
    pivot, weight = raw["et_pivot"], raw["et_weight"]
    values["et_pivot"] = None if pivot is None else [pivot[own].min(axis=0).tolist(), pivot[own].max(axis=0).tolist()]
    if weight is not None:
        weight = weight[own].astype(np.float64)
        weight = [float(weight.min()), float(weight.max()), float(weight.mean())]
    values["et_weight"] = weight
    return values


def _by_value(values, areas) -> dict:
    """Count and summed area of the faces per value (string keys, as JSON has them)."""
    return {
        str(v): {"faces": int((values == v).sum()), "area": float(areas[values == v].sum())} for v in np.unique(values)
    }


def _summarise(raw: dict) -> tuple[dict, np.ndarray, np.ndarray]:
    """The numbers of one evaluation, its vertex positions and its (u, v, face group) corners."""
    positions, groups = raw["positions"], raw["face_group"]
    face_letter = np.full(len(raw["face_area"]), -1, dtype=np.int64)
    face_letter[raw["corner_face"]] = raw["letter"][raw["corner_vertex"]]
    letters = {}
    for letter in np.unique(raw["letter"]):
        own = raw["letter"] == letter
        letters[str(letter)] = {
            "vertices": int(own.sum()),
            "faces": int((face_letter == letter).sum()),
            "area": float(raw["face_area"][face_letter == letter].sum()),
            "centroid": positions[own].astype(np.float64).mean(axis=0).tolist(),
            **_letter_values(raw, own),
        }
    corners = np.zeros((0, 3), dtype=np.float32)
    uv_groups = {}
    if raw["corner_uv"] is not None:
        corner_group = groups[raw["corner_face"]]
        corners = np.column_stack((raw["corner_uv"], corner_group)).astype(np.float32)
        for group in np.unique(corner_group):
            own = raw["corner_uv"][corner_group == group]
            uv_groups[str(group)] = {
                "min": own.min(axis=0).tolist(),
                "max": own.max(axis=0).tolist(),
                "area": float(raw["face_uv_area"][groups == group].sum()),
            }
    names = raw["material_names"]
    face_name = np.array([str(names[i] if i < len(names) else None) for i in raw["face_material"]])
    summary = {
        "vertices": len(positions),
        "edges": raw["edges"],
        "faces": len(raw["face_area"]),
        "face_groups": _by_value(groups, raw["face_area"]),
        "materials": _by_value(raw["face_material"], raw["face_area"]),
        "material_names": names,
        "materials_by_name": _by_value(face_name, raw["face_area"]),
        "sharp": raw["sharp"],
        "bounds": [positions.min(axis=0).tolist(), positions.max(axis=0).tolist()],
        "letters": letters,
        "uv": uv_groups,
        "attributes": raw["attributes"],
    }
    return summary, positions, corners


def _area_differs(a: float, b: float, rel: float) -> bool:
    return abs(a - b) > rel * max(abs(a), abs(b)) + 1e-12


def _compare_faces(what: str, ref: dict, new: dict, rel: float) -> list[str]:
    found = []
    for key in sorted(ref.keys() | new.keys()):
        a, b = (side.get(key, {"faces": 0, "area": 0.0}) for side in (ref, new))
        if a["faces"] != b["faces"]:
            found.append(f"{what} {key}: faces {a['faces']} -> {b['faces']}")
        if _area_differs(a["area"], b["area"], rel):
            found.append(f"{what} {key}: area {a['area']:.7g} -> {b['area']:.7g}")
    return found


def _compare_bounds(ref: dict, new: dict, tol: float) -> list[str]:
    off = float(np.abs(np.subtract(ref["bounds"], new["bounds"])).max())
    return [f"bounds off by {off:.3g}"] if off > tol else []


def _values_differ(a, b, tol: float) -> bool:
    """Two recorded values of an attribute; None (absent) equals only None."""
    if a is None or b is None:
        return a is not b
    return np.shape(a) != np.shape(b) or bool(np.abs(np.subtract(a, b)).max() > tol)


def _compare_sharp(ref, new) -> list[str]:
    if ref is None or new is None:
        return [] if ref is new else [f"sharp_edge present {ref is not None} -> {new is not None}"]
    if ref["edges"] != new["edges"] or _area_differs(ref["length"], new["length"], SHARP_REL):
        return [f"sharp edges {ref['edges']} ({ref['length']:.7g}) -> {new['edges']} ({new['length']:.7g})"]
    return []


def _compare_letters(ref: dict, new: dict) -> list[str]:
    if ref.keys() != new.keys():
        return [f"letters {len(ref)} -> {len(new)}"]
    wrong = {name: [] for name in ("vertex count", "face count", "area", "centroid", *POINT_VALUES)}
    for key, a in ref.items():
        b = new[key]
        if a["vertices"] != b["vertices"]:
            wrong["vertex count"].append(key)
        if a["faces"] != b["faces"]:
            wrong["face count"].append(key)
        if _area_differs(a["area"], b["area"], AREA_REL):
            wrong["area"].append(key)
        if np.abs(np.subtract(a["centroid"], b["centroid"])).max() > CENTROID_TOL:
            wrong["centroid"].append(key)
        for name in LETTER_VALUES:
            if a[name] != b[name]:
                wrong[name].append(key)
        for name, tol in (("et_pivot", PIVOT_TOL), ("et_weight", WEIGHT_TOL)):
            if _values_differ(a[name], b[name], tol):
                wrong[name].append(key)
    return [f"{len(keys)} letters differ in {what} (first {keys[0]})" for what, keys in wrong.items() if keys]


def _nearest(what: str, a: np.ndarray, b: np.ndarray, tol: float) -> list[str]:
    """Largest distance from a point of one set to the nearest point of the other, in both directions."""
    from mathutils.kdtree import KDTree

    if not len(a) or not len(b):
        return [] if len(a) == len(b) else [f"{what}: {len(a)} -> {len(b)} points"]
    found = []
    for label, source, target in (("reference to build", a, b), ("build to reference", b, a)):
        target = np.unique(target, axis=0)
        tree = KDTree(len(target))
        for i, point in enumerate(target.tolist()):
            tree.insert(point, i)
        tree.balance()
        points, counts = np.unique(source, axis=0, return_counts=True)
        distances = np.array([tree.find(point)[2] for point in points.tolist()])
        if distances.max() > tol:
            share = counts[distances > tol].sum() / len(source)
            found.append(f"{what} {label}: up to {distances.max():.3g} off, {share:.1%} above {tol:g}")
    return found


# A letter is the same wherever it stands: the glyph cache builds every glyph on its own. So the letters of a
# text with tight spacing, where they overlap, have the shape they have with room around them.
PAIRS = (("r_tight", "r_wide"), ("r_overlap", "r_wide"))


def _own_shapes(raw: dict) -> dict:
    """The vertices of every letter, measured from the letter's pivot."""
    pivot = np.asarray(raw["et_pivot"], dtype=np.float64).reshape(-1, 3)
    letters = raw["letter"]
    return {int(i): raw["positions"][letters == i].astype(np.float64) - pivot[letters == i] for i in np.unique(letters)}


def _compare_pair(one: dict, other: dict) -> list[str]:
    a, b = _own_shapes(one), _own_shapes(other)
    if a.keys() != b.keys():
        return [f"letters {len(a)} -> {len(b)}"]
    wrong = [letter for letter in a if _nearest("letter", b[letter], a[letter], VERTEX_TOL)]
    return [f"{len(wrong)} letters differ in their own shape (first {wrong[0]})"] if wrong else []


def _compare(ref, new, strict: bool) -> tuple[list[str], list[str]]:
    """(differences, information) between two (summary, positions, corners)."""
    (a, positions_a, corners_a), (b, positions_b, corners_b) = ref, new
    counts = [f"{key} {a[key]} -> {b[key]}" for key in ("vertices", "edges", "faces") if a[key] != b[key]]
    materials = _compare_faces("material", a["materials"], b["materials"], AREA_REL)
    layout = []
    if a["attributes"] != b["attributes"]:
        gone = [x for x in a["attributes"] if x not in b["attributes"]]
        added = [x for x in b["attributes"] if x not in a["attributes"]]
        layout.append(f"attributes gone {gone}, new {added}")
    scale = np.array((1.0, 1.0, GROUP_SCALE), dtype=np.float32)
    distances = _nearest("vertices", positions_a, positions_b, VERTEX_TOL)
    distances += _nearest("uv corners", corners_a * scale, corners_b * scale, CORNER_TOL)
    if strict:
        found = counts + _compare_faces("face group", a["face_groups"], b["face_groups"], AREA_REL) + materials
        found += _compare_bounds(a, b, BOUNDS_TOL) + _compare_letters(a["letters"], b["letters"])
        if a["material_names"] != b["material_names"]:
            found.append(f"material slots {a['material_names']} -> {b['material_names']}")
        found += _compare_faces("material name", a["materials_by_name"], b["materials_by_name"], AREA_REL)
        found += _compare_sharp(a["sharp"], b["sharp"])
        return found + layout + distances, []
    found = _compare_bounds(a, b, LOOSE_BOUNDS_TOL)
    groups_a, groups_b = a["face_groups"], b["face_groups"]
    for key in sorted(groups_a.keys() | groups_b.keys()):
        x, y = (side.get(key, {}).get("area", 0.0) for side in (groups_a, groups_b))
        if _area_differs(x, y, LOOSE_AREA_REL):
            found.append(f"face group {key}: area {x:.7g} -> {y:.7g}")
    if len(a["letters"]) != len(b["letters"]):
        found.append(f"letters {len(a['letters'])} -> {len(b['letters'])}")
    return found, counts + materials + layout + distances


def _evaluate_case(text: str, settings: dict, frame: int) -> dict:
    """The measured mesh of one case as a user gets it (no helper attributes)."""
    import bpy

    ob = _text_object({"Text": text, **settings})
    mod = ob.modifiers["Text"]
    if os.environ.get("EASYTEXT_SHAPE_NUDGE") == "1":
        rigs.set_modifier_input(mod, "Depth", rigs.get_modifier_input(mod, "Depth") + NUDGE)
    bpy.context.scene.frame_set(frame)
    geo, mesh = _mesh(ob)  # keep the geometry set alive while reading
    if mesh is None or not len(mesh.vertices):
        raise RuntimeError(f"no mesh for {text!r} with {settings}")
    raw = _measure(mesh)
    data = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(data)
    return raw


def main() -> int:
    import bpy

    mode = os.environ.get("EASYTEXT_SHAPE") or "compare"
    folder = Path(os.environ.get("EASYTEXT_SHAPE_DIR") or paths.ROOT / "dist" / "shape-ref")
    summary_file = folder / "summary.json"
    if mode not in ("record", "compare"):
        print(f"[shape] EASYTEXT_SHAPE is {mode!r}: use record or compare")
        return 1
    if mode == "compare" and not summary_file.is_file():
        print(f"[shape] no reference in {folder}: run with EASYTEXT_SHAPE=record on the reference build first")
        return 1
    reference = json.loads(summary_file.read_text(encoding="utf-8")) if mode == "compare" else {}
    folder.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(paths.BLEND_FILE))
    total = differ = failed = 0
    paired = {}
    for case, text, settings, frames, strict in CASES:
        for frame in frames:
            key = f"{case}_f{frame}"
            label = f"[shape] {case} f{frame}:"
            files = folder / f"{key}_positions.npy", folder / f"{key}_corners.npy"
            raw = _evaluate_case(text, settings, frame)
            if frame == frames[0] and any(case in pair for pair in PAIRS):
                paired[case] = raw
            if os.environ.get("EASYTEXT_SHAPE_NUDGE") == "2":
                raw = _swap(raw)
            if os.environ.get("EASYTEXT_SHAPE_SHUFFLE") == "1":
                raw = _shuffle(raw)
            summary, positions, corners = _summarise(raw)
            total += 1
            if mode == "record":
                reference[key] = summary
                np.save(files[0], positions)
                np.save(files[1], corners)
                print(f"{label} recorded {summary['vertices']} vertices, {summary['faces']} faces")
                continue
            if key in reference and all(f.is_file() for f in files):
                old = (reference[key], np.load(files[0]), np.load(files[1]))
                found, info = _compare(old, (summary, positions, corners), strict)
            else:
                found, info, strict = [f"no reference for this case in {folder}"], [], True
            print(f"{label} {'DIFF ' + '; '.join(found) if found else 'PASS'}")
            if info:
                print(f"{label} information (not strict): {'; '.join(info)}")
            differ += bool(found)
            failed += bool(found) and strict
    for tight, wide in PAIRS:
        found = _compare_pair(paired[tight], paired[wide])
        print(f"[shape] {tight}, each letter as in {wide}: {'DIFF ' + '; '.join(found) if found else 'PASS'}")
        failed += bool(found) and mode == "compare"
    if mode == "record":
        summary_file.write_text(json.dumps(reference, indent=1), encoding="utf-8")
        print(f"[shape] {total} cases recorded in {folder}")
        return 0
    print(f"[shape] {total} cases, {differ} differ")
    return 1 if failed else 0
