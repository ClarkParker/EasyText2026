"""Inventory of the built node groups: sizes, nesting, flattened size, repeated sub-graphs.

Run: blender -b <file.blend> --factory-startup --python inventory.py -- <out.json>
Reads only. Prints a short summary, writes everything to the JSON file.
"""

import collections
import hashlib
import json
import sys

import bpy

sys.setrecursionlimit(20000)
OUT = sys.argv[sys.argv.index("--") + 1]

TRIVIAL = {"NodeGroupInput", "NodeGroupOutput", "NodeReroute", "NodeFrame"}
SKIP_PROPS = {
    "rna_type", "name", "label", "location", "location_absolute", "width", "height", "dimensions", "parent",
    "select", "show_options", "show_preview", "show_texture", "hide", "mute", "color", "use_custom_color",
    "inputs", "outputs", "internal_links", "bl_idname", "bl_label", "bl_description", "bl_icon",
    "bl_static_type", "bl_width_default", "bl_width_min", "bl_width_max", "bl_height_default",
    "bl_height_min", "bl_height_max", "type", "warning_propagation", "color_tag", "interface",
    "paired_output", "width_hidden", "active_index", "active_item", "is_active_output",
}
HEAVY = {
    "GeometryNodeStringToCurves": "String to Curves",
    "GeometryNodeFillCurve": "Fill Curve",
    "GeometryNodeCurveToMesh": "Curve to Mesh",
    "GeometryNodeMeshBoolean": "Mesh Boolean",
    "GeometryNodeMergeByDistance": "Merge by Distance",
    "GeometryNodeRealizeInstances": "Realize Instances",
    "GeometryNodeBoundBox": "Bounding Box",
    "GeometryNodeAttributeStatistic": "Attribute Statistic",
    "GeometryNodeCaptureAttribute": "Capture Attribute",
    "GeometryNodeStoreNamedAttribute": "Store Named Attribute",
    "GeometryNodeAccumulateField": "Accumulate Field",
    "GeometryNodeSampleIndex": "Sample Index",
    "GeometryNodeFieldAtIndex": "Evaluate at Index",
    "GeometryNodeFieldOnDomain": "Evaluate on Domain",
    "GeometryNodeExtrudeMesh": "Extrude Mesh",
    "GeometryNodeSubdivideMesh": "Subdivide Mesh",
    "GeometryNodeTriangulate": "Triangulate",
    "GeometryNodeSeparateGeometry": "Separate Geometry",
    "GeometryNodeDeleteGeometry": "Delete Geometry",
    "GeometryNodeSetPosition": "Set Position",
    "GeometryNodeJoinGeometry": "Join Geometry",
    "GeometryNodeInstanceOnPoints": "Instance on Points",
    "GeometryNodeSplitToInstances": "Split to Instances",
    "GeometryNodeResampleCurve": "Resample Curve",
    "GeometryNodeMeshToCurve": "Mesh to Curve",
    "GeometryNodeCurveToPoints": "Curve to Points",
    "GeometryNodeSortElements": "Sort Elements",
    "GeometryNodeSplitEdges": "Split Edges",
    "GeometryNodeFlipFaces": "Flip Faces",
    "GeometryNodeSetMaterial": "Set Material",
    "GeometryNodeRepeatOutput": "Repeat zone",
    "GeometryNodeForeachGeometryElementOutput": "For Each zone",
    "GeometryNodeSimulationOutput": "Simulation zone",
    "GeometryNodeRemoveAttribute": "Remove Named Attribute",
    "GeometryNodeTransform": "Transform Geometry",
    "GeometryNodeScaleElements": "Scale Elements",
    "GeometryNodeProximity": "Geometry Proximity",
    "GeometryNodeRaycast": "Raycast",
    "GeometryNodeDomainSize": "Domain Size",
    "GeometryNodeMeshIsland": "Mesh Island",
    "GeometryNodeEdgesToFaceGroups": "Edges to Face Groups",
    "GeometryNodeConvexHull": "Convex Hull",
    "GeometryNodeSetShadeSmooth": "Set Shade Smooth",
    "GeometryNodeCornersOfVertex": "Corners of Vertex",
}


def plain(value):
    if isinstance(value, float):
        return round(value, 6)
    if isinstance(value, (bool, int, str)) or value is None:
        return value
    if isinstance(value, set):
        return sorted(value)
    if hasattr(value, "name"):
        return "ID:" + value.name
    try:
        return [plain(v) for v in value]
    except TypeError:
        return repr(value)


