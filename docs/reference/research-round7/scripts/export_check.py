"""Does an Easy Text survive an export? USD, Alembic, glTF, Blender 5.3.1; read back and compared."""
import os, sys, traceback
import bpy

OUTDIR = sys.argv[sys.argv.index("--") + 1]
P = "bl_ext.user_default.easy_text."
A, R = sys.modules[P + "assets"], sys.modules[P + "rigs"]
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
bpy.ops.easytext.create_text(text="Easy Text")
ob = bpy.context.view_layer.objects.active
mod = A.text_modifier(ob)
R.set_modifier_input(mod, "Bevel", True)
bpy.ops.easytext.level_add()
bpy.ops.easytext.preset(preset="BOUNCE")
R.set_modifier_input(mod, "Start", 1)
R.set_modifier_input(mod, "Duration", 30)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 12
NAME = ob.name


def describe(o, frame):
    scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.data
    zs = [v.co.z for v in me.vertices] or [0.0]
    ys = [(ev.matrix_world @ v.co).z for v in me.vertices] or [0.0]
    return {
        "verts": len(me.vertices), "faces": len(me.polygons),
        "materials": [m.name if m else None for m in me.materials],
        "used slots": sorted({p.material_index for p in me.polygons}),
        "uv": [u.name for u in me.uv_layers],
        "attributes": sorted(a.name for a in me.attributes if not a.name.startswith(".") and a.name not in ("position", "sharp_face", "material_index", "sharp_edge")),
        "top z (world)": round(max(ys), 3),
    }

src = {f: describe(ob, f) for f in (1, 6, 12)}
for f, d in src.items():
    print(f"[export] source frame {f}: {d}")

jobs = {
    "usd": lambda p: bpy.ops.wm.usd_export(filepath=p, export_animation=True, selected_objects_only=False),
    "abc": lambda p: bpy.ops.wm.alembic_export(filepath=p, start=1, end=12, selected=False),
    "glb": lambda p: bpy.ops.export_scene.gltf(filepath=p, export_apply=True, export_animations=True),
}
paths = {}
for ext, job in jobs.items():
    path = os.path.join(OUTDIR, "easytext_export." + ("usdc" if ext == "usd" else ext))
    try:
        scene.frame_set(1)
        res = job(path)
        paths[ext] = path
        print(f"[export] {ext}: written {sorted(res)} {os.path.getsize(path)} bytes")
    except Exception:
        print(f"[export] {ext}: FAILED {traceback.format_exc()[-300:]}")

readers = {
    "usd": lambda p: bpy.ops.wm.usd_import(filepath=p),
    "abc": lambda p: bpy.ops.wm.alembic_import(filepath=p),
    "glb": lambda p: bpy.ops.import_scene.gltf(filepath=p),
}
for ext, path in paths.items():
    try:
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        readers[ext](path)
        meshes = [o for o in bpy.data.objects if o.type == "MESH"]
        print(f"[export] {ext}: read back {len(bpy.data.objects)} objects, {len(meshes)} meshes, modifiers {[m.type for o in meshes for m in o.modifiers]}")
        for o in meshes[:3]:
            for f in (1, 6, 12):
                print(f"[export] {ext}: '{o.name}' frame {f}: {describe(o, f)}")
    except Exception:
        print(f"[export] {ext}: READ FAILED {traceback.format_exc()[-300:]}")
print("[export] done")
