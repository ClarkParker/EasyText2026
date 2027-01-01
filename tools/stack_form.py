"""Prototype for the form of the effect stack (docs/08 §3j C5, order 28 d): entries as modifiers of their own
against slots inside one tree. Runs outside the product groups, on test trees built here.

Run: PYTHONPATH=src python -I tools/stack_form.py            (bpy wheel 5.3.1; the venv of the build)
     blender -b --factory-startup --python tools/stack_form.py

Three stages of a text pipeline are built as groups: A makes the letters (String to Curves, the letter index
stored on the instances, a captured letter index as a field output), B moves the letters (an entry on the
letters hook: it reads the index on the instances), C realizes, fills and extrudes (the mesh hook). They are
evaluated (1) as three modifiers, (2) as one tree that calls the three groups, (3) as one tree with three
entry slots behind a bool each, two of them off. Measured: the execution time of every modifier (least of the
repeats), what arrives at the next modifier (instances, their attributes, the curves, a captured field), and
whether a change in the last modifier lets the first one run again.
"""

import sys
import time

import bpy

TEXT = "Easy Text Stack Form"
CREDITS = "\n".join(["Directed by Someone Special", "Written by Another Name"] * 6)  # 12 lines, 2 words each
REPEATS = 7


def _tree(name):
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.is_modifier = True
    gi = tree.nodes.new("NodeGroupInput")
    go = tree.nodes.new("NodeGroupOutput")
    return tree, gi, go


def _sock(tree, name, in_out, socket_type, **props):
    item = tree.interface.new_socket(name, in_out=in_out, socket_type=socket_type)
    for key, value in props.items():
        setattr(item, key, value)
    return item


def stage_a():
    """Letters as instances: letter index on the instance domain, the same index captured as a field output."""
    tree, gi, go = _tree("Stage A Letters")
    _sock(tree, "Geometry", "INPUT", "NodeSocketGeometry")
    _sock(tree, "Text", "INPUT", "NodeSocketString")
    _sock(tree, "Geometry", "OUTPUT", "NodeSocketGeometry")
    _sock(tree, "Captured", "OUTPUT", "NodeSocketFloat", attribute_domain="INSTANCE")
    s2c = tree.nodes.new("GeometryNodeStringToCurves")
    s2c.inputs["Size"].default_value = 0.2
    tree.links.new(gi.outputs["Text"], s2c.inputs["String"])
    index = tree.nodes.new("GeometryNodeInputIndex")
    store = tree.nodes.new("GeometryNodeStoreNamedAttribute")
    store.domain = "INSTANCE"
    store.data_type = "INT"
    store.inputs["Name"].default_value = "letter"
    tree.links.new(s2c.outputs["Curve Instances"], store.inputs["Geometry"])
    tree.links.new(index.outputs["Index"], store.inputs["Value"])
    capture = tree.nodes.new("GeometryNodeCaptureAttribute")
    capture.domain = "INSTANCE"
    capture.capture_items.new("FLOAT", "Captured")
    tree.links.new(store.outputs["Geometry"], capture.inputs["Geometry"])
    tree.links.new(index.outputs["Index"], capture.inputs["Captured"])
    tree.links.new(capture.outputs["Geometry"], go.inputs["Geometry"])
    tree.links.new(capture.outputs["Captured"], go.inputs["Captured"])
    return tree


def stage_b():
    """An entry on the letters hook: lift every letter by its index (reads the instance attribute)."""
    tree, gi, go = _tree("Stage B Letter Entry")
    _sock(tree, "Geometry", "INPUT", "NodeSocketGeometry")
    _sock(tree, "Lift", "INPUT", "NodeSocketFloat").default_value = 0.01
    _sock(tree, "Geometry", "OUTPUT", "NodeSocketGeometry")
    named = tree.nodes.new("GeometryNodeInputNamedAttribute")
    named.data_type = "INT"
    named.inputs["Name"].default_value = "letter"
    mul = tree.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    tree.links.new(named.outputs["Attribute"], mul.inputs[0])
    tree.links.new(gi.outputs["Lift"], mul.inputs[1])
    combine = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(mul.outputs[0], combine.inputs["Z"])
    translate = tree.nodes.new("GeometryNodeTranslateInstances")
    tree.links.new(gi.outputs["Geometry"], translate.inputs["Instances"])
    tree.links.new(combine.outputs["Vector"], translate.inputs["Translation"])
    tree.links.new(translate.outputs["Instances"], go.inputs["Geometry"])
    return tree


