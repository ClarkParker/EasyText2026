"""What does Geometry Nodes compute once, what again? Small measured cases in Blender 5.3.1.

Run: blender -b --factory-startup --python fieldbench.py -- <out.json>
"""

import json
import statistics
import sys
import time

import bpy

OUT = sys.argv[sys.argv.index("--") + 1]
GRID = 700  # 490,000 points
results = {}


def new_tree(name):
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    out = tree.nodes.new("NodeGroupOutput")
    return tree, out


def grid(tree):
    node = tree.nodes.new("GeometryNodeMeshGrid")
    node.inputs["Vertices X"].default_value = GRID
    node.inputs["Vertices Y"].default_value = GRID
    return node.outputs["Mesh"]


def chain(tree, length=24, seed=0.37):
    """A float field that costs something: two noise textures and a row of math nodes on the position."""
    pos = tree.nodes.new("GeometryNodeInputPosition")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.0 + seed
    tree.links.new(pos.outputs[0], noise.inputs["Vector"])
    value = noise.outputs[0]
    for i in range(length):
        math = tree.nodes.new("ShaderNodeMath")
        math.operation = "SINE" if i % 2 == 0 else "ADD"
        tree.links.new(value, math.inputs[0])
        if math.operation == "ADD":
            math.inputs[1].default_value = seed
        value = math.outputs[0]
    noise2 = tree.nodes.new("ShaderNodeTexNoise")
    noise2.noise_dimensions = "1D"
    tree.links.new(value, noise2.inputs["W"])
    return noise2.outputs[0]


def store(tree, geometry, name, value):
    node = tree.nodes.new("GeometryNodeStoreNamedAttribute")
    node.data_type = "FLOAT"
    node.domain = "POINT"
    node.inputs["Name"].default_value = name
    tree.links.new(geometry, node.inputs["Geometry"])
    tree.links.new(value, node.inputs["Value"])
    return node.outputs["Geometry"]


def run(name, tree):
    mesh = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("GN", "NODES")
    mod.node_group = tree
    dg = bpy.context.evaluated_depsgraph_get()
    wall, inner = [], []
    for i in range(8):
        ob.update_tag(refresh={"DATA"})
        start = time.perf_counter()
        dg.update()
        wall.append((time.perf_counter() - start) * 1000.0)
        inner.append(ob.evaluated_get(dg).modifiers[0].execution_time * 1000.0)
    ev = ob.evaluated_get(dg)
    results[name] = {
        "wall_ms": round(statistics.median(wall[2:]), 1),
        "modifier_ms": round(statistics.median(inner[2:]), 1),
        "points": len(ev.data.vertices) if ev.type == "MESH" else None,
    }
    print(f"[bench] {name:<44} wall {results[name]['wall_ms']:>7} ms  modifier {results[name]['modifier_ms']:>7} ms")
    bpy.data.objects.remove(ob)


# 0: the grid alone
tree, out = new_tree("0 grid alone")
tree.links.new(grid(tree), out.inputs[0])
run("0 grid alone", tree)

# 1: one field, stored once
tree, out = new_tree("1 one field, one use")
tree.links.new(store(tree, grid(tree), "a", chain(tree)), out.inputs[0])
run("1 one field, one use", tree)

# 2: the same socket wired into two stores
tree, out = new_tree("2 one field, wired into two uses")
value = chain(tree)
geo = store(tree, grid(tree), "a", value)
tree.links.new(store(tree, geo, "b", value), out.inputs[0])
run("2 one field, wired into two uses", tree)

# 3: the same field built twice
tree, out = new_tree("3 the same field built twice")
geo = store(tree, grid(tree), "a", chain(tree))
tree.links.new(store(tree, geo, "b", chain(tree)), out.inputs[0])
run("3 the same field built twice", tree)

# 4: captured once, used twice
tree, out = new_tree("4 captured once, two uses")
capture = tree.nodes.new("GeometryNodeCaptureAttribute")
capture.capture_items.new("FLOAT", "Value")
tree.links.new(grid(tree), capture.inputs[0])
tree.links.new(chain(tree), capture.inputs[1])
geo = store(tree, capture.outputs[0], "a", capture.outputs[1])
tree.links.new(store(tree, geo, "b", capture.outputs[1]), out.inputs[0])
run("4 captured once, two uses", tree)

# 5: the field in a node group, the group used twice with the same inputs
inner = bpy.data.node_groups.new("Field Group", "GeometryNodeTree")
inner.interface.new_socket(name="Value", in_out="OUTPUT", socket_type="NodeSocketFloat")
inner_out = inner.nodes.new("NodeGroupOutput")
inner.links.new(chain(inner), inner_out.inputs[0])
tree, out = new_tree("5 field as a group, used twice")
g1 = tree.nodes.new("GeometryNodeGroup")
g1.node_tree = inner
g2 = tree.nodes.new("GeometryNodeGroup")
g2.node_tree = inner
geo = store(tree, grid(tree), "a", g1.outputs[0])
tree.links.new(store(tree, geo, "b", g2.outputs[0]), out.inputs[0])
run("5 field as a group, used twice", tree)

