"""Smoke test: load the built file, check the groups, evaluate the main group as a modifier."""

from __future__ import annotations

import hashlib
import math
import sys

from . import __version__, paths
from .core import DIGEST_KEY, VERSION_KEY
from .groups import et_animation, registry


def main() -> int:
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(paths.BLEND_FILE))
    errors: list[str] = []

    for name in registry.names():
        tree = bpy.data.node_groups.get(name)
        if tree is None:
            errors.append(f"missing group: {name}")
            continue
        for node in tree.nodes:
            if node.bl_idname == "NodeUndefined":
                errors.append(f"{name}: undefined node {node.name!r}")
        if tree.asset_data is None and not name.startswith("."):
            errors.append(f"{name}: not marked as asset")
        if tree.get(VERSION_KEY) != __version__:  # the add-on's update path reads it
            errors.append(f"{name}: version stamp {tree.get(VERSION_KEY)!r}, expected {__version__!r}")
    for tree in bpy.data.node_groups:  # the owner's modules ride along unmarked (order 26 b)
        if tree.name.startswith("FN ") and tree.asset_data is not None:
            errors.append(f"{tree.name}: a module copy marked as asset")
    for text in bpy.data.texts:  # the update path tells an edited note by it
        if text.get(DIGEST_KEY) != hashlib.sha256(text.as_string().encode("utf-8")).hexdigest():
            errors.append(f"note {text.name!r}: the digest does not match its wording")

    mesh = bpy.data.meshes.new("smoke")
    obj = bpy.data.objects.new("smoke", mesh)
    bpy.context.scene.collection.objects.link(obj)
    mod = obj.modifiers.new("EasyText", "NODES")
    mod.node_group = bpy.data.node_groups[registry.MAIN]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    evaluated = obj.evaluated_get(depsgraph)
    verts = len(evaluated.data.vertices)
    faces = len(evaluated.data.polygons)
    warnings = [(w.type, w.message) for w in getattr(mod, "node_warnings", [])]
    attrs = [a.name for a in evaluated.data.attributes if not a.name.startswith(".")]
    print(
        f"[smoke] {registry.MAIN}: {verts} Vertices, {faces} Faces, attributes {attrs}, warnings: {warnings or 'none'}"
    )
    if verts == 0:
        errors.append(f"{registry.MAIN} produces no geometry")
    if "UVMap" not in attrs:
        errors.append("UVMap missing")
    if any(w[0] == "ERROR" for w in warnings):
        errors.append(f"modifier reports errors: {warnings}")

    panel = bpy.data.objects.new("panel", None)
    bpy.context.scene.collection.objects.link(panel)
    pmod = panel.modifiers.new("EasyText", "NODES")
    pmod.node_group = bpy.data.node_groups[registry.PANEL]
    depsgraph.update()
    pgeo = panel.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry set alive while reading it
    pverts = len(pgeo.mesh.vertices) if pgeo.mesh else 0
    pwarn = [(w.type, w.message) for w in pmod.node_warnings]
    print(f"[smoke] {registry.PANEL}: {pverts} vertices, warnings: {pwarn or 'none'}")
    if pverts == 0:
        errors.append(f"{registry.PANEL} produces no geometry")

    # animation: with Animate on, the letters must move between two frames and the helper attributes must exist
    from .core import group_socket

    anim = bpy.data.node_groups[registry.PANEL].nodes["Animation"]
    group_socket(anim, "Animate").default_value = True
    group_socket(anim, "Keep Helper Attributes").default_value = True
    pmod.node_group = pmod.node_group  # re-evaluate with the new defaults
    panel.update_tag()
    bounds = []
    for frame in (1, 20):
        bpy.context.scene.frame_set(frame)
        depsgraph.update()
        geo = panel.evaluated_get(depsgraph).evaluated_geometry()
        if geo.mesh is None:
            errors.append(f"animation: no mesh at frame {frame}")
            break
        xs = [v.co.y for v in geo.mesh.vertices]
        bounds.append((round(min(xs), 4), round(max(xs), 4)))
        anim_attrs = {a.name for a in geo.mesh.attributes}
    kept = sorted(a for a in anim_attrs if a.startswith("et_"))
    print(f"[smoke] animation: y-bounds at frame 1 and 20 {bounds}, helper attributes kept: {kept}")
    if len(bounds) == 2 and bounds[0] == bounds[1]:
        errors.append("animation: letters do not move between frame 1 and 20")
    for attr in ("et_char_index", "et_word_index", "et_line_index", "et_pivot", "et_weight"):
        if attr not in anim_attrs:
            errors.append(f"animation: attribute {attr} missing on the mesh")

    # engine: order and stagger mode, selector, direction In and Out, every easing family

    def set_animation(**overrides):
        for name, value in {**base, **overrides}.items():
            group_socket(anim, name.replace("_", " ")).default_value = value
        pmod.node_group = pmod.node_group
        panel.update_tag()

    def letter_weights(frame):
        """et_weight of the first point of every letter, by character index."""
        bpy.context.scene.frame_set(frame)
        depsgraph.update()
        geo = panel.evaluated_get(depsgraph).evaluated_geometry()  # keep the geometry alive while reading
        emesh = geo.mesh
        chars = [d.value for d in emesh.attributes["et_char_index"].data]
        values = [d.value for d in emesh.attributes["et_weight"].data]
        per_letter = {}
        for char, value in zip(chars, values, strict=True):
            if char >= 0:
                per_letter.setdefault(char, value)
        return per_letter

    base = dict(
        Animate=True,
        Start=1,
        Duration=24,
        Stagger=0.0,
        Stagger_Mode="Frames per Element",
        Order="Left to Right",
        Basis="Letters",
        Easing="Linear",
        Ease_Direction="In",
        Direction="In",
        Loop="Once",
        Selector=False,
        Falloff="None",
        Hide_Before_Start=False,
    )
    set_animation(Order="Center Out", Stagger_Mode="Total Frames", Stagger=40.0)
    weights = letter_weights(21)
    first, last = min(weights), max(weights)
    middle = min(weights, key=lambda c: abs(c - (first + last) / 2))
    print(
        f"[smoke] engine: Center Out, Total Frames 40, frame 21: weight first {weights[first]:.2f}, "
        f"middle {weights[middle]:.2f}, last {weights[last]:.2f}"
    )
    if not (weights[middle] < weights[first] - 0.3 and weights[middle] < weights[last] - 0.3):
        errors.append("engine: with Center Out the middle letter is not ahead of the outer ones")
    set_animation(Selector=True, Range_Start=0.0, Range_End=0.5, Range_Offset=0.0, Shape="Square", Amount=1.0)
    weights = letter_weights(13)
    print(
        f"[smoke] engine: Selector Square 0..0.5, frame 13: weight first {weights[first]:.2f}, last {weights[last]:.2f}"
    )
    if abs(weights[first] - 0.5) > 0.06 or abs(weights[last]) > 1e-4:
        errors.append("engine: the selector does not limit the motion to the first half")
    # order 8: the six shapes at zero width (Range Start = Range End at a letter's position). Ramp Up over 0..1
    # reads every letter's position in the order: at frame 1 with Stagger 0 the weight is the selector's alone.
    set_animation(Selector=True, Range_Start=0.0, Range_End=1.0, Range_Offset=0.0, Shape="Ramp Up", Amount=1.0)
    positions = letter_weights(1)
    chosen = min(positions, key=lambda c: abs(positions[c] - 0.5))
    at = positions[chosen]
    expected = {  # shape: the letters that weigh 1 at zero width; every other letter weighs 0
        "Square": {chosen},
        "Triangle": {chosen},
        "Round": {chosen},
        "Smooth": {chosen},
        "Ramp Up": {c for c, p in positions.items() if p > at},
        "Ramp Down": {c for c, p in positions.items() if p <= at},
    }
    wrong = []
    for shape, letters in expected.items():
        set_animation(Selector=True, Range_Start=at, Range_End=at, Range_Offset=0.0, Shape=shape, Amount=1.0)
        weights = letter_weights(1)
        ones = {c for c, w in weights.items() if abs(w - 1.0) < 1e-4}
        zeros = {c for c, w in weights.items() if abs(w) < 1e-4}
        if ones != letters or zeros != set(weights) - letters:
            between = len(weights) - len(ones) - len(zeros)
            wrong.append(f"{shape} (1 at {sorted(ones)}, expected {sorted(letters)}; {between} between)")
    print(
        f"[smoke] engine: Selector at zero width, Start = End = position of letter {chosen} ({at:.3f}): Square, "
        f"Triangle, Round and Smooth select that letter alone, Ramp Up the {len(expected['Ramp Up'])} letters after "
        f"it, Ramp Down the {len(expected['Ramp Down'])} up to it; wrong: {wrong or 'none'}"
    )
    if wrong:
        errors.append("engine: selector shapes at zero width: " + ", ".join(wrong))
    set_animation(Direction="In and Out", Out_Start=60, Out_Length=1.0)
    rest, gone = letter_weights(40)[first], letter_weights(100)[first]
    print(f"[smoke] engine: In and Out, frame 40 weight {rest:.2f}, frame 100 weight {gone:.2f}")
    if abs(rest) > 1e-4 or abs(gone - 1.0) > 1e-4:
        errors.append("engine: In and Out does not rest between entrance and exit or does not leave")
    bad = []
    for easing in et_animation.EASINGS:
        set_animation(Ease_Direction="Out", Easing=easing)
        start, mid, end = (letter_weights(frame)[first] for frame in (1, 13, 30))
        if not (abs(start - 1.0) < 0.02 and abs(end) < 0.02 and -0.4 < mid < 1.4 and mid == mid):
            bad.append(f"{easing} ({start:.2f}, {mid:.2f}, {end:.2f})")
    print(
        f"[smoke] engine: {len(et_animation.EASINGS)} easing families checked at frames 1, 13, 30; "
        f"wrong: {bad or 'none'}"
    )
    if bad:
        errors.append("engine: easing families out of range: " + ", ".join(bad))

    # order 19: Loop and Ping-Pong wrap the unclamped time, so a delayed letter keeps its phase in every cycle.
    # Duration 10, Stagger 3 frames per letter, Linear easing: the weight is 1 - progress. At frame 2 the third
    # letter is at time -0.5 of a cycle; with the old clamp it stood still (weight 1) and frame 2 differed from
    # frame 12. Once keeps the clamp (weight 1 before the start). Every letter is checked against the closed form
    # at frame 2 and one period later.
    def expected_weight(mode, frame, rank):
        t = (frame - 1 - 3.0 * rank) / 10.0
        if mode == "Once":
            progress = min(max(t, 0.0), 1.0)
        elif mode == "Loop":
            progress = t - math.floor(t)
        else:  # Ping-Pong with scale 1, as the Math node computes it
            x = (t - 1.0) / 2.0
            progress = abs((x - math.floor(x)) * 2.0 - 1.0)
        return 1.0 - progress

    wrong = []
    for mode, period in (("Once", 10), ("Loop", 10), ("Ping-Pong", 20)):
        set_animation(Loop=mode, Duration=10, Stagger=3.0)
        for frame in (2, 9, 17):  # the last letter (character 8) starts at frame 25: all three lie before it
            now, later = letter_weights(frame), letter_weights(frame + period)
            for char in sorted(now):
                # the engine's rank in Left to Right order is the character index, the space included
                want = expected_weight(mode, frame, char)
                if abs(now[char] - want) > 0.02:
                    wrong.append(f"{mode} frame {frame} character {char}: {now[char]:.2f} not {want:.2f}")
                if mode != "Once" and abs(now[char] - later[char]) > 0.02:
                    wrong.append(
                        f"{mode} frame {frame} character {char}: {now[char]:.2f}, +{period}: {later[char]:.2f}"
                    )
    print(
        f"[smoke] engine: Once, Loop and Ping-Pong against the closed form at frames 2, 9, 17, and Loop / Ping-Pong "
        f"against one period later (10 / 20 frames), Duration 10, Stagger 3: wrong: {wrong[:3] or 'none'}"
    )
    if wrong:
        errors.append("engine: loop modes off the closed form or not periodic: " + "; ".join(wrong[:6]))

    # order 6: falloff from an object, with a feather and with Feather 0 (hard edge), the orders From Object and
    # Edges In, the stagger mode Fraction of Duration, and Combine Add / Subtract with the selector on
    def letter_pivots():
        bpy.context.scene.frame_set(1)
        depsgraph.update()
        geo = panel.evaluated_get(depsgraph).evaluated_geometry()
        emesh = geo.mesh
        chars = [d.value for d in emesh.attributes["et_char_index"].data]
        pivots = [d.vector.copy() for d in emesh.attributes["et_pivot"].data]
        per_letter = {}
        for char, pivot in zip(chars, pivots, strict=True):
            if char >= 0:
                per_letter.setdefault(char, pivot)
        return per_letter

    def near(value, expected, tolerance=0.02):
        return abs(value - expected) <= tolerance

    set_animation(Animate=False)  # the pivots at rest: the engine measures its falloff from them (on the output,
    pivots = letter_pivots()  # et_pivot sits where the animation has moved the letter, order 26)
    set_animation()
    letters = sorted(pivots)
    origin = bpy.data.objects.new("smoke origin", None)
    bpy.context.scene.collection.objects.link(origin)
    origin.location = pivots[letters[0]]  # at the first letter: its distance is 0
    group_socket(anim, "Origin").default_value = origin
    rel = {c: pivots[c] - pivots[letters[0]] for c in letters}
    metrics = {  # the distance each falloff shape measures (the Empty is not rotated: its X axis is X)
        "Linear": {c: rel[c].x for c in letters},
        "Sphere": {c: rel[c].length for c in letters},
        "Box": {c: max(abs(rel[c].x), abs(rel[c].y), abs(rel[c].z)) for c in letters},
    }

    def radius_between(metric, k):
        """A radius between the k-th and the (k+1)-th nearest letter, so no letter sits on the edge."""
        ordered = sorted(metric.values())
        return (ordered[k] + ordered[k + 1]) / 2

    for shape, metric in metrics.items():
        radius = radius_between(metric, len(letters) // 2 - 1)
        far = max(letters, key=metric.get)
        inside = {c for c in letters if metric[c] <= radius}
        set_animation(Falloff=shape, Radius=radius, Feather=radius / 2, Combine="Multiply")
        soft = letter_weights(1)
        set_animation(Falloff=shape, Radius=radius, Feather=0.0, Combine="Multiply")
        hard = letter_weights(1)
        wrong = [c for c in letters if not near(hard[c], 1.0 if c in inside else 0.0, 1e-4)]
        print(
            f"[smoke] engine: Falloff {shape} from the first letter, Radius {radius:.2f}: Feather {radius / 2:.2f}"
            f" gives first {soft[letters[0]]:.2f}, farthest {soft[far]:.2f}; Feather 0 gives 1 to the {len(inside)}"
            f" letters inside and 0 to the {len(letters) - len(inside)} outside, wrong: {wrong or 'none'}"
        )
        if not (near(soft[letters[0]], 1.0) and near(soft[far], 0.0)):
            errors.append(f"engine: Falloff {shape} with a feather does not fade from 1 at the origin to 0 far away")
        if wrong:
            errors.append(f"engine: Falloff {shape} with Feather 0 is not a hard edge at the radius")
    # From Object: the nearest letter starts first; Stagger 3 frames per element, Duration 10, frame 8 -> 0.3
    set_animation(Order="From Object", Stagger=3.0, Duration=10)
    by_object = letter_weights(8)
    origin.location = pivots[letters[-1]]
    panel.update_tag()
    reversed_by_object = letter_weights(8)
    origin.location = pivots[letters[0]]
    panel.update_tag()
    print(
        f"[smoke] engine: Order From Object, Stagger 3, Duration 10, frame 8: origin at the first letter"
        f" {by_object[letters[0]]:.2f} / {by_object[letters[-1]]:.2f}, at the last letter"
        f" {reversed_by_object[letters[0]]:.2f} / {reversed_by_object[letters[-1]]:.2f}"
    )
    if not (
        near(by_object[letters[0]], 0.3)
        and near(by_object[letters[-1]], 1.0)
        and near(reversed_by_object[letters[-1]], 0.3)
        and near(reversed_by_object[letters[0]], 1.0)
    ):
        errors.append("engine: Order From Object does not start at the letter nearest to the origin")
    # Edges In: both ends start first, the middle last
    set_animation(Order="Edges In", Stagger=3.0, Duration=10)
    edges_in = letter_weights(8)
    middle = letters[len(letters) // 2]
    print(
        f"[smoke] engine: Order Edges In, same timing, frame 8: first {edges_in[letters[0]]:.2f},"
        f" middle {edges_in[middle]:.2f}, last {edges_in[letters[-1]]:.2f}"
    )
    if not (near(edges_in[letters[0]], 0.3) and near(edges_in[letters[-1]], 0.3) and near(edges_in[middle], 1.0)):
        errors.append("engine: Order Edges In does not start at both ends")
    # Fraction of Duration: Stagger 0.25 of Duration 24 = 6 frames per letter; frame 13 -> 0.5, 0.75, 1.0
    set_animation(Stagger_Mode="Fraction of Duration", Stagger=0.25, Duration=24)
    fraction = letter_weights(13)
    print(
        f"[smoke] engine: Stagger Fraction of Duration 0.25, Duration 24, frame 13: letters 0 / 1 / 2 ="
        f" {fraction[letters[0]]:.2f} / {fraction[letters[1]]:.2f} / {fraction[letters[2]]:.2f}"
    )
    if not (near(fraction[letters[0]], 0.5) and near(fraction[letters[1]], 0.75) and near(fraction[letters[2]], 1.0)):
        errors.append("engine: Stagger Mode Fraction of Duration does not delay by Stagger × Duration per rank")
    # Combine with the selector on: Square over the first half of the order, Sphere (Feather 0) over the nearest
    # quarter; every letter against the formula of its mode
    sphere = metrics["Sphere"]
    radius = radius_between(sphere, len(letters) // 4)
    span = max(letters[-1], 1)
    selected = {c for c in letters if c / span <= 0.51}
    inside = {c for c in letters if sphere[c] <= radius}
    formula = {
        "Multiply": lambda s, f: s * f,
        "Add": lambda s, f: min(1.0, s + f),
        "Subtract": lambda s, f: max(0.0, s - f),
    }
    wrong_modes = []
    for mode, rule in formula.items():
        set_animation(
            Selector=True,
            Range_Start=0.0,
            Range_End=0.51,
            Range_Offset=0.0,
            Shape="Square",
            Amount=1.0,
            Falloff="Sphere",
            Radius=radius,
            Feather=0.0,
            Combine=mode,
        )
        w = letter_weights(1)
        bad = [c for c in letters if not near(w[c], rule(float(c in selected), float(c in inside)), 1e-4)]
        if bad:
            wrong_modes.append(f"{mode} at letters {bad}")
    print(
        f"[smoke] engine: Combine with Selector Square 0..0.51 ({len(selected)} letters) and Falloff Sphere, Feather"
        f" 0 ({len(inside)} letters), frame 1: Multiply, Add, Subtract against their formula, wrong:"
        f" {wrong_modes or 'none'}"
    )
    if wrong_modes:
        errors.append(
            "engine: Combine does not combine selector and falloff as the mode says: " + "; ".join(wrong_modes)
        )
    group_socket(anim, "Origin").default_value = None
    set_animation()

    # layers: Layer 1 = Every Nth Letter (N = 2) with a material paints front and back of every second visible
    # letter (order 17: spaces do not count; the text "Easy Text" has a space, so the character index of every
    # letter of the second word is one more than its letter index)
    from . import rigs

    layer_material = bpy.data.materials.new("smoke layer")
    for name, value in (
        ("Keep Helper Attributes", True),
        ("Layer 1", True),
        ("Layer 1 Material", layer_material),
        ("Layer 1 Rule", "Every Nth Letter"),
        ("Layer 1 Step", 2),
    ):
        rigs.set_modifier_input(mod, name, value)
    depsgraph.update()
    lgeo = obj.evaluated_get(depsgraph).evaluated_geometry()
    lmesh = lgeo.mesh
    slot = next((i for i, m in enumerate(lmesh.materials) if m is not None and m.name == layer_material.name), None)
    if slot is None:
        errors.append("layers: the layer material is not in the material slots")
    else:
        chars = [d.value for d in lmesh.attributes["et_char_index"].data]
        visible = [d.value for d in lmesh.attributes["et_letter_index"].data]
        groups = [d.value for d in lmesh.attributes["et_face_group"].data]
        layers = [d.value for d in lmesh.attributes["et_layer"].data]
        letters, painted, wrong, skipped = {}, set(), 0, set()
        for poly, group, layer in zip(lmesh.polygons, groups, layers, strict=True):
            char, letter = chars[poly.vertices[0]], visible[poly.vertices[0]]
            if char >= 0:
                letters[letter] = char
                if char != letter:
                    skipped.add(char - letter)
            expected = char >= 0 and letter % 2 == 0 and group in (1, 2)  # front and back faces, even letters
            if (poly.material_index == slot) != expected or layer != (1 if expected else -1):
                wrong += 1
            if expected:
                painted.add(letter)
        print(
            f"[smoke] layers: {len(painted)} of {len(letters)} letters painted by layer 1, {wrong} faces wrong; "
            f"letter indices {sorted(letters)} for the characters {[letters[k] for k in sorted(letters)]}"
        )
        if wrong or not letters or not 0.3 <= len(painted) / len(letters) <= 0.7:
            errors.append(f"layers: Every Nth Letter (N = 2): {len(painted)}/{len(letters)} letters, {wrong} wrong")
        if sorted(letters) != list(range(len(letters))) or skipped != {1}:
            errors.append(f"layers: the letter index does not skip the one space: {sorted(letters.items())}")

    # colour layer (order 15): Layer 1 = Gradient from red to blue over every letter, with the helper attributes
    # removed: et_color must stay on the faces (with the letter data, order 26), ET Tint be their material, the
    # first letter red, the last blue
    for name, value in (
        ("Keep Helper Attributes", False),
        ("Layer 1 Mode", "Gradient"),
        ("Layer 1 Color", (1.0, 0.0, 0.0, 1.0)),
        ("Layer 1 Color 2", (0.0, 0.0, 1.0, 1.0)),
        ("Layer 1 Rule", "Every Letter"),
    ):
        rigs.set_modifier_input(mod, name, value)
    depsgraph.update()
    cgeo = obj.evaluated_get(depsgraph).evaluated_geometry()
    cmesh = cgeo.mesh
    cattrs = sorted(a.name for a in cmesh.attributes if a.name.startswith("et_"))
    helpers_left = [name for name in cattrs if name in et_animation.HELPER_ATTRIBUTES]
    tint = next((i for i, m in enumerate(cmesh.materials) if m is not None and m.name == "ET Tint"), None)
    if tint is None or "et_color" not in cattrs or helpers_left or cmesh.attributes["et_color"].domain != "FACE":
        errors.append(f"colour layer: ET Tint slot {tint}, et_* attributes left {cattrs}")
    else:
        colors = [tuple(round(c, 3) for c in d.color) for d in cmesh.attributes["et_color"].data]
        front = [p for p in cmesh.polygons if p.material_index == tint and p.normal.z > 0.5]
        by_x = sorted(front, key=lambda p: p.center.x)
        first, last = colors[by_x[0].index], colors[by_x[-1].index]
        distinct = sorted({colors[p.index] for p in front})
        reds = [colors[p.index][0] for p in by_x]
        print(
            f"[smoke] colour layer: {len(front)} tinted front faces, {len(distinct)} colours, "
            f"first {first}, last {last}"
        )
        if (
            len(distinct) != len(letters)
            or first != (1.0, 0.0, 0.0, 1.0)
            or last != (0.0, 0.0, 1.0, 1.0)
            or reds != sorted(reds, reverse=True)
        ):
            errors.append(f"colour layer: gradient wrong: {len(distinct)} colours, first {first}, last {last}")
    for name, value in (("Keep Helper Attributes", True), ("Layer 1 Mode", "Material")):
        rigs.set_modifier_input(mod, name, value)

    # order 23, number text: for every format the string at a frame must equal the same text typed by hand.
    # Source Number at the frame gives the same glyph mesh as Source Text with the expected string in Line 1
    # (same font, same alignment, Animate off). The expected strings follow the node chain: Map Range clamped,
    # Value to String (std::fixed), the timecode from whole seconds and the frame rate Frame / Seconds.
    text_node = bpy.data.node_groups[registry.PANEL].nodes["Text Settings"]
    lines_node = bpy.data.node_groups[registry.PANEL].nodes["Text Lines"]
    group_socket(anim, "Animate").default_value = False
    scene = bpy.context.scene
    fps = scene.render.fps / scene.render.fps_base

    def expected_string(value, fmt, decimals, rounding="Nearest"):
        if rounding != "Nearest" and fmt in ("Number", "Percent"):  # the node chain's cut to Decimals places
            value = math.floor(value * 10**decimals + {"Down": 0.001, "Up": 0.999}[rounding]) / 10**decimals
        if fmt == "Number":
            return f"{value:.{decimals}f}"
        if fmt == "Percent":
            return f"{value:.{decimals}f}%"
        seconds = max(value, 0.0)
        whole = int(math.floor(seconds))
        if fmt == "Timecode mm:ss":
            return f"{whole // 60:02d}:{whole % 60:02d}"
        frames = int(math.floor((seconds - whole) * fps + 0.001))
        return f"{whole // 3600:02d}:{whole // 60 % 60:02d}:{whole % 60:02d}:{frames:02d}"

    def panel_points(frame):
        scene.frame_set(frame)
        pmod.node_group = pmod.node_group
        panel.update_tag()
        depsgraph.update()
        geo = panel.evaluated_get(depsgraph).evaluated_geometry()
        if geo.mesh is None:
            return []
        return sorted((round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) for v in geo.mesh.vertices)

    number_cases = (
        # From, To, Start Frame, Number Duration, Decimals, Format, Prefix, Suffix, frames (values exact in float),
        # Rounding
        (0.0, 100.0, 1, 100, 0, "Number", "", "", (1, 26, 51, 101, 150), "Nearest"),
        (0.0, 100.0, 1, 100, 1, "Percent", "", "", (26, 76), "Nearest"),
        (100.0, 0.0, 1, 100, 2, "Number", "$ ", " off", (26, 101), "Nearest"),
        (3590.0, 3610.0, 1, 20, 0, "Timecode mm:ss", "", "", (1, 11, 21), "Nearest"),
        (0.0, 90.0, 1, 180, 0, "Timecode hh:mm:ss:ff", "", "", (46, 91, 181), "Nearest"),
        (3590.0, 3610.0, 1, 20, 0, "Timecode hh:mm:ss:ff", "", "", (11,), "Nearest"),
        # the Countdown preset: 10 for the whole first second, 9 from frame 25, 1 up to frame 240, 0 at 241
        (10.0, 0.0, 1, 240, 0, "Number", "", "", (1, 24, 25, 240, 241), "Up"),
        (0.0, 10.0, 1, 240, 0, "Number", "", "", (24, 25, 241), "Down"),
        (0.0, 1.0, 1, 100, 1, "Percent", "", "", (2, 11, 12), "Up"),
    )
    for i in (2, 3, 4):
        lines_node.inputs[f"Line {i}"].default_value = ""
    wrong, checked = [], 0
    for start_value, end_value, start_frame, duration, decimals, fmt, prefix, suffix, frames, rounding in number_cases:
        for frame in frames:
            t = min(max((frame - start_frame) / duration, 0.0), 1.0)
            value = start_value + (end_value - start_value) * t
            want = prefix + expected_string(value, fmt, decimals, rounding) + suffix
            for name, value in (
                ("Source", "Number"),
                ("From", start_value),
                ("To", end_value),
                ("Start Frame", start_frame),
                ("Number Duration", duration),
                ("Decimals", decimals),
                ("Rounding", rounding),
                ("Format", fmt),
                ("Prefix", prefix),
                ("Suffix", suffix),
            ):
                group_socket(text_node, name).default_value = value
            as_number = panel_points(frame)
            group_socket(text_node, "Source").default_value = "Text"
            lines_node.inputs["Line 1"].default_value = want
            as_text = panel_points(frame)
            checked += 1
            if not as_number or as_number != as_text:
                wrong.append(
                    f"{fmt} {rounding} at frame {frame}: not {want!r} ({len(as_number)} vs {len(as_text)} vertices)"
                )
    print(
        f"[smoke] number text: {checked} strings over the four formats match the typed text; "
        f"wrong: {wrong[:3] or 'none'}"
    )
    if wrong:
        errors.append("number text: " + "; ".join(wrong[:6]))

    # light rig: three instances of the light objects around the text

    rig = rigs.add_light_rig(bpy.context.scene, obj)
    depsgraph.update()
    rig_geo = rig.evaluated_get(depsgraph).evaluated_geometry()
    rig_points = rig_geo.instances_pointcloud()
    rig_count = len(rig_points.points) if rig_points is not None else 0
    print(f"[smoke] light rig: {rig_count} light instances")
    if rig_count != 3:
        errors.append(f"light rig: expected 3 light instances, got {rig_count}")

    if errors:
        print("[smoke] FAILED:\n  " + "\n  ".join(errors))
        return 1
    print("[smoke] OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
