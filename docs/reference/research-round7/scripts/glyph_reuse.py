"""Letters as instances of their glyph against letters realized first. Blender 5.3.1, a real font."""
import json, statistics, sys, time
import bpy

OUT = sys.argv[sys.argv.index("--") + 1]
font = bpy.data.fonts.load("C:/Windows/Fonts/arial.ttf")
BLOCK = "\n".join(["DIRECTED BY", "ALEX MUSTERMANN", "WRITTEN BY", "SAM BEISPIEL", "PRODUCED BY", "KIM EXAMPLE",
                   "DIRECTOR OF PHOTOGRAPHY", "ROBIN SAMPLE", "EDITED BY", "CHRIS MUSTER", "MUSIC BY", "PAT NIEMAND"])
results = {}


def build(text, realize_first, heavy, animate=False, realize_last=True):
    tree = bpy.data.node_groups.new("t", "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    out = tree.nodes.new("NodeGroupOutput")
    s2c = tree.nodes.new("GeometryNodeStringToCurves")
    s2c.inputs["String"].default_value = text
    s2c.inputs["Font"].default_value = font
    geo = s2c.outputs["Curve Instances"]

    def add(idname, socket_in=0, **values):
        nonlocal geo
        node = tree.nodes.new(idname)
        tree.links.new(geo, node.inputs[socket_in])
        for key, value in values.items():
            node.inputs[key].default_value = value
        geo = node.outputs[0]
        return node

    if realize_first:
        add("GeometryNodeRealizeInstances")
    add("GeometryNodeFillCurve")
    add("GeometryNodeExtrudeMesh", **{"Offset Scale": 0.2})
    if heavy:
        add("GeometryNodeSubdivideMesh", Level=2)
        add("GeometryNodeTriangulate")
    if animate:
        node = tree.nodes.new("GeometryNodeInputSceneTime")
        index = tree.nodes.new("GeometryNodeInputIndex")
        math = tree.nodes.new("ShaderNodeMath")
        math.operation = "MULTIPLY"
        tree.links.new(node.outputs["Frame"], math.inputs[0])
        tree.links.new(index.outputs[0], math.inputs[1])
        sine = tree.nodes.new("ShaderNodeMath")
        sine.operation = "SINE"
        tree.links.new(math.outputs[0], sine.inputs[0])
        comb = tree.nodes.new("ShaderNodeCombineXYZ")
        tree.links.new(sine.outputs[0], comb.inputs[2])
        if realize_first:
            mover = add("GeometryNodeSetPosition")
            tree.links.new(comb.outputs[0], mover.inputs["Offset"])
        else:
            mover = add("GeometryNodeTranslateInstances")
            tree.links.new(comb.outputs[0], mover.inputs["Translation"])
    if not realize_first and realize_last:
        add("GeometryNodeRealizeInstances")
    tree.links.new(geo, out.inputs[0])
    return tree


def run(label, tree, frames=False):
    ob = bpy.data.objects.new(label, bpy.data.meshes.new(label))
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("GN", "NODES").node_group = tree
    dg = bpy.context.evaluated_depsgraph_get()
    wall = []
    for i in range(8):
        if frames:
            start = time.perf_counter()
            bpy.context.scene.frame_set(5 + i)
            dg = bpy.context.evaluated_depsgraph_get()
        else:
            ob.update_tag(refresh={"DATA"})
            start = time.perf_counter()
            dg.update()
        wall.append((time.perf_counter() - start) * 1000.0)
    ev = ob.evaluated_get(dg)
    results[label] = {"ms": round(statistics.median(wall[2:]), 1), "verts": len(ev.data.vertices)}
    print(f"[glyph] {label:<70} {results[label]['ms']:>8} ms  verts {results[label]['verts']}")
    bpy.data.objects.remove(ob)


for copies in (1, 10):
    text = "\n".join([BLOCK] * copies)
    n = sum(1 for c in text if not c.isspace())
    unique = len({c for c in text if not c.isspace()})
    tag = f"{n} letters ({unique} different)"
    for heavy in (False, True):
        kind = "fill, extrude, subdivide" if heavy else "fill, extrude"
        run(f"{tag}, {kind}: every letter built", build(text, True, heavy))
        run(f"{tag}, {kind}: each glyph built once, then copies", build(text, False, heavy))
    run(f"{tag}, heavy, per frame, letters move: every letter built", build(text, True, True, animate=True), frames=True)
    run(f"{tag}, heavy, per frame, letters move: glyph once, copies", build(text, False, True, animate=True), frames=True)
    run(f"{tag}, heavy, per frame, letters move: glyph once, left as instances", build(text, False, True, animate=True, realize_last=False), frames=True)

json.dump(results, open(OUT, "w"), indent=1)
print("[glyph] done")
