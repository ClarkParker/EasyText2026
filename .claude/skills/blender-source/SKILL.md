---
name: blender-source
description: Look up Blender 5.3 facts in the Blender source code (node sockets, defaults, behaviour, RNA, Python UI) instead of from memory. Use before stating any Blender API fact, when a node behaves unexpectedly, or when docs/03 needs a new entry. Works in cloud and local sessions through a small sparse clone of github.com/blender/blender at the tag of the owner's Blender.
---

# Blender source as the source of truth

The owner runs Blender 5.3.1 (K-Cycles build; 5.2.0 LTS is still installed); the build and CI use the bpy 5.3.1 wheel. Facts about
nodes and the Python API come from the source at those tags, never from memory (CLAUDE.md). The GitHub mirror
`https://github.com/blender/blender` carries every release tag (`v5.2.0` … `v5.2.6`, `v5.3.0`, `v5.3.1`).

## Get the source (29 MB, one minute)

Only the folders that matter, no history, no file contents until read:

```bash
# cloud session (Linux). On the PC use a folder next to the working copy, e.g. O:\PlugIn-DEV\blender-src,
# never inside EasyText2026; it is the owner's folder, so no deleting or overwriting there (CLAUDE.md).
GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 --branch v5.3.1 --filter=blob:none --sparse \
    https://github.com/blender/blender /home/user/blender/blender
git -C /home/user/blender/blender sparse-checkout set \
    source/blender/nodes source/blender/makesrna/intern scripts/startup scripts/modules doc/python_api
```

Another version for a comparison (5.3 is what the owner tests in):

```bash
git -C /home/user/blender/blender fetch --depth 1 origin tag v5.2.0
git -C /home/user/blender/blender diff v5.2.0 v5.3.1 -- source/blender/nodes/geometry/nodes/node_geo_mesh_bevel.cc
```

Before any `git clone`, run `find . -maxdepth 1 -name '*:*'` in the folder you clone from; if it prints a name,
do not clone there (a folder named like a URL would be cloned in the repository's place).

## Where the facts are

| Question | Path (relative to the clone) |
|---|---|
| A geometry node's sockets, defaults, min/max, descriptions, menu items | `source/blender/nodes/geometry/nodes/node_geo_<name>.cc`, function `node_declare` (`add_input`, `add_output`) |
| What the node does with attributes, selections, domains | the same file, `node_geo_exec` and the helpers it calls |
| Function nodes (Math, Compare, Menu Switch, Index Switch, String) | `source/blender/nodes/function/nodes/node_fn_<name>.cc` |
| Shader nodes | `source/blender/nodes/shader/nodes/node_shader_<name>.cc` |
| How links and menus are validated (one menu source per Menu Switch and the like) | `source/blender/nodes/intern/` (`node_tree_update.cc`, `socket_usage_inference.cc`) |
| Python/RNA names of node, socket and modifier properties (`bpy` attribute names, enum identifiers) | `source/blender/makesrna/intern/rna_nodetree.cc`, `rna_modifier.cc`, `rna_node_tree_interface.cc` |
| How Blender's own UI draws panels, the node editor sidebar, modifier panels (patterns for the add-on) | `scripts/startup/bl_ui/space_node.py`, `properties_data_modifier.py`, `space_view3d.py` |
| Python helpers that ship with Blender (`bpy_extras`, `bl_ui_utils`, previews, keyconfig) | `scripts/modules/` |
| The Python API reference generator (what `bpy` documents and how) | `doc/python_api/sphinx_doc_gen.py` |

Node identifiers (`GeometryNodeMeshBevel`) are the `idname` in the node file's registration at the bottom.

## How to use a finding

- Quote the fact with its path and tag in `docs/03-development.md` ("Mesh Bevel (v5.3.1,
  node_geo_mesh_bevel.cc) declares Miter, Spread and a Profile geometry input …"), so the next session reads it
  there and does not clone again for the same question.
- A fact that differs between v5.2.0 and v5.3.1 goes into docs/03 with both versions; the target is 5.3.
- Do not copy Blender code into this repository (GPL); read it and write the group with our builder.

## Example (done 2026-12-29)

`grep -n 'add_input\|add_output' source/blender/nodes/geometry/nodes/node_geo_mesh_bevel.cc` at v5.3.1 lists
Mesh, Selection, Affect Kind (menu), Start/End Left/Right Offset, Offset, Miter (bool), Spread, Segments,
Shape, Profile (geometry), and the outputs Vertex Face, Edge Face, Outer Edge, Mid Edge. The output propagates
all attributes of the input mesh (`propagate_all_geometry`), which is why `.ET Text UV` can read
`et_bevel_limit` on the bevelled mesh.