def stage_c():
    """The mesh hook: realize, fill, extrude."""
    tree, gi, go = _tree("Stage C Mesh")
    _sock(tree, "Geometry", "INPUT", "NodeSocketGeometry")
    _sock(tree, "Depth", "INPUT", "NodeSocketFloat").default_value = 0.05
    _sock(tree, "Geometry", "OUTPUT", "NodeSocketGeometry")
    realize = tree.nodes.new("GeometryNodeRealizeInstances")
    fill = tree.nodes.new("GeometryNodeFillCurve")
    extrude = tree.nodes.new("GeometryNodeExtrudeMesh")
    extrude.mode = "FACES"
    tree.links.new(gi.outputs["Geometry"], realize.inputs["Geometry"])
    tree.links.new(realize.outputs["Geometry"], fill.inputs["Curve"])
    tree.links.new(fill.outputs["Mesh"], extrude.inputs["Mesh"])
    tree.links.new(gi.outputs["Depth"], extrude.inputs["Offset Scale"])
    tree.links.new(extrude.outputs["Mesh"], go.inputs["Geometry"])
    return tree


def one_tree(a, b, c, slots=0):
    """One tree that calls A, then B (once, or as `slots` entries behind a bool each), then C."""
    tree, gi, go = _tree("One Tree" if not slots else f"One Tree {slots} Slots")
    _sock(tree, "Geometry", "INPUT", "NodeSocketGeometry")
    _sock(tree, "Text", "INPUT", "NodeSocketString")
    _sock(tree, "Lift", "INPUT", "NodeSocketFloat").default_value = 0.01
    _sock(tree, "Depth", "INPUT", "NodeSocketFloat").default_value = 0.05
    for i in range(slots):
        _sock(tree, f"Entry {i + 1}", "INPUT", "NodeSocketBool").default_value = i == 0
    _sock(tree, "Geometry", "OUTPUT", "NodeSocketGeometry")
    na = tree.nodes.new("GeometryNodeGroup")
    na.node_tree = a
    tree.links.new(gi.outputs["Text"], na.inputs["Text"])
    last = na.outputs["Geometry"]
    for i in range(max(slots, 1)):
        nb = tree.nodes.new("GeometryNodeGroup")
        nb.node_tree = b
        tree.links.new(last, nb.inputs["Geometry"])
        tree.links.new(gi.outputs["Lift"], nb.inputs["Lift"])
        if slots:
            switch = tree.nodes.new("GeometryNodeSwitch")
            switch.input_type = "GEOMETRY"
            tree.links.new(gi.outputs[f"Entry {i + 1}"], switch.inputs["Switch"])
            tree.links.new(last, switch.inputs["False"])
            tree.links.new(nb.outputs["Geometry"], switch.inputs["True"])
            last = switch.outputs["Output"]
        else:
            last = nb.outputs["Geometry"]
    nc = tree.nodes.new("GeometryNodeGroup")
    nc.node_tree = c
    tree.links.new(last, nc.inputs["Geometry"])
    tree.links.new(gi.outputs["Depth"], nc.inputs["Depth"])
    tree.links.new(nc.outputs["Geometry"], go.inputs["Geometry"])
    return tree


def _identifier(tree, name):
    return next(i for i in tree.interface.items_tree if i.item_type == "SOCKET" and i.name == name).identifier


def slot(mod, name):
    """The input slot of a Nodes modifier in Blender 5.3: `mod.properties.inputs.<identifier>.value`."""
    return getattr(mod.properties.inputs, _identifier(mod.node_group, name))


def name_output(mod, name, attribute_name):
    """Give a field output of the modifier an attribute name (or "" for none)."""
    outputs = mod.properties.outputs
    identifier = _identifier(mod.node_group, name)
    holder = getattr(outputs, identifier, None)
    if holder is None:
        print("[stack] output slots:", [a for a in dir(outputs) if not a.startswith("_")])
        raise SystemExit("no output slot")
    if hasattr(holder, "attribute_name"):
        holder.attribute_name = attribute_name
    else:
        print("[stack] output slot members:", [a for a in dir(holder) if not a.startswith("_")])
        raise SystemExit("no attribute_name on the output slot")


def modifier(ob, name, tree, **values):
    mod = ob.modifiers.new(name, "NODES")
    tree.interface_update(bpy.context)
    mod.node_group = tree
    bpy.context.view_layer.update()  # the modifier's input slots exist once the tree was evaluated
    for key, value in values.items():
        slot(mod, key).value = value
    return mod


