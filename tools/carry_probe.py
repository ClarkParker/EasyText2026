"""Probe the Update button's carry-over of keyframes and drivers for cases `update_check` does not cover
(channel order 10; written by the local session after an independent review of the carry-over of 3.0.12).

    blender -b --factory-startup --python tools/carry_probe.py -- <repo root> <old asset .blend> <out.json>
    python tools/carry_probe.py -- <repo root> <old asset .blend> <out.json>      (with the bpy module)

`<old asset>` is the `assets/easytext_v3.blend` of an older version, for example
`git show v3.0.4:assets/easytext_v3.blend > old/easytext_v3.blend`; the cases need inputs whose identifier or
panel index moved since then (Margin X, Offset, Easing). Every case builds an old file as `update_check` does,
animates something, runs `update.update_file` and reads the result back. It changes nothing outside Blender's
memory and the report file. Exit code 1 while a case reads wrong.

Since order 10 (3.0.14) a case is right in one of two ways: the animation is carried and the same input moves
the same way, or the update stops before anything changes and its message names what stops it. C (a keyed
menu) and D (a slot shared with a text that keeps its group) are stops; the others are carried. The same cases
run in `update_check` (`check_carry_gaps`), with the points the review saw in the code only.
"""

import json
import pathlib
import sys
import traceback

import bpy

args = sys.argv[sys.argv.index("--") + 1 :]
sys.path[:0] = [str(pathlib.Path(args[0]) / "src"), str(pathlib.Path(args[0]) / "dist" / "build-deps")]
from easytext_build import paths  # noqa: E402
from easytext_build import update_check as uc  # noqa: E402
from easytext_build.groups import registry  # noqa: E402

OLD = pathlib.Path(args[1])
update, rigs, assets = uc._addon()
out = {"blender": bpy.app.version_string, "old": str(OLD), "cases": {}}


def at(frame: int) -> None:
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()


def follower(name, source, data_path, id_type="OBJECT"):
    empty = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(empty)
    driver = empty.driver_add("location", 0).driver
    driver.expression = "v"
    variable = driver.variables.new()
    variable.name = "v"
    variable.targets[0].id_type = id_type
    variable.targets[0].id = source
    variable.targets[0].data_path = data_path
    return empty


def run_update():
    try:
        report = update.update_file(paths.BLEND_FILE)
        return {
            "animated": report.get("animated"),
            "lost": report.get("lost"),
            "kept": report.get("kept"),
            "copies": report.get("copies"),
        }
    except update.UpdateError as exc:
        return {"UpdateError": str(exc)[:400]}
    except Exception as exc:  # noqa: BLE001
        return {"raised": f"{type(exc).__name__}: {str(exc)[:300]}", "trace": traceback.format_exc()[-500:]}


def case(name):
    def wrap(function):
        try:
            out["cases"][name] = function()
        except Exception:  # noqa: BLE001
            out["cases"][name] = {"probe failed": traceback.format_exc()[-700:]}
        return function

    return wrap


def panel_index(tree, name):
    sock = rigs.panel_socket(tree, name)
    return sock.path_from_id("default_value")


def stopped_naming(report, *words) -> bool:
    """True when the update stopped and its message names every word."""
    message = report.get("UpdateError", "")
    return bool(message) and all(word in message for word in words)


