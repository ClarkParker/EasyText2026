"""Where does the time of one Easy Text go? Stage by stage and feature by feature, Blender 5.3.1.

Run in a profile with the add-on installed:
    blender -b --python et_timing.py -- <out.json>
Works on a new scene; changes node groups only in memory, saves nothing.
"""

import json
import statistics
import sys
import time
import traceback

import bpy

OUT = sys.argv[sys.argv.index("--") + 1]
P = "bl_ext.user_default.easy_text."
A, R = sys.modules[P + "assets"], sys.modules[P + "rigs"]
results = {"version": A.addon_version(), "blender": bpy.app.version_string, "cases": {}, "stages": {}, "errors": []}

SHORT = "Easy Text"
CREDITS = "\n".join(
    [
        "DIRECTED BY", "ALEX MUSTERMANN", "WRITTEN BY", "SAM BEISPIEL", "PRODUCED BY", "KIM EXAMPLE",
        "DIRECTOR OF PHOTOGRAPHY", "ROBIN SAMPLE", "EDITED BY", "CHRIS MUSTER", "MUSIC BY", "PAT NIEMAND",
    ]
)


def new_text(text):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    bpy.ops.easytext.create_text(text=SHORT)
    ob = bpy.context.view_layer.objects.active
    mod = A.text_modifier(ob)
    R.set_modifier_input(mod, "Text", text)
    return ob, mod


def timed(ob, frames=False, rounds=7):
    dg = bpy.context.evaluated_depsgraph_get()
    wall = []
    for i in range(rounds + 2):
        if frames:
            start = time.perf_counter()
            bpy.context.scene.frame_set(20 + i)
            dg = bpy.context.evaluated_depsgraph_get()
        else:
            ob.update_tag(refresh={"DATA"})
            start = time.perf_counter()
            dg.update()
        wall.append((time.perf_counter() - start) * 1000.0)
    ev = ob.evaluated_get(dg)
    size = [len(ev.data.vertices), len(ev.data.polygons)] if ev.type == "MESH" and ev.data else None
    return round(statistics.median(wall[2:]), 1), size


def case(label, ob, frames=False):
    try:
        ms, size = timed(ob, frames)
        results["cases"][label] = {"ms": ms, "size": size}
        print(f"[time] {label:<62} {ms:>7} ms  {size}")
    except Exception:
        results["errors"].append(label + ": " + traceback.format_exc()[-400:])
        print("[time] ERROR", label, traceback.format_exc()[-300:])


def setv(mod, ob, **values):
    for key, value in values.items():
        R.set_modifier_input(mod, key.replace("_", " "), value)
    ob.update_tag(refresh={"DATA"})


def letters(text):
    return sum(1 for c in text if not c.isspace())


for name, text in (("short", SHORT), ("credits", CREDITS)):
    n = letters(text)
    tag = f"{name} ({n} letters, {text.count(chr(10)) + 1} lines)"
    bpy.context.scene.frame_set(1)
    ob, mod = new_text(text)
    case(f"{tag}: as created", ob)
    setv(mod, ob, Bevel=False)
    case(f"{tag}: bevel off", ob)
    setv(mod, ob, Bevel=True, UV=False)
    case(f"{tag}: UV off", ob)
    setv(mod, ob, UV=True, Plate=True)
    case(f"{tag}: plate on", ob)
    setv(mod, ob, Plate=False, Fill_Mode="Grid")
    case(f"{tag}: fill mode Grid", ob)
    setv(mod, ob, Fill_Mode="N-gons")
    case(f"{tag}: nothing animated, the frame changes", ob, frames=True)

    # layers
    try:
        bpy.ops.easytext.layer_add()
        case(f"{tag}: one layer", ob)
        bpy.ops.easytext.layer_add()
        bpy.ops.easytext.layer_add()
        case(f"{tag}: three layers", ob)
        for _ in range(3):
            bpy.ops.easytext.layer_remove()
    except Exception:
        results["errors"].append("layers: " + traceback.format_exc()[-300:])

    # animation
    ob, mod = new_text(text)
    bpy.ops.easytext.preset(preset="REVEAL")
    setv(mod, ob, Start=1, Duration=200)
    case(f"{tag}: Reveal preset, one evaluation", ob)
    case(f"{tag}: Reveal preset, per frame while it plays", ob, frames=True)
    setv(mod, ob, Fill_Mode="Grid")
    case(f"{tag}: Reveal + Grid, per frame", ob, frames=True)

    # levels
    ob, mod = new_text(text)
    try:
        for count in (1, 2, 3):
            bpy.ops.easytext.level_add()
            if count in (1, 3):
                case(f"{tag}: {count} level(s)", ob)
        bpy.ops.easytext.preset(preset="REVEAL")
        setv(mod, ob, Start=1, Duration=200)
        case(f"{tag}: 3 levels + Reveal, per frame", ob, frames=True)
    except Exception:
        results["errors"].append("levels: " + traceback.format_exc()[-300:])

    # stage by stage: the output of .ET Mesh Generation taken after each stage
    ob, mod = new_text(text)
    gen = bpy.data.node_groups[".ET Mesh Generation"]
    out = next(n for n in gen.nodes if n.bl_idname == "NodeGroupOutput")
    original = [(ln.from_socket, ln.to_socket) for ln in out.inputs["Mesh"].links]
    curves_in = next(n for n in gen.nodes if n.bl_idname == "NodeGroupInput" and n.outputs.get("Curves") and n.outputs["Curves"].links)
    stages = [
        ("text source (String to Curves)", curves_in.outputs["Curves"]),
        ("outline clean", gen.nodes["ET Outline Clean"].outputs["Curves"]),
        ("solid (fill, extrude)", gen.nodes["ET Solid"].outputs["Mesh"]),
        ("bevel", gen.nodes["ET Bevel"].outputs["Mesh"]),
        ("dense caps", gen.nodes["ET Dense Caps"].outputs["Mesh"]),
        ("UV", gen.nodes["ET Text UV"].outputs["Mesh"]),
        ("finish", gen.nodes["ET Finish"].outputs["Mesh"]),
        ("levels (none on)", gen.nodes["ET Levels"].outputs["Mesh"]),
        ("plate (off)", gen.nodes["ET Plate"].outputs["Mesh"]),
        ("layers (none on)", gen.nodes["ET Layers"].outputs["Mesh"]),
    ]
    rows, before = [], 0.0
    try:
        for label, socket in stages:
            for ln in list(out.inputs["Mesh"].links):
                gen.links.remove(ln)
            gen.links.new(socket, out.inputs["Mesh"])
            gen.update_tag()
            ms, _size = timed(ob, rounds=5)
            rows.append([label, ms, round(ms - before, 1)])
            print(f"[stage] {tag}: up to {label:<34} {ms:>7} ms   this stage {ms - before:>6.1f} ms")
            before = ms
    except Exception:
        results["errors"].append("stages: " + traceback.format_exc()[-400:])
    finally:
        for ln in list(out.inputs["Mesh"].links):
            gen.links.remove(ln)
        for a, b in original:
            gen.links.new(a, b)
        gen.update_tag()
    ms, _size = timed(ob, rounds=5)
    rows.append(["whole text (with the animation group, off)", ms, round(ms - before, 1)])
    print(f"[stage] {tag}: whole text {ms} ms")
    results["stages"][tag] = rows

with open(OUT, "w", encoding="utf-8") as handle:
    json.dump(results, handle, indent=1)
print("[time] done, errors:", len(results["errors"]))
for e in results["errors"]:
    print("[time] ERR", e)
