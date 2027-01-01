"""Second part: geometry chains, a field condition, and what a frame change recomputes."""
import json, statistics, sys, time
import bpy

OUT = sys.argv[sys.argv.index("--") + 1]
results = {}


def new_tree(name):
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    return tree, tree.nodes.new("NodeGroupOutput")


def small_grid(tree, n=220):
    node = tree.nodes.new("GeometryNodeMeshGrid")
    node.inputs["Vertices X"].default_value = n
    node.inputs["Vertices Y"].default_value = n
    return node.outputs["Mesh"]


def heavy(tree, geometry):
    sub = tree.nodes.new("GeometryNodeSubdivideMesh")
    sub.inputs["Level"].default_value = 1
    tree.links.new(geometry, sub.inputs["Mesh"])
    tri = tree.nodes.new("GeometryNodeTriangulate")
    tree.links.new(sub.outputs[0], tri.inputs["Mesh"])
    return tri.outputs[0]


def bbox(tree, geometry):
    node = tree.nodes.new("GeometryNodeBoundBox")
    tree.links.new(geometry, node.inputs[0])
    return node.outputs[0]


def run(name, tree, frames=False):
    mesh = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("GN", "NODES")
    mod.node_group = tree
    dg = bpy.context.evaluated_depsgraph_get()
    wall = []
    for i in range(8):
        if frames:
            start = time.perf_counter()
            bpy.context.scene.frame_set(10 + i)
            dg = bpy.context.evaluated_depsgraph_get()
        else:
            ob.update_tag(refresh={"DATA"})
            start = time.perf_counter()
            dg.update()
        wall.append((time.perf_counter() - start) * 1000.0)
    results[name] = round(statistics.median(wall[2:]), 1)
    print(f"[bench] {name:<58} {results[name]:>7} ms")
    bpy.data.objects.remove(ob)


for copies in (1, 6):
    tree, out = new_tree("g")
    join = tree.nodes.new("GeometryNodeJoinGeometry")
    geo = heavy(tree, small_grid(tree))
    for i in range(6):
        if copies == 6 and i > 0:
            geo = heavy(tree, small_grid(tree))
        tree.links.new(bbox(tree, geo), join.inputs[0])
    tree.links.new(join.outputs[0], out.inputs[0])
    run(f"7 heavy geometry chain built {copies}x, six readers", tree)

# 11: Switch with a field as the condition: both sides computed?
tree, out = new_tree("f")
grid = tree.nodes.new("GeometryNodeMeshGrid")
grid.inputs["Vertices X"].default_value = 700
grid.inputs["Vertices Y"].default_value = 700
pos = tree.nodes.new("GeometryNodeInputPosition")
noise = tree.nodes.new("ShaderNodeTexNoise")
tree.links.new(pos.outputs[0], noise.inputs["Vector"])
value = noise.outputs[0]
for i in range(24):
    math = tree.nodes.new("ShaderNodeMath")
    math.operation = "SINE" if i % 2 == 0 else "ADD"
    tree.links.new(value, math.inputs[0])
    value = math.outputs[0]
for never_true, label in ((True, "11a field condition that is never true"), (False, "11b field condition, a plain False")):
    switch = tree.nodes.new("GeometryNodeSwitch")
    switch.input_type = "FLOAT"
    if never_true:
        index = tree.nodes.new("GeometryNodeInputIndex")
        compare = tree.nodes.new("FunctionNodeCompare")
        compare.data_type = "INT"
        compare.operation = "LESS_THAN"
        live = [s for s in compare.inputs if s.enabled]
        tree.links.new(index.outputs[0], live[0])
        live[1].default_value = -1
        tree.links.new(compare.outputs[0], switch.inputs[0])
    else:
        switch.inputs[0].default_value = False
    tree.links.new(value, switch.inputs[2])
    st = tree.nodes.new("GeometryNodeStoreNamedAttribute")
    st.data_type = "FLOAT"
    st.inputs["Name"].default_value = "a"
    tree.links.new(grid.outputs[0], st.inputs["Geometry"])
    tree.links.new(switch.outputs[0], st.inputs["Value"])
    for ln in list(out.inputs[0].links):
        tree.links.remove(ln)
    tree.links.new(st.outputs[0], out.inputs[0])
    run(label, tree)

# 12: a frame change: static heavy part + a move that depends on the frame
def mover(tree, geometry):
    time_node = tree.nodes.new("GeometryNodeInputSceneTime")
    comb = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(time_node.outputs["Frame"], comb.inputs[0])
    tr = tree.nodes.new("GeometryNodeTransform")
    tree.links.new(geometry, tr.inputs[0])
    tree.links.new(comb.outputs[0], tr.inputs["Translation"])
    return tr.outputs[0]

tree, out = new_tree("t")
tree.links.new(mover(tree, heavy(tree, small_grid(tree))), out.inputs[0])
run("12a frame change: heavy part inside the tree", tree, frames=True)

# the heavy part made once into a mesh object, the tree only reads and moves it
tree0, out0 = new_tree("build")
tree0.links.new(heavy(tree0, small_grid(tree0)), out0.inputs[0])
src = bpy.data.objects.new("Built", bpy.data.meshes.new("Built"))
bpy.context.scene.collection.objects.link(src)
m = src.modifiers.new("GN", "NODES")
m.node_group = tree0
dg = bpy.context.evaluated_depsgraph_get()
dg.update()
baked = bpy.data.meshes.new_from_object(src.evaluated_get(dg))
src.modifiers.clear()
src.data = baked
tree, out = new_tree("t2")
info = tree.nodes.new("GeometryNodeObjectInfo")
info.inputs[0].default_value = src
tree.links.new(mover(tree, info.outputs["Geometry"]), out.inputs[0])
run("12b frame change: heavy part kept as a mesh, tree moves it", tree, frames=True)

# instance of the kept mesh, moved as an instance (no copy of the points)
tree, out = new_tree("t3")
info = tree.nodes.new("GeometryNodeObjectInfo")
info.inputs[0].default_value = src
info.inputs["As Instance"].default_value = True
tree.links.new(mover(tree, info.outputs["Geometry"]), out.inputs[0])
run("12c frame change: kept mesh as an instance, moved", tree, frames=True)

json.dump(results, open(OUT, "w"), indent=1)
print("[bench] done")
