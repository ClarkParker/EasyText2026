"""Spot checks in Blender 5.3.1: kerning, String to Curves outputs, Repeat zone."""
import statistics, sys, time, traceback
import bpy

font = bpy.data.fonts.load("C:/Windows/Fonts/arial.ttf")


def new_tree(name):
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    return tree, tree.nodes.new("NodeGroupOutput")


def evaluate(tree, name="o"):
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("GN", "NODES").node_group = tree
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    return ob, ob.evaluated_get(dg)


# 1: outputs of String to Curves
s = bpy.data.node_groups.new("x", "GeometryNodeTree").nodes.new("GeometryNodeStringToCurves")
print("[s2c] inputs :", [i.name for i in s.inputs])
print("[s2c] outputs:", [o.name for o in s.outputs])

# 2: kerning: where does the second letter sit?
def second_x(text):
    tree, out = new_tree(text)
    node = tree.nodes.new("GeometryNodeStringToCurves")
    node.inputs["String"].default_value = text
    node.inputs["Font"].default_value = font
    node.inputs["Size"].default_value = 1.0
    pts = tree.nodes.new("GeometryNodeInstancesToPoints")
    tree.links.new(node.outputs["Curve Instances"], pts.inputs[0])
    verts = tree.nodes.new("GeometryNodePointsToVertices")
    tree.links.new(pts.outputs[0], verts.inputs[0])
    tree.links.new(verts.outputs[0], out.inputs[0])
    ob, ev = evaluate(tree)
    xs = sorted(round(v.co.x, 5) for v in ev.data.vertices)
    bpy.data.objects.remove(ob)
    return xs

for pair in ("AA", "AV", "VA", "VV", "To", "Tx", "LT", "LL"):
    print(f"[kern] {pair}: letter positions {second_x(pair)}")

def heavy(tree, n=220):
    grid = tree.nodes.new("GeometryNodeMeshGrid")
    grid.inputs["Vertices X"].default_value = n
    grid.inputs["Vertices Y"].default_value = n
    sub = tree.nodes.new("GeometryNodeSubdivideMesh")
    tree.links.new(grid.outputs[0], sub.inputs[0])
    tri = tree.nodes.new("GeometryNodeTriangulate")
    tree.links.new(sub.outputs[0], tri.inputs[0])
    return tri.outputs[0]


# 4: Repeat zone against copies
try:
    def bbox(tree, geometry):
        node = tree.nodes.new("GeometryNodeBoundBox")
        tree.links.new(geometry, node.inputs[0])
        return node.outputs[0]

    def timed(tree, label):
        ob, ev = evaluate(tree, label)
        dg = bpy.context.evaluated_depsgraph_get()
        wall = []
        for i in range(8):
            ob.update_tag(refresh={"DATA"})
            start = time.perf_counter()
            dg.update()
            wall.append((time.perf_counter() - start) * 1000.0)
        print(f"[loop] {label:<52} {statistics.median(wall[2:]):>7.1f} ms")
        bpy.data.objects.remove(ob)

    tree, out = new_tree("copies")
    join = tree.nodes.new("GeometryNodeJoinGeometry")
    for i in range(6):
        tree.links.new(bbox(tree, heavy(tree)), join.inputs[0])
    tree.links.new(join.outputs[0], out.inputs[0])
    timed(tree, "the chain as six copies")

    tree, out = new_tree("repeat")
    rin = tree.nodes.new("GeometryNodeRepeatInput")
    rout = tree.nodes.new("GeometryNodeRepeatOutput")
    rin.pair_with_output(rout)
    rin.inputs["Iterations"].default_value = 6
    join = tree.nodes.new("GeometryNodeJoinGeometry")
    tree.links.new(rin.outputs["Geometry"], join.inputs[0])
    tree.links.new(bbox(tree, heavy(tree)), join.inputs[0])
    tree.links.new(join.outputs[0], rout.inputs["Geometry"])
    tree.links.new(rout.outputs["Geometry"], out.inputs[0])
    timed(tree, "the chain once inside a Repeat zone, six rounds")

    tree, out = new_tree("repeat2")
    rin = tree.nodes.new("GeometryNodeRepeatInput")
    rout = tree.nodes.new("GeometryNodeRepeatOutput")
    rin.pair_with_output(rout)
    rin.inputs["Iterations"].default_value = 6
    join = tree.nodes.new("GeometryNodeJoinGeometry")
    tree.links.new(rin.outputs["Geometry"], join.inputs[0])
    # each round differs: the grid size depends on the iteration
    grid = tree.nodes.new("GeometryNodeMeshGrid")
    grid.inputs["Vertices Y"].default_value = 220
    add = tree.nodes.new("ShaderNodeMath")
    add.inputs[1].default_value = 220
    tree.links.new(rin.outputs["Iteration"], add.inputs[0])
    tree.links.new(add.outputs[0], grid.inputs["Vertices X"])
    sub = tree.nodes.new("GeometryNodeSubdivideMesh")
    tree.links.new(grid.outputs[0], sub.inputs[0])
    tri = tree.nodes.new("GeometryNodeTriangulate")
    tree.links.new(sub.outputs[0], tri.inputs[0])
    tree.links.new(bbox(tree, tri.outputs[0]), join.inputs[0])
    tree.links.new(join.outputs[0], rout.inputs["Geometry"])
    tree.links.new(rout.outputs["Geometry"], out.inputs[0])
    timed(tree, "Repeat zone, six rounds, each round its own input")
except Exception:
    print("[loop] ERROR", traceback.format_exc()[-500:])
print("[verify] done")