@case("A panel driver on an input whose index moved (Margin X)")
def _a():
    uc._start(OLD, [registry.PANEL], strip=True)
    panel = bpy.data.node_groups[registry.PANEL]
    ob, mod = uc._text_object("text", panel)
    old_path = panel_index(panel, "Margin X")
    rigs.panel_socket(panel, "Margin X").driver_add("default_value").driver.expression = "frame / 100"
    at(50)
    before = round(rigs.get_modifier_input(mod, "Margin X"), 4)
    report = run_update()
    fresh = bpy.data.node_groups[registry.PANEL]
    want = panel_index(fresh, "Margin X")
    data = fresh.animation_data
    got = [d.data_path for d in data.drivers] if data else None
    node = fresh.nodes["Mesh Generation"]
    driven = [
        (i, s.name)
        for i, s in enumerate(node.inputs)
        if got and f'nodes["{node.name}"].inputs[{i}].default_value' in got
    ]
    readings = {}
    for frame in (50, 80):
        at(frame)
        readings[frame] = {
            "Margin X": round(rigs.get_modifier_input(assets.text_modifier(ob), "Margin X"), 4),
            **{f"input {i} ({n})": repr(node.inputs[i].default_value)[:20] for i, n in driven},
        }
    return {
        "old path": old_path,
        "new input path": want,
        "driver paths after": got,
        "report": report,
        "the driver now drives": driven,
        "Margin X at frame 50 before (driver: frame / 100)": before,
        "after the update": readings,
        "wrong": got is None or want not in got or abs(readings[80]["Margin X"] - 0.8) > 1e-4,
    }


@case("B driver variable reads one component of a vector input of a modifier")
def _b():
    uc._start(OLD, [registry.MAIN], strip=True)
    tree = bpy.data.node_groups[registry.MAIN]
    ob, mod = uc._text_object("text", tree)
    old_map = dict(tree.get(rigs.SOCKET_MAP_KEY) or {})
    with bpy.data.libraries.load(str(paths.BLEND_FILE), link=False) as (_s, _t):
        pass
    vectors = [
        item.name
        for item in tree.interface.items_tree
        if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.socket_type == "NodeSocketVector"
    ]
    if not vectors:
        return {"skipped": "the old group has no vector input"}
    name = vectors[0]
    slot = rigs.input_slot(mod, name)
    slot.value = (0.25, 0.5, 0.75)
    path = slot.path_from_id("value") + "[1]"
    empty = follower("reader", ob, path)
    at(1)
    before = round(empty.location.x, 4)
    report = run_update()
    mod = assets.text_modifier(ob)
    want = rigs.input_slot(mod, name).path_from_id("value") + "[1]"
    target = empty.animation_data.drivers[0].driver.variables[0].targets[0]
    at(2)
    at(1)
    after = round(empty.location.x, 4)
    rigs.input_slot(mod, name).value = (0.11, 0.22, 0.33)
    ob.update_tag()
    at(2)
    at(1)
    follows = round(empty.location.x, 4)
    new_map = {identifier: n for n, identifier in (mod.node_group.get(rigs.SOCKET_MAP_KEY) or {}).items()}
    return {
        "vector inputs": vectors[:6],
        "input": name,
        "old identifier": old_map.get(name),
        "that identifier in the new group is": new_map.get(old_map.get(name)),
        "follower x after the input is set to (0.11, 0.22, 0.33), expected 0.22": follows,
        "path before": path,
        "path after": target.data_path,
        "path of the input now": want,
        "driver valid": empty.animation_data.drivers[0].driver.is_valid,
        "report": report,
        "follower x before": before,
        "after": after,
        "wrong": target.data_path != want or abs(follows - 0.22) > 1e-4,
    }


@case("C a keyed menu input (Easing)")
def _c():
    uc._start(OLD, [registry.MAIN], strip=True)
    tree = bpy.data.node_groups[registry.MAIN]
    ob, mod = uc._text_object("text", tree)
    menus = [
        item.name
        for item in tree.interface.items_tree
        if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.socket_type == "NodeSocketMenu"
    ]
    name = "Easing" if "Easing" in menus else (menus[0] if menus else None)
    if name is None:
        return {"skipped": "the old group has no menu input"}
    slot = rigs.input_slot(mod, name)
    options = [e.identifier for e in slot.bl_rna.properties["value"].enum_items]
    try:
        slot.value = options[1]
        keyed = slot.keyframe_insert("value", frame=1)
    except Exception as exc:  # noqa: BLE001
        return {
            "menu inputs": menus,
            "input": name,
            "options": options,
            "keyable": False,
            "error": f"{type(exc).__name__}: {str(exc)[:200]}",
        }
    at(1)
    before = slot.value
    report = run_update()
    mod = assets.text_modifier(ob)
    slot = rigs.input_slot(mod, name)
    at(2)
    at(1)
    new_options = [e.identifier for e in slot.bl_rna.properties["value"].enum_items]
    return {
        "menu inputs": menus,
        "input": name,
        "keyable": bool(keyed),
        "options before": options,
        "options after": new_options,
        "value before": before,
        "value after": slot.value,
        "report": report,
        "a value that is not keyed becomes": uc._renamed_to(name, before),
        "right when": "the update stops and names the menu input, or the option reads as the renamed one",
        "wrong": not stopped_naming(report, name) and slot.value != uc._renamed_to(name, before),
    }