# 5b: the group once, wired into two uses
tree, out = new_tree("5b field as a group, one node, two uses")
g1 = tree.nodes.new("GeometryNodeGroup")
g1.node_tree = inner
geo = store(tree, grid(tree), "a", g1.outputs[0])
tree.links.new(store(tree, geo, "b", g1.outputs[0]), out.inputs[0])
run("5b field as a group, one node, two uses", tree)

# 6: stored as a named attribute once, read back twice
tree, out = new_tree("6 stored once, read by name twice")
geo = store(tree, grid(tree), "tmp", chain(tree))
read = tree.nodes.new("GeometryNodeInputNamedAttribute")
read.data_type = "FLOAT"
read.inputs["Name"].default_value = "tmp"
geo = store(tree, geo, "a", read.outputs[0])
tree.links.new(store(tree, geo, "b", read.outputs[0]), out.inputs[0])
run("6 stored once, read by name twice", tree)


def heavy_geometry(tree, geometry):
    sub = tree.nodes.new("GeometryNodeSubdivideMesh")
    sub.inputs["Level"].default_value = 1
    tree.links.new(geometry, sub.inputs["Mesh"])
    tri = tree.nodes.new("GeometryNodeTriangulate")
    tree.links.new(sub.outputs[0], tri.inputs["Mesh"])
    return tri.outputs[0]


def small_grid(tree):
    node = tree.nodes.new("GeometryNodeMeshGrid")
    node.inputs["Vertices X"].default_value = 300
    node.inputs["Vertices Y"].default_value = 300
    return node.outputs["Mesh"]


# 7: a geometry result read by two consumers
tree, out = new_tree("7 geometry built once, two readers")
geo = heavy_geometry(tree, small_grid(tree))
join = tree.nodes.new("GeometryNodeJoinGeometry")
t1 = tree.nodes.new("GeometryNodeTransform")
t1.inputs["Translation"].default_value = (2.0, 0.0, 0.0)
tree.links.new(geo, t1.inputs[0])
tree.links.new(geo, join.inputs[0])
tree.links.new(t1.outputs[0], join.inputs[0])
tree.links.new(join.outputs[0], out.inputs[0])
run("7 geometry built once, two readers", tree)

# 8: the same geometry chain built twice
tree, out = new_tree("8 the same geometry chain built twice")
join = tree.nodes.new("GeometryNodeJoinGeometry")
t1 = tree.nodes.new("GeometryNodeTransform")
t1.inputs["Translation"].default_value = (2.0, 0.0, 0.0)
tree.links.new(heavy_geometry(tree, small_grid(tree)), t1.inputs[0])
tree.links.new(heavy_geometry(tree, small_grid(tree)), join.inputs[0])
tree.links.new(t1.outputs[0], join.inputs[0])
tree.links.new(join.outputs[0], out.inputs[0])
run("8 the same geometry chain built twice", tree)

# 9: instances of one geometry against realized copies
for realize in (False, True):
    label = "9b 200 copies, realized" if realize else "9a 200 copies as instances"
    tree, out = new_tree(label)
    points = tree.nodes.new("GeometryNodeMeshLine")
    points.inputs["Count"].default_value = 200
    inst = tree.nodes.new("GeometryNodeInstanceOnPoints")
    tree.links.new(points.outputs[0], inst.inputs["Points"])
    small = tree.nodes.new("GeometryNodeMeshGrid")
    small.inputs["Vertices X"].default_value = 60
    small.inputs["Vertices Y"].default_value = 60
    tree.links.new(small.outputs[0], inst.inputs["Instance"])
    geo = inst.outputs[0]
    if realize:
        node = tree.nodes.new("GeometryNodeRealizeInstances")
        tree.links.new(geo, node.inputs[0])
        geo = node.outputs[0]
    setpos = tree.nodes.new("GeometryNodeSetPosition")
    tree.links.new(geo, setpos.inputs[0])
    tree.links.new(setpos.outputs[0], out.inputs[0])
    run(label, tree)

# 10: Switch with a plain boolean: is the unused branch computed?
for kind in ("geometry", "field"):
    for flag in (False, True):
        label = f"10 switch of a {kind}, expensive side {'chosen' if flag else 'not chosen'}"
        tree, out = new_tree(label)
        switch = tree.nodes.new("GeometryNodeSwitch")
        switch.inputs[0].default_value = flag
        if kind == "geometry":
            switch.input_type = "GEOMETRY"
            tree.links.new(small_grid(tree), switch.inputs[1])
            tree.links.new(heavy_geometry(tree, small_grid(tree)), switch.inputs[2])
            tree.links.new(switch.outputs[0], out.inputs[0])
        else:
            switch.input_type = "FLOAT"
            cheap = tree.nodes.new("ShaderNodeValue")
            tree.links.new(cheap.outputs[0], switch.inputs[1])
            tree.links.new(chain(tree), switch.inputs[2])
            tree.links.new(store(tree, grid(tree), "a", switch.outputs[0]), out.inputs[0])
        run(label, tree)

with open(OUT, "w", encoding="utf-8") as handle:
    json.dump(results, handle, indent=1)
print("[bench] done")
