"""Diagnostic report of an Easy Text scene, to paste into a chat.

In Blender: Scripting workspace → Text Editor → Open this file → Run Script (Alt P). The report is printed to the
System Console and copied to the clipboard, so it can be pasted straight away. Nothing in the file is changed.
"""

import bpy


def line(items):
    return ", ".join(str(i) for i in items) if items else "none"


def main():
    out = []
    add = out.append
    scene = bpy.context.scene
    add(f"Blender {bpy.app.version_string} ({bpy.app.build_platform.decode()}), file: {bpy.data.filepath or 'unsaved'}")
    add(
        f"render engine: {scene.render.engine}, frames {scene.frame_start}-{scene.frame_end}, current {scene.frame_current}"
    )
    window = bpy.context.window
    if window is not None:
        areas = line(sorted({a.type for a in window.screen.areas}))
        add(f"workspace: {window.workspace.name}, areas: {areas}")

    addons = [a.module for a in bpy.context.preferences.addons if "easy_text" in a.module]
    add(f"Easy Text add-on enabled: {line(addons)}; sidebar panel registered: {hasattr(bpy.types, 'EASYTEXT_PT_text')}")

    groups = [g for g in bpy.data.node_groups if g.name.startswith(("ET ", ".ET ", "Easy Text"))]
    add(f"node groups ({len(groups)}): " + line(f"{g.name} [{len(g.nodes)} nodes]" for g in groups))
    undefined = [(g.name, n.name) for g in groups for n in g.nodes if n.bl_idname == "NodeUndefined"]
    add(f"undefined nodes: {line(undefined)}")

    for ob in scene.objects:
        for mod in ob.modifiers:
            if mod.type != "NODES" or mod.node_group is None:
                continue
            if not mod.node_group.name.startswith(("ET ", "Easy Text")):
                continue
            warnings = [f"{w.type}: {w.message}" for w in mod.node_warnings]
            add(f"object '{ob.name}': modifier '{mod.name}' -> {mod.node_group.name}, warnings: {line(warnings)}")
            if ob.type == "MESH":
                depsgraph = bpy.context.evaluated_depsgraph_get()
                ev = ob.evaluated_get(depsgraph)
                mesh = ev.data
                attrs = [a.name for a in mesh.attributes if not a.name.startswith(".")]
                add(
                    f"    evaluated: {len(mesh.vertices)} vertices, {len(mesh.polygons)} faces, attributes {line(attrs)}"
                )
                add(
                    f"    material slots: {line(s.material.name if s.material else '(empty)' for s in ev.material_slots)}"
                )
            if mod.node_group.name == "ET Light Rig":
                geo = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).evaluated_geometry()
                points = geo.instances_pointcloud()
                add(f"    light instances: {len(points.points) if points else 0}")

    cam = scene.camera
    if cam is not None:
        cons = line(f"{c.type}->{c.target.name if c.target else None}" for c in cam.constraints)
        add(f"camera '{cam.name}': lens {cam.data.lens:.0f} mm, constraints: {cons}")
    else:
        add("camera: none")
    fonts = line(f"{f.name} ({f.filepath})" for f in bpy.data.fonts)
    add(f"fonts: {fonts}")
    mats = line(m.name for m in bpy.data.materials if m.name.startswith("ET "))
    add(f"materials: {mats}")

    report = "\n".join(out)
    print("\n=== Easy Text report ===\n" + report + "\n=== end ===\n")
    try:
        bpy.context.window_manager.clipboard = report
        print("(copied to the clipboard)")
    except Exception:
        pass
    return report


main()