def evaluate(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    t0 = time.perf_counter()
    dg.update()
    wall = (time.perf_counter() - t0) * 1000.0
    ob_eval = ob.evaluated_get(dg)
    return ob_eval, wall


def times(ob, names):
    """Least execution time per modifier over the repeats, and the least wall time of the update."""
    best = {name: 1e9 for name in names}
    wall_best = 1e9
    for _ in range(REPEATS):
        ob.update_tag()
        ob_eval, wall = evaluate(ob)
        wall_best = min(wall_best, wall)
        for name in names:
            best[name] = min(best[name], ob_eval.modifiers[name].execution_time * 1000.0)
    return best, wall_best


def describe(geometry):
    inst = geometry.instances_pointcloud()
    parts = []
    if inst is not None and len(inst.points):
        attrs = {a.name: (a.domain, a.data_type) for a in inst.attributes if not a.name.startswith(".")}
        parts.append(f"{len(inst.points)} instances, attributes {sorted(attrs)}")
    if geometry.mesh is not None and len(geometry.mesh.vertices):
        mesh = geometry.mesh
        attrs = {a.name: a.domain for a in mesh.attributes if not a.name.startswith(".")}
        parts.append(f"mesh {len(mesh.vertices)} vertices, {len(mesh.polygons)} faces, attributes {attrs}")
    if geometry.curves is not None and len(geometry.curves.points):
        parts.append(f"curves {len(geometry.curves.points)} points")
    return "; ".join(parts) or "empty"


def run(text, label):
    print(f"\n[stack] ===== {label}: {len(text.replace(chr(10), ''))} characters")
    a, b, c = stage_a(), stage_b(), stage_c()
    mesh = bpy.data.meshes.new("empty")
    # (1) three modifiers
    ob1 = bpy.data.objects.new("three modifiers", mesh)
    bpy.context.collection.objects.link(ob1)
    ma = modifier(ob1, "A", a, Text=text)
    mb = modifier(ob1, "B", b)
    mc = modifier(ob1, "C", c)
    # what A hands on: evaluate with B and C off
    mb.show_viewport = mc.show_viewport = False
    ob_eval, _ = evaluate(ob1)
    print("[stack] after A:", describe(ob_eval.evaluated_geometry()))
    mb.show_viewport = True
    ob_eval, _ = evaluate(ob1)
    geo = ob_eval.evaluated_geometry()
    inst = geo.instances_pointcloud()
    zs = sorted({round(p.co.z, 3) for p in inst.points}) if inst is not None else []
    print(f"[stack] after A+B: {describe(geo)}; instance z values {zs[:4]}..{zs[-2:]} (B read 'letter' across)")
    mc.show_viewport = True
    ob_eval, _ = evaluate(ob1)
    print("[stack] after A+B+C:", describe(ob_eval.evaluated_geometry()))
    # the captured field: lost without a name, kept as a named attribute with one
    mc.show_viewport = False
    name_output(ma, "Captured", "captured")
    ob_eval, _ = evaluate(ob1)
    print("[stack] A's field output named 'captured', after A+B:", describe(ob_eval.evaluated_geometry()))
    name_output(ma, "Captured", "")
    mc.show_viewport = True
    best, wall = times(ob1, ["A", "B", "C"])
    total = sum(best.values())
    print(
        f"[stack] three modifiers: A {best['A']:.2f} + B {best['B']:.2f} + C {best['C']:.2f} = {total:.2f} ms, "
        f"depsgraph update {wall:.2f} ms"
    )
    # a change in C only: do A and B run again?
    before = best["A"]
    slot(mc, "Depth").value = 0.07
    ob_eval, wall_c = evaluate(ob1)
    again = ob_eval.modifiers["A"].execution_time * 1000.0
    print(
        f"[stack] Depth of C changed: A ran {again:.2f} ms (before {before:.2f}), update {wall_c:.2f} ms: "
        f"{'the whole stack runs again' if again > 0.0 else 'A did not run'}"
    )
    # (2) one tree
    ob2 = bpy.data.objects.new("one tree", mesh)
    bpy.context.collection.objects.link(ob2)
    modifier(ob2, "Text", one_tree(a, b, c), Text=text)
    best2, wall2 = times(ob2, ["Text"])
    print(f"[stack] one tree: {best2['Text']:.2f} ms, depsgraph update {wall2:.2f} ms")
    # (3) one tree with three slots, one on
    ob3 = bpy.data.objects.new("one tree slots", mesh)
    bpy.context.collection.objects.link(ob3)
    modifier(ob3, "Text", one_tree(a, b, c, slots=3), Text=text)
    best3, wall3 = times(ob3, ["Text"])
    print(f"[stack] one tree, 3 entry slots (1 on): {best3['Text']:.2f} ms, depsgraph update {wall3:.2f} ms")
    # a non-nodes modifier between B and C: what does it see?
    ob4 = bpy.data.objects.new("foreign modifier between", mesh)
    bpy.context.collection.objects.link(ob4)
    modifier(ob4, "A", a, Text=text)
    modifier(ob4, "B", b)
    sub = ob4.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = 1
    modifier(ob4, "C", c)
    ob_eval, _ = evaluate(ob4)
    print("[stack] A, B, Subdivision, C:", describe(ob_eval.evaluated_geometry()))
    return total, best2["Text"], best3["Text"]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print(f"[stack] Blender {bpy.app.version_string}")
    short = run(TEXT, "short text")
    long = run(CREDITS, "credits block")
    print(
        f"\n[stack] summary (ms, least of {REPEATS}): three modifiers / one tree / one tree with 3 slots: "
        f"short {short[0]:.1f} / {short[1]:.1f} / {short[2]:.1f}; credits {long[0]:.1f} / {long[1]:.1f} / {long[2]:.1f}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