@case("D an action slot shared with a text on a numbered copy of the group")
def _d():
    uc._start(OLD, [registry.MAIN], strip=True)
    tree = bpy.data.node_groups[registry.MAIN]
    ob, mod = uc._text_object("text", tree)
    copy = tree.copy()
    other, other_mod = uc._text_object("on copy", copy)
    uc._keys(rigs.input_slot(mod, "Margin X"), "value", ((1, 0.1), (20, 0.6)))
    data = other.animation_data_create()
    data.action = ob.animation_data.action
    data.action_slot = ob.animation_data.action_slot

    def margins():
        found = []
        for frame in (1, 20):
            at(frame)
            found.append(round(rigs.get_modifier_input(other.modifiers[0], "Margin X"), 4))
        return found

    before = margins()
    path_before = ob.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0].data_path
    report = run_update()
    path_after = ob.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0].data_path
    other_mod = other.modifiers[0]
    after = margins()
    copy_map = {identifier: n for n, identifier in (other_mod.node_group.get(rigs.SOCKET_MAP_KEY) or {}).items()}
    identifier = path_after.split(".inputs.")[1].split(".")[0]
    hit = copy_map.get(identifier)
    moved = []
    if hit:
        for frame in (1, 20):
            at(frame)
            moved.append(repr(rigs.get_modifier_input(other_mod, hit))[:20])
    return {
        "copy": copy.name,
        "on the copy the rewritten path addresses": [identifier, hit, moved],
        "copy still used by the other text": other_mod.node_group.name,
        "slot users": [u.name for u in ob.animation_data.action_slot.users()],
        "path before": path_before,
        "path after": path_after,
        "report": report,
        "Margin X of the text on the copy at frames 1 and 20 before": before,
        "after": after,
        "right when": "the update stops and names the copy, or the text on the copy moves as before",
        "wrong": after != before or (not stopped_naming(report, copy.name) and "UpdateError" in report),
    }


def panel_with_strip():
    uc._start(OLD, [registry.PANEL], strip=True)
    panel = bpy.data.node_groups[registry.PANEL]
    ob, mod = uc._text_object("text", panel)
    uc._keys(rigs.panel_socket(panel, "Size"), "default_value", ((1, 1.0), (20, 2.0)))
    data = panel.animation_data
    track = data.nla_tracks.new()
    clip = track.strips.new("clip", 1, data.action)
    data.action = None
    return panel, ob, mod, data, track, clip


@case("E keyed influence of an NLA strip on the control panel")
def _e():
    panel, ob, mod, data, track, clip = panel_with_strip()
    clip.use_animated_influence = True
    clip.influence = 0.0
    clip.keyframe_insert("influence", frame=1)
    clip.influence = 1.0
    clip.keyframe_insert("influence", frame=20)
    curves_before = [(f.data_path, len(f.keyframe_points)) for f in clip.fcurves]

    def sizes(text_mod):
        found = []
        for frame in (5, 15):
            at(frame)
            found.append(round(rigs.get_modifier_input(text_mod, "Size"), 4))
        return found

    before = sizes(mod)
    report = run_update()
    fresh = bpy.data.node_groups[registry.PANEL]
    strip = (
        fresh.animation_data.nla_tracks[0].strips[0]
        if fresh.animation_data and len(fresh.animation_data.nla_tracks)
        else None
    )
    curves_after = [(f.data_path, len(f.keyframe_points)) for f in strip.fcurves] if strip else None
    after = sizes(assets.text_modifier(ob))
    return {
        "strip F-curves before": curves_before,
        "after": curves_after,
        "report": report,
        "Size at frames 5 and 15 before": before,
        "Size after": after,
        "wrong": curves_after != curves_before or after != before,
    }


