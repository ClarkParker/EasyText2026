import statistics, sys, time, traceback
import bpy
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
tree = bpy.data.node_groups.new("bake", "GeometryNodeTree")
tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
out = tree.nodes.new("NodeGroupOutput")
grid = tree.nodes.new("GeometryNodeMeshGrid")
grid.inputs["Vertices X"].default_value = 220
grid.inputs["Vertices Y"].default_value = 220
sub = tree.nodes.new("GeometryNodeSubdivideMesh")
tree.links.new(grid.outputs[0], sub.inputs[0])
tri = tree.nodes.new("GeometryNodeTriangulate")
tree.links.new(sub.outputs[0], tri.inputs[0])
bake = tree.nodes.new("GeometryNodeBake")
print("[bake] node sockets in:", [(s.name, s.bl_idname) for s in bake.inputs], "out:", [s.name for s in bake.outputs], "items:", [i.name for i in bake.bake_items])
bake.bake_items.new("GEOMETRY", "Geometry")
print("[bake] after adding an item:", [s.name for s in bake.inputs], [s.name for s in bake.outputs])
tree.links.new(tri.outputs[0], bake.inputs["Geometry"])
t = tree.nodes.new("GeometryNodeInputSceneTime")
comb = tree.nodes.new("ShaderNodeCombineXYZ")
tree.links.new(t.outputs["Frame"], comb.inputs[0])
tr = tree.nodes.new("GeometryNodeTransform")
tree.links.new(bake.outputs["Geometry"], tr.inputs[0])
tree.links.new(comb.outputs[0], tr.inputs["Translation"])
tree.links.new(tr.outputs[0], out.inputs[0])
ob = bpy.data.objects.new("baked", bpy.data.meshes.new("baked"))
bpy.context.scene.collection.objects.link(ob)
mod = ob.modifiers.new("GN", "NODES")
mod.node_group = tree


def frames():
    wall = []
    for i in range(8):
        start = time.perf_counter()
        bpy.context.scene.frame_set(10 + i)
        dg = bpy.context.evaluated_depsgraph_get()
        wall.append((time.perf_counter() - start) * 1000.0)
    ev = ob.evaluated_get(dg)
    return round(statistics.median(wall[2:]), 1), len(ev.data.vertices), round(ev.data.vertices[0].co.x, 2) if ev.data.vertices else None

print("[bake] not baked, per frame (ms, verts, x of vertex 0):", frames())
b = mod.bakes[0]
b.bake_mode = "STILL"
for target in ("PACKED", "DISK"):
    try:
        b.bake_target = target
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            res = bpy.ops.object.geometry_node_bake_single(session_uid=ob.session_uid, modifier_name=mod.name, bake_id=b.bake_id)
        print(f"[bake] baked as {target}: {sorted(res)}; per frame (ms, verts, x of vertex 0): {frames()}")
        bpy.context.scene.frame_set(40)
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        print("[bake] frame 40: x of vertex 0:", round(ev.data.vertices[0].co.x, 2) if ev.data.vertices else None)
        break
    except Exception as exc:
        print(f"[bake] {target} failed:", str(exc)[:300])
print("[bake] done")