def node_props(node):
    found = {}
    for prop in node.bl_rna.properties:
        ident = prop.identifier
        if ident in SKIP_PROPS or prop.type not in {"ENUM", "BOOLEAN", "INT", "STRING"}:
            continue
        try:
            found[ident] = plain(getattr(node, ident))
        except Exception:
            pass
    tree = getattr(node, "node_tree", None)
    if tree is not None:
        found["node_tree"] = tree.name
    return found


def source(sock):
    """The (node, socket) that feeds this input, through reroutes; None when unlinked."""
    links = [ln for ln in sock.links if not ln.is_muted]
    if not links:
        return []
    found = []
    for ln in links:
        node, out = ln.from_node, ln.from_socket
        while node.bl_idname == "NodeReroute":
            inner = [x for x in node.inputs[0].links if not x.is_muted]
            if not inner:
                node = None
                break
            node, out = inner[0].from_node, inner[0].from_socket
        if node is not None:
            found.append((node, out))
    return found


class Tree:
    def __init__(self, tree):
        self.tree = tree
        self.loose = {}
        self.strict = {}
        self.cone = {}

    def sig(self, node, strict):
        memo = self.strict if strict else self.loose
        key = node.name
        if key in memo:
            return memo[key]
        memo[key] = "cycle"
        parts = [node.bl_idname, json.dumps(node_props(node), sort_keys=True)]
        for sock in node.inputs:
            if not sock.enabled:
                continue
            srcs = source(sock)
            if srcs:
                items = []
                for src, out in srcs:
                    if src.bl_idname == "NodeGroupInput":
                        items.append("IN:" + (out.identifier if strict else out.bl_idname))
                    else:
                        items.append(self.sig(src, strict) + ":" + out.identifier)
                parts.append(sock.identifier + "<" + ",".join(sorted(items)))
            else:
                parts.append(sock.identifier + "=" + json.dumps(plain(getattr(sock, "default_value", None))))
        memo[key] = hashlib.sha1("|".join(parts).encode()).hexdigest()[:16]
        return memo[key]

    def upstream(self, node):
        key = node.name
        if key in self.cone:
            return self.cone[key]
        self.cone[key] = frozenset()
        found = {key} if node.bl_idname not in TRIVIAL else set()
        for sock in node.inputs:
            if sock.enabled:
                for src, _out in source(sock):
                    found |= self.upstream(src)
        self.cone[key] = frozenset(found)
        return self.cone[key]


trees = {t.name: Tree(t) for t in bpy.data.node_groups if t.bl_idname == "GeometryNodeTree"}
flat_memo = {}


def flat(name):
    """(flattened node count, Counter of node types, Counter of group instances) of a tree."""
    if name in flat_memo:
        return flat_memo[name]
    total, kinds, groups = 0, collections.Counter(), collections.Counter()
    for node in trees[name].tree.nodes:
        if node.bl_idname in TRIVIAL:
            continue
        sub = getattr(node, "node_tree", None)
        if node.bl_idname == "GeometryNodeGroup" and sub is not None and sub.name in trees:
            groups[sub.name] += 1
            n, k, g = flat(sub.name)
            total += n
            kinds += k
            groups += g
        else:
            total += 1
            kinds[node.bl_idname] += 1
    flat_memo[name] = (total, kinds, groups)
    return flat_memo[name]


report = {"file": bpy.data.filepath, "blender": bpy.app.version_string, "groups": [], "modifiers": []}
users = collections.Counter()
for name, t in trees.items():
    for node in t.tree.nodes:
        sub = getattr(node, "node_tree", None)
        if sub is not None:
            users[sub.name] += 1