@case("F NLA switched off on the control panel (use_nla False)")
def _f():
    panel, ob, mod, data, track, clip = panel_with_strip()
    data.use_nla = False

    def sizes(text_mod):
        found = []
        for frame in (20, 1):
            at(frame)
            found.append(round(rigs.get_modifier_input(text_mod, "Size"), 4))
        return found

    before = sizes(mod)
    report = run_update()
    fresh = bpy.data.node_groups[registry.PANEL]
    after = sizes(assets.text_modifier(ob))
    return {
        "use_nla before": False,
        "use_nla after": fresh.animation_data.use_nla if fresh.animation_data else None,
        "report": report,
        "Size at frames 20 and 1 before": before,
        "after": after,
        "wrong": fresh.animation_data is None or fresh.animation_data.use_nla or after != before,
    }


@case("G a solo track among two on the control panel")
def _g():
    panel, ob, mod, data, track, clip = panel_with_strip()
    second = data.nla_tracks.new()
    second.strips.new("second", 1, clip.action)
    track.is_solo = True
    solo_before = [t.is_solo for t in data.nla_tracks]
    report = run_update()
    fresh = bpy.data.node_groups[registry.PANEL]
    solo_after = [t.is_solo for t in fresh.animation_data.nla_tracks] if fresh.animation_data else None
    return {"solo before": solo_before, "solo after": solo_after, "report": report, "wrong": solo_after != solo_before}


@case("H two strips that meet at a fractional frame on the control panel")
def _h():
    panel, ob, mod, data, track, clip = panel_with_strip()
    clip.frame_end = 20.5
    try:
        second = track.strips.new("second", 21, clip.action)
        second.frame_start = 20.5
    except Exception as exc:  # noqa: BLE001
        return {"skipped": f"the case could not be built: {exc}"}
    ranges_before = [(round(s.frame_start, 3), round(s.frame_end, 3)) for s in track.strips]
    names_before = sorted(t.name for t in bpy.data.node_groups)
    report = run_update()
    fresh = bpy.data.node_groups.get(registry.PANEL)
    tracks = fresh.animation_data.nla_tracks if fresh and fresh.animation_data else []
    ranges_after = [(round(s.frame_start, 3), round(s.frame_end, 3)) for t in tracks for s in t.strips]
    return {
        "ranges before": ranges_before,
        "after": ranges_after,
        "report": report,
        "groups after": [n for n in sorted(t.name for t in bpy.data.node_groups) if n not in names_before][:8],
        "text uses": assets.text_modifier(ob).node_group.name,
        "stamp of the text's group": assets.group_version(assets.text_modifier(ob).node_group),
        "right when": "both strips are where they were, or the update stopped before the groups were replaced",
        "wrong": "raised" in report
        or (ranges_after != ranges_before and not stopped_naming(report))
        or ("UpdateError" in report and ranges_after != ranges_before),
    }


out["wrong"] = sorted(name for name, result in out["cases"].items() if result.get("wrong") or "probe failed" in result)
pathlib.Path(args[2]).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
for name, result in out["cases"].items():
    state = "WRONG" if name in out["wrong"] else ("skipped" if "skipped" in result else "ok")
    print(f"[carry] {state}: {name}")
print("[carry] FAILED" if out["wrong"] else "[carry] OK")
sys.exit(1 if out["wrong"] else 0)
