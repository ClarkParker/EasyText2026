"""Probe the cases an independent review of channel order 10 found in the Update button's carry-over
(branch `claude/cloud-update-carry-gaps`, commit 08dfcc8; channel order 12). Written by the local session.

    blender -b --factory-startup --python tools/carry_review_probe.py -- <repo root> <old asset .blend> <out.json>
    python tools/carry_review_probe.py -- <repo root> <old asset .blend> <out.json>      (with the bpy module)

`<old asset>` is the `assets/easytext_v3.blend` of version 3.0.4 (`git show v3.0.4:assets/easytext_v3.blend`);
the cases need inputs whose identifier or panel index moved since then (Margin X, Easing). Every case builds an
old file as `update_check` does, animates something, runs `update.update_file` and reads the result back. It
changes nothing outside Blender's memory and the report file. Exit code 1 while a case reads wrong.

A case is right when the animation is carried and reads as before, or, where the case says so, when the update
stops before anything changes. R1 and R2 were right before order 10 and are carried cases only.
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


def settle(frame: int) -> None:
    at(frame)
    at(frame + 1)


def variable(driver, source, data_path, id_type="OBJECT"):
    item = driver.variables.new()
    item.name = "v"
    item.targets[0].id_type = id_type
    item.targets[0].id = source
    item.targets[0].data_path = data_path
    return item


def follower(source, data_path, id_type="OBJECT"):
    empty = bpy.data.objects.new("reader", None)
    bpy.context.scene.collection.objects.link(empty)
    driver = empty.driver_add("location", 0).driver
    driver.expression = "v"
    variable(driver, source, data_path, id_type)
    return empty


def value(ob, name):
    return round(float(rigs.get_modifier_input(assets.text_modifier(ob), name)), 4)


def values(ob, name, frames):
    found = []
    for frame in frames:
        at(frame)
        found.append(value(ob, name))
    return found


def run_update():
    try:
        report = update.update_file(paths.BLEND_FILE)
        return {key: report.get(key) for key in ("animated", "lost", "kept", "copies")}
    except update.UpdateError as exc:
        return {"UpdateError": str(exc)[:400]}
    except Exception as exc:  # noqa: BLE001
        return {"raised": f"{type(exc).__name__}: {str(exc)[:300]}", "trace": traceback.format_exc()[-500:]}


def stopped(report) -> bool:
    return "UpdateError" in report


def panel_text():
    uc._start(OLD, [registry.PANEL], strip=True)
    panel = bpy.data.node_groups[registry.PANEL]
    ob, mod = uc._text_object("text", panel)
    return panel, ob, mod


def strip_on_panel(keys=((1, 1.0), (20, 2.0))):
    panel, ob, _mod = panel_text()
    uc._keys(rigs.panel_socket(panel, "Size"), "default_value", keys)
    data = panel.animation_data
    action = data.action
    track = data.nla_tracks.new()
    clip = track.strips.new("clip", 1, action)
    data.action = None
    return panel, ob, data, track, clip


def panel_strips():
    fresh = bpy.data.node_groups.get(registry.PANEL)
    data = fresh.animation_data if fresh else None
    return [strip for track in data.nla_tracks for strip in track.strips] if data else []


def first_target(tree):
    data = tree.animation_data
    if not data or not data.drivers:
        return None
    return data.drivers[0].driver.variables[0].targets[0]


def case(name):
    def wrap(function):
        try:
            out["cases"][name] = function()
        except Exception:  # noqa: BLE001
            out["cases"][name] = {"probe failed": traceback.format_exc()[-700:]}
        return function

    return wrap


@case("R1a a panel driver whose variable reads another panel input (Depth reads Margin X)")
def _r1a():
    panel, ob, _mod = panel_text()
    source = rigs.panel_socket(panel, "Margin X")
    source.default_value = 0.3
    driver = rigs.panel_socket(panel, "Depth").driver_add("default_value").driver
    driver.expression = "v"
    variable(driver, panel, source.path_from_id("default_value"), "NODETREE")
    settle(1)
    before = value(ob, "Depth")
    report = run_update()
    fresh = bpy.data.node_groups[registry.PANEL]
    target = first_target(fresh)
    want = rigs.panel_socket(fresh, "Margin X").path_from_id("default_value")
    rigs.panel_socket(fresh, "Margin X").default_value = 0.7
    settle(3)
    after = value(ob, "Depth")
    return {
        "Depth before (Margin X 0.3)": before,
        "report": report,
        "the new driver's variable reads": [target.id.name, target.data_path] if target else None,
        "Margin X is now": want,
        "Depth after Margin X was set to 0.7": after,
        "old groups left": sorted(t.name for t in bpy.data.node_groups if t.name.endswith(".old"))[:4],
        "right when": "the variable reads Margin X of the new panel and Depth follows to 0.7 (as before order 10)",
        "wrong": target is None or target.id != fresh or target.data_path != want or abs(after - 0.7) > 1e-4,
    }


@case("R1b a panel driver whose variable reads an input of a text on ET Text Mesh")
def _r1b():
    uc._start(OLD, [registry.PANEL, registry.MAIN], strip=True)
    panel = bpy.data.node_groups[registry.PANEL]
    ob, _mod = uc._text_object("text", panel)
    other, other_mod = uc._text_object("mesh text", bpy.data.node_groups[registry.MAIN])
    slot = rigs.input_slot(other_mod, "Margin X")
    slot.value = 0.3
    driver = rigs.panel_socket(panel, "Depth").driver_add("default_value").driver
    driver.expression = "v"
    old_path = slot.path_from_id("value")
    variable(driver, other, old_path)
    settle(1)
    before = value(ob, "Depth")
    report = run_update()
    target = first_target(bpy.data.node_groups[registry.PANEL])
    want = rigs.input_slot(assets.text_modifier(other), "Margin X").path_from_id("value")
    settle(3)
    after = value(ob, "Depth")
    return {
        "Depth before": before,
        "the variable read": old_path,
        "report": report,
        "the new driver's variable reads": target.data_path if target else None,
        "Margin X of the text is now": want,
        "Depth after": after,
        "right when": "the variable reads the text's Margin X under its new identifier and Depth stays",
        "wrong": target is None or target.data_path != want or abs(after - before) > 1e-4,
    }


@case("R2 a numbered copy of the control panel shares the action slot")
def _r2():
    panel, _ob, _mod = panel_text()
    uc._keys(rigs.panel_socket(panel, "Margin X"), "default_value", ((1, 0.1), (20, 0.6)))
    copy = panel.copy()
    uc._text_object("on copy", copy)

    name = copy.name

    def read():
        tree = bpy.data.node_groups[name]  # by name: the update replaces the copy, an old reference is the old tree
        found = []
        for frame in (1, 20):
            at(frame)
            found.append(round(rigs.panel_socket(tree, "Margin X").default_value, 4))
        return found

    users = [user.name for user in panel.animation_data.action_slot.users()]
    before = read()
    report = run_update()
    after = read()
    return {
        "slot users": users,
        "the copy's Margin X at frames 1 and 20 before": before,
        "report": report,
        "after": after,
        "right when": "the update stops and names the copy (as D does for ET Text Mesh), or the copy moves as before",
        "wrong": "raised" in report or (not stopped(report) and after != before),
    }


@case("R3 an F-modifier on an NLA strip of the control panel")
def _r3():
    _panel, ob, _data, track, clip = strip_on_panel()
    track.select = True
    screen = bpy.data.screens.get("Layout")
    if screen is None:
        return {"skipped": "no screen to run the NLA operator in"}
    area = screen.areas[0]
    kind = area.type
    area.type = "NLA_EDITOR"
    try:
        region = next(r for r in area.regions if r.type == "WINDOW")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        clip.select = True
        with bpy.context.temp_override(
            screen=screen,
            area=area,
            region=region,
            scene=bpy.context.scene,
            view_layer=bpy.context.view_layer,
            active_object=ob,
            selected_objects=[ob],
            selected_nla_strips=[clip],
        ):
            bpy.ops.nla.fmodifier_add(type="NOISE", only_active=False)
    except Exception as exc:  # noqa: BLE001
        return {"skipped": f"the case could not be built: {exc}"}
    finally:
        area.type = kind
    if not clip.modifiers:
        return {"skipped": "the operator added no modifier"}
    clip.modifiers[0].strength = 3
    clip.modifiers[0].scale = 4
    kinds = [modifier.type for modifier in clip.modifiers]
    before = values(ob, "Size", (1, 5, 9, 15))
    report = run_update()
    strips = panel_strips()
    kinds_after = [modifier.type for modifier in strips[0].modifiers] if strips else None
    after = values(ob, "Size", (1, 5, 9, 15))
    return {
        "modifiers before": kinds,
        "Size before": before,
        "report": report,
        "modifiers after": kinds_after,
        "Size after": after,
        "right when": "the modifier is on the new strip and Size reads the same, or the update stops and names it",
        "wrong": "raised" in report or (not stopped(report) and (kinds_after != kinds or after != before)),
    }


@case("R4 a strip whose action range starts after the action's own end")
def _r4():
    _panel, ob, _data, _track, clip = strip_on_panel(((1, 1.0), (20, 2.0), (60, 5.0)))
    action = clip.action
    action.use_frame_range = True
    action.frame_start = 1
    action.frame_end = 20
    clip.use_sync_length = False
    clip.action_frame_end = 60
    clip.action_frame_start = 30
    clip.frame_start = 1
    clip.frame_end = 31
    span = [clip.action_frame_start, clip.action_frame_end]
    before = values(ob, "Size", (1, 5, 15, 31))
    report = run_update()
    strips = panel_strips()
    span_after = [strips[0].action_frame_start, strips[0].action_frame_end] if strips else None
    after = values(ob, "Size", (1, 5, 15, 31))
    return {
        "action range of the strip before": span,
        "Size before": before,
        "report": report,
        "after": span_after,
        "Size after": after,
        "right when": "the strip plays frames 30 to 60 of the action as before",
        "wrong": "raised" in report or (not stopped(report) and (span_after != span or after != before)),
    }


@case("R5 a driver variable reads a menu input of a text (Easing)")
def _r5():
    uc._start(OLD, [registry.MAIN], strip=True)
    ob, mod = uc._text_object("text", bpy.data.node_groups[registry.MAIN])
    slot = rigs.input_slot(mod, "Easing")
    slot.value = "Ease In"
    reader = follower(ob, slot.path_from_id("value"))
    settle(1)
    before = [slot.value, round(reader.location.x, 4)]
    report = run_update()
    slot = rigs.input_slot(assets.text_modifier(ob), "Easing")
    settle(3)
    after = [slot.value, round(reader.location.x, 4)]
    return {
        "option and the number the driver reads, before": before,
        "report": report,
        "after": after,
        "right when": "the update stops and names it (as C does for keyframes), names it in its report, "
        "or the driver reads the same number",
        "wrong": "raised" in report
        or (not stopped(report) and after[1] != before[1] and "Easing" not in json.dumps(report, default=str)),
    }


@case("R6 a driver reads a panel input through the text object (modifiers[...].node_group.nodes[...])")
def _r6():
    panel, ob, mod = panel_text()
    source = rigs.panel_socket(panel, "Margin X")
    source.default_value = 0.3
    path = f'modifiers["{mod.name}"].node_group.' + source.path_from_id("default_value")
    reader = follower(ob, path)
    settle(1)
    before = round(reader.location.x, 4)
    report = run_update()
    settle(3)
    after = round(reader.location.x, 4)
    target = reader.animation_data.drivers[0].driver.variables[0].targets[0]
    return {
        "path": path,
        "the driver read": before,
        "report": report,
        "after": after,
        "path after": target.data_path,
        "right when": "the driver still reads Margin X (0.3), or the update stops and names the path",
        "wrong": "raised" in report or (not stopped(report) and abs(after - before) > 1e-4),
    }


@case("R7 an action on the control panel with no slot assigned stays without effect")
def _r7():
    panel, ob, _mod = panel_text()
    uc._keys(rigs.panel_socket(panel, "Size"), "default_value", ((1, 1.0), (20, 2.0)))
    panel.animation_data.action_slot = None
    rigs.panel_socket(panel, "Size").default_value = 5.0
    before = values(ob, "Size", (1, 20))
    report = run_update()
    fresh = bpy.data.node_groups[registry.PANEL]
    slot = fresh.animation_data.action_slot if fresh.animation_data else None
    after = values(ob, "Size", (1, 20))
    return {
        "Size at frames 1 and 20 before (no slot, value 5)": before,
        "report": report,
        "slot after": slot.name_display if slot else None,
        "after": after,
        "right when": "Size stays as it was: the action has no slot and animates nothing",
        "wrong": "raised" in report or (not stopped(report) and after != before),
    }


@case("R8 auto blend on two strips of the control panel")
def _r8():
    _panel, _ob, data, _track, clip = strip_on_panel()
    second = data.nla_tracks.new().strips.new("two", 10, clip.action)
    second.use_auto_blend = True
    clip.use_auto_blend = True
    before = [strip.use_auto_blend for track in data.nla_tracks for strip in track.strips]
    report = run_update()
    after = [strip.use_auto_blend for strip in panel_strips()]
    return {
        "use_auto_blend before": before,
        "report": report,
        "after": after,
        "right when": "both strips keep auto blend",
        "wrong": "raised" in report or (not stopped(report) and after != before),
    }


out["wrong"] = sorted(name for name, result in out["cases"].items() if result.get("wrong") or "probe failed" in result)
pathlib.Path(args[2]).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
for name, result in out["cases"].items():
    state = "WRONG" if name in out["wrong"] else ("skipped" if "skipped" in result else "ok")
    print(f"[review] {state}: {name}")
print("[review] FAILED" if out["wrong"] else "[review] OK")
sys.exit(1 if out["wrong"] else 0)