for name, t in sorted(trees.items()):
    own = [n for n in t.tree.nodes if n.bl_idname not in TRIVIAL]
    total, kinds, groups = flat(name)
    report["groups"].append(
        {
            "name": name,
            "nodes": len(own),
            "links": len(t.tree.links),
            "inputs": sum(1 for i in t.tree.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"),
            "outputs": sum(
                1 for i in t.tree.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "OUTPUT"
            ),
            "used_by_group_nodes": users[name],
            "flat_nodes": total,
            "calls": dict(groups),
            "is_asset": t.tree.asset_data is not None,
        }
    )

for ob in bpy.data.objects:
    for mod in ob.modifiers:
        if mod.type == "NODES" and mod.node_group is not None:
            report["modifiers"].append([ob.name, mod.name, mod.node_group.name])

# repeated computations
occ_loose, occ_strict = collections.defaultdict(list), collections.defaultdict(list)
total_nodes = 0
for name, t in trees.items():
    for node in t.tree.nodes:
        if node.bl_idname in TRIVIAL:
            continue
        total_nodes += 1
        occ_loose[t.sig(node, False)].append((name, node.name))
        occ_strict[(name, t.sig(node, True))].append((name, node.name))

report["total_nodes_in_groups"] = total_nodes
report["repeat_nodes_loose"] = sum(len(v) - 1 for v in occ_loose.values() if len(v) > 1)
report["repeat_nodes_strict_same_tree"] = sum(len(v) - 1 for v in occ_strict.values() if len(v) > 1)


def describe(tree_name, node_name):
    t = trees[tree_name]
    cone = t.upstream(t.tree.nodes[node_name])
    kinds = collections.Counter()
    for key in cone:
        n = t.tree.nodes[key]
        label = n.bl_idname.replace("GeometryNode", "").replace("ShaderNode", "").replace("FunctionNode", "")
        op = getattr(n, "operation", None) or getattr(n, "data_type", None)
        if n.bl_idname in ("ShaderNodeMath", "ShaderNodeVectorMath", "FunctionNodeCompare", "FunctionNodeBooleanMath"):
            label += ":" + str(op)
        sub = getattr(n, "node_tree", None)
        if sub is not None:
            label = "group " + sub.name
        kinds[label] += 1
    return len(cone), dict(kinds.most_common(12))


def patterns(occ, key_of):
    rows = []
    for key, places in occ.items():
        if len(places) < 2:
            continue
        size, kinds = describe(*places[0])
        if size < 4:
            continue
        rows.append(
            {
                "size": size,
                "count": len(places),
                "saved": size * (len(places) - 1),
                "root": trees[places[0][0]].tree.nodes[places[0][1]].label or places[0][1],
                "kinds": kinds,
                "where": dict(collections.Counter(p[0] for p in places)),
                "first": places[0],
            }
        )
    rows.sort(key=lambda r: -r["saved"])
    picked, covered = [], set()
    for row in rows:
        tree_name, node_name = row["first"]
        if (tree_name, node_name) in covered:
            continue
        picked.append(row)
        for key in trees[tree_name].upstream(trees[tree_name].tree.nodes[node_name]):
            covered.add((tree_name, key))
        if len(picked) >= 40:
            break
    return picked


report["patterns_loose"] = patterns(occ_loose, None)
report["patterns_strict"] = patterns(occ_strict, None)

# the flattened tree of every modifier's group
report["flat"] = {}
tops = sorted({m[2] for m in report["modifiers"]} | {g["name"] for g in report["groups"] if g["is_asset"]})
for name in tops:
    total, kinds, groups = flat(name)
    report["flat"][name] = {
        "nodes": total,
        "group_instances": dict(groups.most_common()),
        "heavy": {HEAVY[k]: v for k, v in kinds.most_common() if k in HEAVY},
        "math": kinds["ShaderNodeMath"] + kinds["ShaderNodeVectorMath"],
        "compare_switch": kinds["FunctionNodeCompare"] + kinds["GeometryNodeSwitch"] + kinds["FunctionNodeBooleanMath"],
        "top_kinds": dict(kinds.most_common(25)),
    }

with open(OUT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, indent=1)

print("[inv] file", bpy.data.filepath)
print("[inv] geometry node groups:", len(trees), "| own nodes in all groups:", total_nodes)
print("[inv] nodes that repeat another node's computation, same math on inputs of the same type:", report["repeat_nodes_loose"])
print("[inv] nodes that repeat a computation on the very same inputs inside one group:", report["repeat_nodes_strict_same_tree"])
print("[inv] modifiers:", report["modifiers"][:12])
for g in sorted(report["groups"], key=lambda g: -g["flat_nodes"]):
    print(
        f"[inv] {g['name']:<26} own {g['nodes']:>4}  flat {g['flat_nodes']:>5}  in {g['inputs']:>3} out {g['outputs']:>2}"
        f"  used {g['used_by_group_nodes']:>2}  asset {int(g['is_asset'])}"
    )
for name, f in report["flat"].items():
    print(f"[flat] {name}: {f['nodes']} nodes, math {f['math']}, compare/switch {f['compare_switch']}")
    print("[flat]   instances:", f["group_instances"])
    print("[flat]   heavy:", f["heavy"])
for title, key in (("same math, any inputs of the same type (library candidates)", "patterns_loose"),
                   ("same computation on the same inputs inside one group", "patterns_strict")):
    print(f"[pat] --- {title}")
    for row in report[key][:22]:
        print(f"[pat] {row['size']:>3} nodes x {row['count']:>2}  root '{row['root']}'  in {row['where']}  {row['kinds']}")
