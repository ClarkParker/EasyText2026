# Bucket 6: the 5.2.0 source audit of every node, socket and property the new sections name

Scope: the 25 new or changed sections of `docs/reference/owner/blender-technical-recreation-guide-v2.md` (1.14, 1.15, 2.8, 2.10, 2.11, 3.10, 3.10B, 3.12 to 3.20, 4.3B, 4.12, 4.13, 5.8, 5.9, 6.6, 6.11, 7.4, 8.4). Each named node, socket, menu option and property is checked against the Blender source. The sections are about procedural volume, curve, motion and simulation recipes; for Easy Text they are candidate look options and checks, not the modelling path.

Node facts were checked in the Blender source at tag `v5.2.0` (`/home/user/blender/blender`, sparse clone). Path shorthand, once: `G/` = `source/blender/nodes/geometry/nodes/`, `S/` = `source/blender/nodes/shader/nodes/`, `F/` = `source/blender/nodes/function/nodes/`. Every other path is relative to the repository root at tag `v5.2.0`. "Page only" would mean the page text was read, not a video; no page was read in this bucket, the audit is source-only.

Method note: this bucket is a source audit, not a web search. No manual page was fetched (the 5.2 manual was not needed for the verdicts; the source is the authority per CLAUDE.md). The Hits section therefore lists source files, not web hits, and the duplicate and search-round rule is applied to the ideas only.

## Table: every named claim against 5.2.0

"In 5.2.0?" reads: yes (the name and socket exist as the guide writes them), renamed to X, missing (nearest Y), outside 5.2 (5.3+), experimental flag Z, or holds as modifier / menu / add-on (not a node).

| Section | Guide says | In 5.2.0? | Path (tag v5.2.0) | Note (socket or option that differs) |
|---|---|---|---|---|
| 1.14 | Geometry Proximity | yes | G/node_geo_proximity.cc | Outputs Position, Distance, Is Valid; target element Faces |
| 1.14 | Delete Geometry | yes | G/node_geo_delete_geometry.cc | none |
| 1.14 | Scale Elements (scale to 0) | yes | G/node_geo_scale_elements.cc | Inputs Scale, Center, Scale Mode, Axis |
| 1.14 | Noise Texture, Color Ramp, Map Range | yes | S/node_shader_tex_noise.cc, S/node_shader_color_ramp.cc, S/node_shader_map_range.cc | none |
| 1.14 | Principled BSDF Emission Strength | yes | S/node_shader_bsdf_principled.cc | Socket "Emission Strength" present |
| 1.14 | Compositor Glare, Fog Glow | yes | source/blender/nodes/composite/nodes/node_composite_glare.cc:53 | Enum FOG_GLOW, name "Fog Glow" |
| 1.14 | File > Import > "Scalable Vector Graphics" | renamed | scripts/addons_core/io_curve_svg/__init__.py:11 | The curve import is the add-on "SVG as Curves (.svg)"; the Grease Pencil SVG import is a separate entry (scripts/startup/bl_ui/space_topbar.py:378) |
| 1.14 | Remesh -> Voxel | holds as modifier | source/blender/modifiers/intern/MOD_remesh.cc | Modifier, not a geometry node |
| 1.15 | Curve Line, Duplicate Elements, Delete Geometry | yes | G/node_geo_curve_primitive_line.cc, G/node_geo_duplicate_elements.cc | none |
| 1.15 | Spline Parameter (Factor) | yes | G/node_geo_curve_spline_parameter.cc | Outputs Factor, Length, Index |
| 1.15 | Float Curve | yes | S/node_shader_curves.cc:473 | ShaderNodeFloatCurve, UI "Float Curve", in the Utilities > Math menu |
| 1.15 | Curve to Mesh, Curve Circle (Radius) | yes | G/node_geo_curve_to_mesh.cc, G/node_geo_curve_primitive_circle.cc | Circle input is Resolution, Radius |
| 1.15 | Store Named Attribute ("stitch_col") | yes | G/node_geo_store_named_attribute.cc | Inputs Name, Selection |
| 1.15 | Principled Anisotropic, Sheen | yes | S/node_shader_bsdf_principled.cc | Sockets "Anisotropic", "Sheen Weight", "Sheen Roughness" |
| 1.15 | Wave Texture | yes | S/node_shader_tex_wave.cc | none |
| 1.15 | Image Texture inside Geometry Nodes | yes | G/node_geo_image_texture.cc | UI "Image Texture"; inputs Image, Vector, Frame; outputs Color, Alpha |
| 1.15 | "Blender 5.2+" | holds | G/ and S/ entries above | All named nodes exist in 5.2.0 |
| 2.8 | Merge by Distance | yes | G/node_geo_merge_by_distance.cc | Mode, Distance |
| 2.8 | Subdivide / Remesh | holds | G/node_geo_mesh_subdivide.cc; source/blender/modifiers/intern/MOD_remesh.cc | Subdivide Mesh is a node; Remesh is a modifier only |
| 2.8 | Trim Curve (End animated 0 to 1) | yes | G/node_geo_curve_trim.cc:249, :254 | Modes Factor and Length; sockets Start, End |
| 2.8 | Spline Index (stagger) | yes | G/node_geo_curve_spline_parameter.cc | Spline Parameter > Index output |
| 2.8 | Curve to Points | yes | G/node_geo_curve_to_points.cc | none |
| 2.8 | Corners of Face (face-corner interpolation) | yes | G/node_geo_mesh_topology_corners_of_face.cc | none |
| 2.8 | Tissue add-on (Tessellate) | cannot judge | not in the 5.2.0 tree | External extension; no entry in scripts/addons_core |
| 2.10 | Repeat Zone in the Shader Editor | yes | scripts/startup/bl_ui/node_add_menu_shader.py:482; G/node_geo_repeat.cc:138-145 and :292-299 | Shader zone exists in 5.2.0: Repeat Input / Repeat Output with a GPU function each |
| 2.10 | Repeat zone iterations (8 to 12, 64 to 128) | holds (constant only) | source/blender/nodes/intern/shader_nodes_inline.cc:793-796 | The guide's counts are constants, so they hold; the count must be a constant ("Iterations input has to be a constant value") |
| 2.10 | Shader zone items | holds (limit) | source/blender/nodes/intern/shader_nodes_inline.cc (function should_preserve_repeat_zone_node) | Kept as a GLSL loop only for Int, Float, Bool, RGBA, Vector items; other item types are inlined |
| 2.10 | Shader repeat as loop | yes | source/blender/gpu/shaders/material/gpu_shader_material_repeat_zone.glsl | REPEAT_BEGIN(count) for loop, REPEAT_END |
| 2.10 | Exponential Interpolation (camera zoom) | missing | source/blender/makesrna/intern/rna_nodetree.cc:437-448 | Map Range modes: Linear, Stepped Linear, Smooth Step, Smoother Step; no exponential mode |
| 2.10 | Clamp, Vector Math Length, Scale | yes | S/node_shader_clamp.cc, S/node_shader_vector_math.cc | none |
| 2.11 | Subdivision Surface | yes | G/node_geo_subdivision_surface.cc | Also modifier source/blender/modifiers/intern/MOD_subsurf.cc |
| 2.11 | Set Position, Vector Math (Scale), Group Input | yes | G/node_geo_set_position.cc, S/node_shader_vector_math.cc | "Mark as Asset" is a UI action, not checked |
| 3.10 | Points to Volume (Voxel Amount, Exterior Band Width 0.2) | corrected | G/node_geo_points_to_volume.cc | Sockets Density, Resolution Mode, Voxel Size, Voxel Amount, Radius; no band-width socket at all |
| 3.10 | Mesh to Volume (Voxel Amount 128, Exterior Band Width) | corrected | G/node_geo_mesh_to_volume.cc | The socket is "Interior Band Width" (not Exterior) |
| 3.10 | Volume to Mesh (Threshold, Adaptivity) | yes | G/node_geo_volume_to_mesh.cc | Threshold, Adaptivity |
| 3.10 | Volume Displace modifier | yes | source/blender/modifiers/intern/MOD_volume_displace.cc | Still in 5.2.0 |
| 3.10 | Principled Volume (Color, Density, Anisotropy) | yes | S/node_shader_volume_principled.cc | Sockets Color, Density, Anisotropy |
| 3.10 | Volume Bounces (Light Paths) | yes | intern/cycles/blender/addon/properties.py:776 | Cycles property volume_bounces |
| 3.10B | Native grid, store "density" | yes | G/node_geo_store_named_grid.cc, G/node_geo_get_named_grid.cc | Input Name |
| 3.10B | Mesh to SDF Grid | yes | G/node_geo_mesh_to_sdf_grid.cc | Voxel Size, Band Width (Int) |
| 3.10B | Advect Grid | yes (name) | G/node_geo_grid_advect.cc | UI "Advect Grid"; inputs Velocity, Time Step, Integration Scheme, Limiter |
| 3.10B | Curl Noise (as node) | missing | nearest G/node_geo_grid_curl.cc | No curl-noise node; the curl of a vector grid is "Grid Curl" |
| 3.10B | Sample Grid | yes | G/node_geo_sample_grid.cc | Inputs Position, Interpolation |
| 3.10B | Prune / Expand (grid bounds) | corrected | G/node_geo_grid_prune.cc, G/node_geo_grid_dilate_erode.cc | "Prune Grid" exists; no Expand node; nearest "Grid Dilate & Erode" |
| 3.10B | Field to Grid (bounds) | yes | G/node_geo_field_to_grid.cc:98-106 | Data types Float, Boolean, Int, Vector |
| 3.10B | Grid nodes behind a flag? | no flag | scripts/startup/bl_ui/node_add_menu_geometry.py:1072-1074 | Volume submenu drawn unconditionally; no volume experimental flag (see Features) |
| 3.12 | Rasterize Points (5.3) | outside 5.2 | absent from G/ at v5.2.0 | Nearest: Points to Volume (G/node_geo_points_to_volume.cc) or Points to SDF Grid (G/node_geo_points_to_sdf_grid.cc) |
| 3.12 | Get Named Grid, Grid to Points, Store Named Grid | yes | G/node_geo_get_named_grid.cc, G/node_geo_grid_to_points.cc, G/node_geo_store_named_grid.cc | Only the rasterize step is missing |
| 3.12 | Import OpenVDB | yes | G/node_geo_import_vdb.cc | Menu Input > Import > "OpenVDB (.vdb)" |
| 3.13 | Distribute Points in Volume, Method Grid, Spacing 0.1 m | corrected | G/node_geo_distribute_points_in_volume.cc:33-76 | Menu is "Mode" (Random, Grid), not "Method"; Spacing is a Vector input; Density belongs to Random |
| 3.13 | Points to Volume with radius | yes | G/node_geo_points_to_volume.cc | Radius input |
| 3.14 | Points to Volume (Voxel Amount 128, Density) | yes | G/node_geo_points_to_volume.cc | Density input |
| 3.14 | Simulation Zone | yes | G/node_geo_simulation.cc | Simulation Input / Simulation Output |
| 3.14 | Set Point Radius | yes | G/node_geo_set_point_radius.cc | none |
| 3.15 | Repeat Zone | yes | G/node_geo_repeat.cc | Iteration output, Iterations input (min 0, default 1) |
| 3.15 | Combine Matrix (4x4) | yes | F/node_fn_combine_matrix.cc:249 | Output Matrix; 16 Float inputs (Column/Row) |
| 3.15 | Transform Point | yes | F/node_fn_transform_point.cc | Input "Transform" of type Matrix |
| 3.15 | Matrix socket | yes | source/blender/makesdna/DNA_node_types.h:103 | SOCK_MATRIX; Utilities > Matrix menu |
| 3.15 | Curve Circle (Resample = 200) | corrected | G/node_geo_curve_primitive_circle.cc | Input is "Resolution"; "Resample" belongs to Resample Curve |
| 3.15 | Curve to Mesh, Set Curve Radius, Vector Math Scale, Noise | yes | G/node_geo_curve_to_mesh.cc, G/node_geo_set_curve_radius.cc | none |
| 3.16 | Object Info (Relative) | yes | G/node_geo_object_info.cc:62 | Transform space Relative |
| 3.16 | Sample Nearest Surface (Position, Normal) | yes | G/node_geo_sample_nearest_surface.cc:33-55 | Value output with a data type; Position and Normal are fields evaluated on the target |
| 3.16 | Set Spline Type (NURBS / Catmull-Rom) | yes | G/node_geo_curve_spline_type.cc; source/blender/makesrna/intern/rna_curves.cc:27-30 | Enum "Catmull Rom" (no hyphen), "NURBS", "Poly" |
| 3.16 | Set Spline Cyclic, Mesh to Curve, Trim Curve, Extrude Mesh (Vertices) | yes | G/node_geo_set_spline_cyclic.cc, G/node_geo_mesh_to_curve.cc, G/node_geo_curve_trim.cc, G/node_geo_extrude_mesh.cc | none |
| 3.17 | Simulation Zone, Join Geometry, Geometry Proximity, Points to Volume, Volume to Mesh | yes | G/node_geo_simulation.cc, G/node_geo_join_geometry.cc, G/node_geo_proximity.cc, G/node_geo_points_to_volume.cc, G/node_geo_volume_to_mesh.cc | none |
| 3.18 | Principled Transmission = 1.0 | corrected | S/node_shader_bsdf_principled.cc | Socket is "Transmission Weight" |
| 3.18 | Subsurface tint (pale cyan) | corrected | S/node_shader_bsdf_principled.cc; source/blender/makesrna/intern/rna_scene.cc:5430 | No Subsurface Color socket; sockets Subsurface Weight, Subsurface Radius (Vector), Subsurface Scale, Subsurface IOR, Subsurface Anisotropy; "Subsurface Color" only exists as a render pass |
| 3.18 | IOR, Roughness | yes | S/node_shader_bsdf_principled.cc | Socket "IOR" |
| 3.18 | Distribute Points on Faces, Instance on Points | yes | G/node_geo_distribute_points_on_faces.cc, G/node_geo_instance_on_points.cc | none |
| 3.19 | Mesh Boolean (Difference) | yes | G/node_geo_boolean.cc:34-42 | Operations Union, Intersect, Difference |
| 3.19 | Solver: Exact or Manifold | corrected | G/node_geo_boolean.cc:298-310 | Three solvers: Exact, Float, Manifold; the solver is a node property, not a socket |
| 3.19 | Surface Deform, Shrinkwrap | holds as modifier | source/blender/modifiers/intern/MOD_surfacedeform.cc, MOD_shrinkwrap.cc | Object modifiers, not geometry nodes |
| 3.19 | Fill Curve, Extrude Mesh, Bevel | yes, Bevel renamed | G/node_geo_curve_fill.cc, G/node_geo_extrude_mesh.cc | "Bevel" is Mesh Bevel (see 3.20) |
| 3.19 | Triangulate, Dual Mesh, Mesh to Points (Faces), Mesh Cylinder | yes | G/node_geo_triangulate.cc, G/node_geo_dual_mesh.cc, G/node_geo_mesh_to_points.cc:238-240, G/node_geo_mesh_primitive_cylinder.cc | none |
| 3.20 | Native "Bevel" node | renamed | G/node_geo_mesh_bevel.cc | UI "Mesh Bevel" (GeometryNodeMeshBevel); no plain Bevel node |
| 3.20 | Width = 0.02 m | corrected | G/node_geo_mesh_bevel.cc | Socket "Offset" (Float); there is no Width |
| 3.20 | Clamp Overlap | missing | G/node_geo_mesh_bevel.cc | No such socket; "Miter" (Bool) and "Spread" (Float) exist |
| 3.20 | Segments, Selection | yes | G/node_geo_mesh_bevel.cc | Segments (Int), Selection (Bool), Affect Kind menu (Vertices, Edges) |
| 3.20 | "Blender 5.2+" | holds | G/node_geo_mesh_bevel.cc | Present in 5.2.0 |
| 4.3B | Math (Fraction) | yes | source/blender/makesrna/intern/rna_nodetree.cc:178 | Enum FRACT, UI "Fraction"; Vector Math Fraction at :260 |
| 4.3B | Math Floored Modulo | yes | source/blender/makesrna/intern/rna_nodetree.cc:184 (Math), :346 (Integer Math) | Truncated Modulo also exists (:182) |
| 4.3B | Sample Curve (Factor), Set Spline Cyclic, Align Rotation to Vector | yes | G/node_geo_curve_sample.cc, G/node_geo_set_spline_cyclic.cc, F/node_fn_align_rotation_to_vector.cc | none |
| 4.3B | Points (Count), Mesh to Points (Faces), Grid | yes | G/node_geo_points.cc, G/node_geo_mesh_to_points.cc, G/node_geo_mesh_primitive_grid.cc | Points has Count (Int), Position, Radius |
| 4.12 | Math (Floored Modulo, 2) | yes | source/blender/makesrna/intern/rna_nodetree.cc:184 | none |
| 4.12 | Compare (Integer, Equal, 0) | yes | F/node_fn_compare.cc | Data types include Integer; operation Equal |
| 4.12 | Compare (Less Than) | yes | F/node_fn_compare.cc | none |
| 4.12 | Set Material, Rotate Instances (Selection) | yes | G/node_geo_set_material.cc, G/node_geo_rotate_instances.cc | Selection input |
| 4.13 | Split Edges, Mesh Island (Island Index) | yes | G/node_geo_edge_split.cc, G/node_geo_input_mesh_island.cc | Outputs Island Index, Island Count |
| 4.13 | Scale Elements, Vector Rotate, Capture Attribute (Face) | yes | G/node_geo_scale_elements.cc, F/node_fn_rotate_vector.cc, G/node_geo_attribute_capture.cc | none |
| 4.13 | Float Curve with overshoot | yes | S/node_shader_curves.cc:473 | none |
| 4.13 | Solidify, Bevel | Solidify holds as modifier; Bevel renamed | source/blender/modifiers/intern/MOD_solidify.cc; G/node_geo_mesh_bevel.cc | See 3.20 |
| 5.8 | Field to Grid (Vector grid) | yes | G/node_geo_field_to_grid.cc:104-106 | Vector supported |
| 5.8 | Grid Curl | yes | G/node_geo_grid_curl.cc | Input Grid (Vector), output Curl (Vector) |
| 5.8 | Sample Grid (Curl grid) | yes | G/node_geo_sample_grid.cc | none |
| 5.8 | Curl Noise (as node) | missing (technique) | nearest G/node_geo_grid_curl.cc | Name is a technique, not a node |
| 5.8 | Repeat and Simulation zones | yes | G/node_geo_repeat.cc, G/node_geo_simulation.cc | none |
| 5.9 | Points to SDF Grid | yes | G/node_geo_points_to_sdf_grid.cc | Radius, Voxel Size |
| 5.9 | SDF Grid Filter | missing, nearest | G/node_geo_sdf_grid_mean.cc, G/node_geo_sdf_grid_median.cc, G/node_geo_sdf_grid_laplacian.cc, G/node_geo_sdf_grid_mean_curvature.cc, G/node_geo_grid_mean.cc | "SDF Grid Mean" (Width, Iterations) is the nearest; no "SDF Grid Filter" |
| 5.9 | Gaussian smoothing | missing | none in G/ or S/ | No Gaussian filter for grids |
| 5.9 | Grid to Mesh (Threshold) | yes | G/node_geo_grid_to_mesh.cc | Grid, Threshold, Adaptivity |
| 5.9 | SDF Grid Boolean | yes | G/node_geo_sdf_grid_boolean.cc | none |
| 6.6 | Grid Gradient | yes | G/node_geo_grid_gradient.cc | Input Grid (Float), output Gradient (Vector) |
| 6.6 | Mesh to SDF Grid | yes | G/node_geo_mesh_to_sdf_grid.cc | none |
| 6.6 | Blur Attribute | yes | G/node_geo_blur_attribute.cc | Iterations, Weight |
| 6.6 | Simulation zone with grid advection | holds | G/node_geo_simulation.cc | none |
| 6.11 | Raycast | yes | G/node_geo_raycast.cc | Is Hit, Hit Position, Hit Normal, Hit Distance |
| 6.11 | Geometry Proximity, Dot Product, Object Info (Relative) | yes | G/node_geo_proximity.cc, S/node_shader_vector_math.cc, G/node_geo_object_info.cc | none |
| 7.4 | Resample Curve (Length) | yes | G/node_geo_curve_resample.cc | Modes Evaluated, Count, Length; input Length |
| 7.4 | Noise Texture (4D, Detail, Roughness) | yes | S/node_shader_tex_noise.cc | W input |
| 7.4 | Trim Curve (End 0 to 1) | yes | G/node_geo_curve_trim.cc | Factor / Length modes; default mode not checked |
| 7.4 | Glare Fog Glow, Principled Emission Strength | yes | source/blender/nodes/composite/nodes/node_composite_glare.cc:53; S/node_shader_bsdf_principled.cc | none |
| 7.4 | Curve Tangent, Instance on Points, Realize Instances | yes | G/node_geo_input_tangent.cc, G/node_geo_instance_on_points.cc, G/node_geo_realize_instances.cc | UI "Curve Tangent" |
| 8.4 | Repeat Input (Iteration output, Iterations input) | yes | G/node_geo_repeat.cc:76, :78 | none |
| 8.4 | Repeat zone in one frame vs Simulation zone per frame | holds by node names | G/node_geo_repeat.cc, G/node_geo_simulation.cc | Runtime behaviour not checked here |
| 8.4 | Sample Curve, Resample Curve (16) | yes | G/node_geo_curve_sample.cc, G/node_geo_curve_resample.cc | Resample Count mode |

## Features of the tree (zones, grid state, matrix, bundles, Array)

| Feature | State in 5.2.0 | Path (tag v5.2.0) | Note |
|---|---|---|---|
| Geometry Repeat zone | yes | G/node_geo_repeat.cc | UI "Repeat Input" / "Repeat Output"; Iteration output; Iterations input (min 0, default 1) |
| Simulation zone | yes | G/node_geo_simulation.cc | "Simulation Input" / "Simulation Output" |
| For Each Element zone | yes | G/node_geo_foreach_geometry_element.cc; scripts/startup/bl_ui/node_add_menu.py (for_each_element_zone) | Node UI names "For Each Geometry Element Input/Output"; menu label "For Each Element" |
| Shader repeat zone | yes | scripts/startup/bl_ui/node_add_menu_shader.py:482; G/node_geo_repeat.cc:138-145, :292-299; source/blender/nodes/intern/shader_nodes_inline.cc | Works in shaders via GPU loop; Iterations must be constant; item types limited for preservation (see table) |
| Shader closure zone | yes | scripts/startup/bl_ui/node_add_menu_shader.py:485 | Not in the 25 sections |
| Grid nodes: experimental state | not gated | scripts/startup/bl_ui/node_add_menu_geometry.py:946-1046, :1072-1074; source/blender/makesrna/intern/rna_userdef.cc:7605 ff. | No use_new_volume_nodes or similar flag in 5.2.0; the Volume submenu is unconditional; the experimental list has use_new_curves_tools, no volume flag |
| Experimental flag use_new_curves_tools | present, not tied to the 25 sections | source/blender/makesrna/intern/rna_userdef.cc | Not checked against each node |
| Matrix sockets and nodes | yes | source/blender/makesdna/DNA_node_types.h:103; F/node_fn_combine_matrix.cc, F/node_fn_transform_point.cc; scripts/startup/bl_ui/node_add_menu_geometry.py (Utilities > Matrix) | Matrix menu: Combine Matrix, Combine Transform, Determinant, Invert, Multiply, SVD, Project Point, Separate Matrix/Transform, Transform Direction, Transform Point, Transpose |
| Bundles and Closures | yes | G/node_geo_combine_bundle.cc, G/node_geo_closure.cc, G/node_geo_evaluate_closure.cc | Node names "Closure Input" / "Closure Output"; not checked deeper (8.3 is outside this bucket) |
| Array (guide 1.3 names it a node) | no geometry node; Array is a modifier | source/blender/modifiers/intern/MOD_array.cc | No "Array" node in G/ or the add menu. The Essentials node-group library assets/nodes/geometry_nodes_essentials.blend is a 131-byte Git LFS pointer in this clone; its asset list cannot be read. Verdict: cannot judge the asset list from source |
| Rasterize Points | absent | G/ (ls-tree at v5.2.0) | Outside 5.2; a 5.3 node |
| Sample Sound Frequencies | yes | G/node_geo_sample_sound_frequencies.cc; add menu Utilities > Sound | Relevant to 3f idea 5 |
| Image Texture (in GN) | yes | G/node_geo_image_texture.cc | Relevant to 1.15 |
| Import CSV | yes | G/node_geo_import_csv.cc | Input > Import > CSV (.csv); relevant to 5.4 (outside this bucket) |

## Source facts that matter (checked, v5.2.0)

- Mesh Bevel (`G/node_geo_mesh_bevel.cc`): sockets are Mesh, Selection, Affect Kind (menu: Vertices, Edges), Start/End Left/Right Offset, Offset, Miter (Bool), Spread (Float), Segments, Shape, Profile. No Width, no Clamp Overlap. The local session's PC measurement agrees.
- Point-volume band width: Mesh to Volume has "Interior Band Width" (`G/node_geo_mesh_to_volume.cc`); Points to Volume has no band width (`G/node_geo_points_to_volume.cc`). The guide's Exterior Band Width is not a 5.2.0 socket.
- Grid nodes are visible in the add menu without any experimental flag (`scripts/startup/bl_ui/node_add_menu_geometry.py`, Volume submenu). The experimental user-preference list has no volume flag (`source/blender/makesrna/intern/rna_userdef.cc`).
- Shader repeat zones exist in 5.2.0: the Repeat pair has GPU functions (`G/node_geo_repeat.cc`), the GLSL loop is `source/blender/gpu/shaders/material/gpu_shader_material_repeat_zone.glsl`, and the zone must have a constant iteration count (`source/blender/nodes/intern/shader_nodes_inline.cc:793-796`).
- Principled BSDF (`S/node_shader_bsdf_principled.cc`): "Transmission Weight", "Subsurface Weight/Radius/Scale/IOR/Anisotropy", "Emission Strength", "Sheen Weight", "Anisotropic", "Coat Tint". No "Subsurface Color" socket.
- Math (`source/blender/makesrna/intern/rna_nodetree.cc`): Fraction (FRACT) at :178, Floored Modulo at :184, Truncated Modulo at :182, Integer Math Floored Modulo at :346, Vector Math Fraction at :260.
- Map Range interpolation (`rna_nodetree.cc:437-448`): no exponential mode.
- Mesh Boolean (`G/node_geo_boolean.cc`): operations Union, Intersect, Difference (node.operation, lines 34-42); solvers Exact, Float, Manifold (lines 298-310).
- Distribute Points in Volume (`G/node_geo_distribute_points_in_volume.cc`): a Mode menu (Random, Grid), inputs Density, Seed, Spacing (Vector), Threshold.
- Curve splines (`source/blender/makesrna/intern/rna_curves.cc:27-30`): Poly, NURBS, "Catmull Rom" (no hyphen in the enum label).
- Sample Nearest Surface (`G/node_geo_sample_nearest_surface.cc`): Value output with a data type; the sampled fields can be Position or Normal of the target.
- Raycast (`G/node_geo_raycast.cc`): Is Hit, Hit Position, Hit Normal, Hit Distance.
- Glare (`source/blender/nodes/composite/nodes/node_composite_glare.cc:53`): "Fog Glow" exists in the compositor.

## Hits

URL base used below (built from the tag, not fetched; the host refuses automated fetches): `https://projects.blender.org/blender/blender/src/tag/v5.2.0/<path>`. Licence for all: GPL-2.0-or-later (SPDX headers in each file); no code is copied here, only one-line API facts.

1. **Mesh Bevel node, the sockets** - `source/blender/nodes/geometry/nodes/node_geo_mesh_bevel.cc` (source file, tag v5.2.0) - Blender source, GPL-2.0-or-later
   - For Blender 5.2.0; the node exists; no Width or Clamp Overlap socket.
   - Settles the 3.20 and 4.13 "Bevel" claims and the Miter and Spread sockets for the open order 13 question.
   - Gives: the `.ET Bevel` test of Miter and Spread (order 13).
   - Effort S. **adopt**: decides the names in the guide and gives a real test handle for the bevel fault.
2. **Mesh to Volume and Points to Volume, band width** - `G/node_geo_mesh_to_volume.cc`, `G/node_geo_points_to_volume.cc` - source, GPL-2.0-or-later
   - Interior Band Width only in Mesh to Volume; no band width in Points to Volume.
   - Gives: a correct socket list for the volume look path (round-5 pattern 8).
   - Effort S. **adapt**: a look option, never the modelling path.
3. **Add menu, Volume submenu and experimental flags** - `scripts/startup/bl_ui/node_add_menu_geometry.py` (lines 946-1046, 1072-1074) and `source/blender/makesrna/intern/rna_userdef.cc` (experimental list) - source, GPL-2.0-or-later
   - Grid nodes are not behind any flag in 5.2.0; the guide's 3.10B and 5.8 "Blender 5.0+" labels are consistent, nothing to flag.
   - Gives: the grid look path can ship in 5.2 without an experimental switch.
   - Effort S. **adopt**: settles the question round 5 left open (volume nodes behind a flag).
4. **Repeat zone in shader** - `scripts/startup/bl_ui/node_add_menu_shader.py:482`, `G/node_geo_repeat.cc:138-145, 292-299`, `source/blender/nodes/intern/shader_nodes_inline.cc:793-796`, `source/blender/gpu/shaders/material/gpu_shader_material_repeat_zone.glsl` - source, GPL-2.0-or-later
   - Shader zone exists in 5.2.0 as a GLSL loop with constant iterations; item types Int, Float, Bool, RGBA, Vector are preserved, others inlined.
   - Gives: a stepped look (Levels, 3f idea 11) computed in the shader, not in the mesh.
   - Effort M. **adapt**: useful for looks; the GN repeat zone stays the modelling path.
5. **Principled BSDF sockets** - `source/blender/nodes/shader/nodes/node_shader_bsdf_principled.cc` - source, GPL-2.0-or-later
   - Transmission Weight (not Transmission), no Subsurface Color; Subsurface Radius and Scale exist.
   - Gives: the correct socket names for the 3.18 ice material and the 1.15 thread material.
   - Effort S. **adopt**: prevents wrong names in any Easy Text finish preset.
6. **Mesh Boolean operations and solvers** - `G/node_geo_boolean.cc` - source, GPL-2.0-or-later
   - Operations Union, Intersect, Difference; solvers Exact, Float, Manifold.
   - Gives: a solver choice for any future boolean-based cut (not used by `.ET Solid` today).
   - Effort S. **note**: the guide says two solvers, the source has three.
7. **Distribute Points in Volume** - `G/node_geo_distribute_points_in_volume.cc` - source, GPL-2.0-or-later
   - Mode menu (Random, Grid), Spacing is a Vector; Density and Seed.
   - Gives: a point scatter for a look (not for the mesh).
   - Effort S. **note**.
8. **Trim Curve and Spline Parameter** - `G/node_geo_curve_trim.cc`, `G/node_geo_curve_spline_parameter.cc` - source, GPL-2.0-or-later
   - Trim Curve has Factor and Length modes; Spline Parameter outputs Factor, Length, Index.
   - Gives: a write-on reveal with per-outline Index stagger (3f idea 3, duplicate, confirmed in 5.2).
   - Effort S. **adopt**: the reveal class of 3f idea 3 has the nodes in 5.2.0.
9. **Sample Nearest Surface and Object Info (Relative)** - `G/node_geo_sample_nearest_surface.cc`, `G/node_geo_object_info.cc:62` - source, GPL-2.0-or-later
   - Value output with data type; Relative transform space exists.
   - Gives: placing text or instances on a surface (3f idea 14 circular and path text).
   - Effort M. **adapt**: for a surface mode of the layout.
10. **Repeat Input and Output** - `G/node_geo_repeat.cc` - source, GPL-2.0-or-later
    - Iteration output (76), Iterations input (78), zone node types.
    - Gives: a per-iteration seed for the stagger; a Levels-style repeat (3f idea 11).
    - Effort S. **adopt**.
11. **Math enums (Fraction, Floored Modulo, Truncated Modulo)** - `source/blender/makesrna/intern/rna_nodetree.cc:178-187, :260, :346` - source, GPL-2.0-or-later
    - Fraction and Floored Modulo exist in Math and Integer Math; Truncated Modulo too.
    - Gives: a wrap for loop phases (the Loop-mode fix, 3f idea 4).
    - Effort S. **adopt**: the 4.3B wrap is valid in 5.2.
12. **Curve splines enum** - `source/blender/makesrna/intern/rna_curves.cc:27-30` - source, GPL-2.0-or-later
    - Poly, NURBS, "Catmull Rom".
    - Gives: smooth tendril curves for a future circular or path text.
    - Effort S. **note**.
13. **Compositor Glare Fog Glow** - `source/blender/nodes/composite/nodes/node_composite_glare.cc:53, :295` - source, GPL-2.0-or-later
    - Fog Glow is an enum in the compositor; present in 5.2.0.
    - Gives: a glow for the finish preset (3f idea 6).
    - Effort S. **adopt**: duplicates 3f idea 6 with a source fact.
14. **Import SVG as curves add-on** - `scripts/addons_core/io_curve_svg/__init__.py:11` - source, GPL-2.0-or-later
    - Menu label "File > Import > SVG as Curves (.svg)".
    - Gives: the correct menu path for the 1.14 logo import.
    - Effort S. **adopt**: a one-line guide fix.
15. **Matrix menu and SOCK_MATRIX** - `F/node_fn_combine_matrix.cc`, `F/node_fn_transform_point.cc`, `source/blender/makesdna/DNA_node_types.h:103` - source, GPL-2.0-or-later
    - Matrix socket exists; Combine Matrix and Transform Point take and give matrices.
    - Gives: 3.15 is buildable in 5.2 (iris fibres); no Easy Text hook today.
    - Effort M. **note**.

## Duplicates

- Hit 3 (grid nodes ungated) answers the open question left by the local session on a "use_new_volume_nodes" style flag: in 5.2.0 there is no such flag (docs/08 section 3f has no entry for it).
- Hit 8 repeats docs/08 section 3f idea 3 (write-on outline): confirmation, the nodes exist in 5.2.0.
- Hit 10 repeats docs/08 section 3f idea 11 (Levels as a repeat zone of extrude-and-inset rings): confirmation.
- Hit 13 repeats docs/08 section 3f idea 6 (finish presets, glow): confirmation with a source fact (Fog Glow enum).
- Hit 9 repeats docs/08 section 3f idea 14 (circular and path text): confirmation of Sample Nearest Surface; the guide's 3.16 case.
- Features table: "Sample Sound Frequencies" repeats docs/08 section 3f idea 5 (audio by Sample Sound Frequencies): confirmation that the node is in 5.2.0.
- Hit 4 repeats the bucket-5 question of shader repeat zones (round 6, bucket 5): the answer from source is "exists, constant iterations, limited item types".

## Patterns (what several hits agree on)

1. Most node names in the guide exist in 5.2.0 under the same name (Geometry Proximity, Trim Curve, Spline Parameter, Store Named Attribute, Sample Nearest Surface, Raycast, Repeat zone, the grid family). The names are right; the socket names and the menu names are where the guide drifts.
2. The wrong sockets cluster: Width and Clamp Overlap on Mesh Bevel, Exterior Band Width, Transmission, Subsurface tint, Method (for Distribute Points in Volume), Resample on Curve Circle, the Solver list. They look like an earlier API from tutorials, not the 5.2 UI.
3. 5.3-only features are mixed into 5.2 sections: Rasterize Points (3.12) is the only one in this bucket, and it is labelled 5.3+ already.
4. The volume and grid family is complete in 5.2.0 and ungated; what is missing is the one-off SDF filter (Gaussian and "SDF Grid Filter") and the Expand grid node.
5. Shader zones exist, but with rules: constant iteration count and limited item types for the preserved loop.

## Ideas for Easy Text, ranked

| # | Idea | Hits | Effort | Where it would go |
|---|---|---|---|---|
| 1 | Correct the guide's wrong names before any owner-facing use (Mesh Bevel Offset and Miter/Spread, band width, Transmission Weight, no Subsurface tint, Mode and Spacing, three solvers, SVG menu label, Rasterize Points as 5.3-only, SDF Grid Mean in place of SDF Grid Filter) | 1, 2, 5, 6, 7, 14 | S | The guide v2 (owner doc) |
| 2 | Test Mesh Bevel Miter and Spread on open order 13 (thin cap face and hairline spots after bevel), in 5.2 and 5.3 on the PC | 1 | S | `.ET Bevel` test; docs/06 test guide |
| 3 | Write-on outline reveal with Trim Curve and Spline Parameter Index per outline (stateless preset class, 3f idea 3) | 8 | S-M | The reveal presets |
| 4 | Shader repeat zone (constant iterations, Int/Float/Bool/RGBA/Vector) for a per-layer stepped look (Levels, 3f idea 11) | 4, 10 | M | `.ET Layers` look path, never the mesh |
| 5 | Grid look option in 5.2 without a flag: Points to SDF Grid, SDF Grid Mean, Grid to Mesh, cross-fade back to the built mesh (round-5 pattern 8) | 2, 3 | M | Look option, optional |
| 6 | Surface text mode: Sample Nearest Surface (Position, Normal) and Object Info Relative to wrap letters on a surface (3f idea 14) | 9 | M | Layout / surface mode |
| 7 | Finish preset with Glare Fog Glow and Principled Emission Strength (3f idea 6) | 13 | S | Finish presets |

## Questions for the owner

- Keep 3.12 (Rasterize Points, 5.3-only) in the 5.2 guide as a marked 5.3 section, or move it out? The source says it is not in 5.2.0; the decision is yours.

## Guide sections checked

| Section | Verdict | What is wrong or missing, and the fact (path, tag v5.2.0) | Gives Easy Text |
|---|---|---|---|
| 1.14 | corrected | The SVG import is the add-on "File > Import > SVG as Curves (.svg)" (`scripts/addons_core/io_curve_svg/__init__.py:11`), not "Scalable Vector Graphics" | A logo reveal check (Geometry Proximity, Delete Geometry, Glare Fog Glow) |
| 1.15 | holds | All nodes exist; Image Texture in GN exists (`G/node_geo_image_texture.cc`); Anisotropic and Sheen sockets exist | A thread material preset; a stitch look for a text plate |
| 2.8 | holds | Tissue is external (not in the 5.2.0 tree): cannot judge; Remesh is a modifier (`MOD_remesh.cc`) | Trim Curve and Spline Index for knit reveals (idea 3) |
| 2.10 | corrected | Exponential Interpolation is not a Map Range mode (`rna_nodetree.cc:437-448`); shader zone iterations must be constant (`shader_nodes_inline.cc:793-796`) | Stepped look via shader zone (idea 4) |
| 2.11 | holds | Subdivision Surface node and Set Position exist; "Mark as Asset" is a UI action (not checked) | A surface-detail asset for a plate |
| 3.10 | corrected | Points to Volume has no band width; Mesh to Volume has "Interior Band Width", not "Exterior" (`G/node_geo_mesh_to_volume.cc`) | Volume look path (idea 5) |
| 3.10B | corrected | Curl Noise is not a node (nearest Grid Curl); Expand grid is missing (nearest Grid Dilate & Erode); Advect Grid exists | Grid look path, optional |
| 3.12 | outside 5.2 | Rasterize Points is absent at v5.2.0 (a 5.3 node); the other grid nodes exist | Keep as a 5.3 note |
| 3.13 | corrected | Menu is "Mode" (Random, Grid), Spacing is a Vector; Density is for Random (`G/node_geo_distribute_points_in_volume.cc`) | A scatter look for dust and fibres |
| 3.14 | holds | Points to Volume (Density, Voxel Amount), Simulation Zone, Set Point Radius exist | Smoke look as an optional look |
| 3.15 | corrected | Circle input is "Resolution", not "Resample" (`G/node_geo_curve_primitive_circle.cc`); Matrix nodes and socket exist | Iris-fibre style idea, no current hook |
| 3.16 | holds | Object Info Relative, Sample Nearest Surface, Set Spline Type enum "Catmull Rom" (`rna_curves.cc:27`) | Surface-growth vines; surface text (idea 6) |
| 3.17 | holds | Simulation Zone, Join Geometry, Geometry Proximity exist | No Easy Text hook now |
| 3.18 | corrected | "Transmission Weight" (not Transmission); no Subsurface Color socket (`S/node_shader_bsdf_principled.cc`) | Finish material names |
| 3.19 | corrected | Solver has three options (Exact, Float, Manifold); Surface Deform and Shrinkwrap are modifiers, not nodes; "Bevel" is Mesh Bevel | Plate perforation look, optional |
| 3.20 | corrected | The node is "Mesh Bevel" with "Offset" (no Width) and no Clamp Overlap (`G/node_geo_mesh_bevel.cc`); "5.2+" holds | Bevel test for order 13 (idea 2) |
| 4.3B | holds | Math Fraction and Floored Modulo exist (`rna_nodetree.cc:178, :184`); Points has Count; Align Rotation to Vector exists | Loop wrap for the Loop-mode fix (3f idea 4) |
| 4.12 | holds | Math Floored Modulo; Compare Integer Equal exists (`F/node_fn_compare.cc`) | Even and odd selection for `.ET Layers` (every Nth letter) |
| 4.13 | holds (Bevel and Solidify naming) | Split Edges, Mesh Island (Island Index), Scale Elements, Capture Attribute exist; Bevel is Mesh Bevel; Solidify is a modifier | Tile-build reveal (idea 4, optional) |
| 5.8 | holds | Grid Curl (Vector grid) exists; Field to Grid supports Vector; "Curl Noise" is only the technique name | Flow look for particle text, optional |
| 5.9 | corrected | "SDF Grid Filter" is missing; nearest SDF Grid Mean / Median / Laplacian; no Gaussian grid filter | Smoothing look, use SDF Grid Mean |
| 6.6 | holds | Grid Gradient, Mesh to SDF Grid, Blur Attribute, Simulation Zone exist | Melt look as an optional mode |
| 6.11 | holds | Raycast (Is Hit, Hit Position, Hit Normal), Object Info Relative, Dot Product exist | A contact check for surface text |
| 7.4 | holds | Resample Curve (Length), Trim Curve, Noise 4D (W input), Glare Fog Glow exist | Lightning or spark preset, optional |
| 8.4 | holds | Repeat Input (Iteration output, Iterations input) exists (`G/node_geo_repeat.cc:76, :78`); runtime not checked | Stagger seed by the Iteration counter |

Verdict count: holds 14, corrected 10, outside 5.2 1 (section 3.12).

## Counts

Claims checked (rows in the first table): 115, plus the features table (11 rows) and the Array asset row. Status of the 115 rows:

- Present in 5.2.0 as the guide writes it: 85
- Holds (including the two limit rows, and the Matrix and zone statements): 7
- Holds as a modifier or menu, not a geometry node: 3
- Corrected (the node exists, but a socket, option, label or count is wrong): 9
- Renamed (the node exists under another UI name, e.g. Mesh Bevel): 2
- Missing (nearest 5.2.0 node given): 6 (Curl Noise twice, SDF Grid Filter, Gaussian grid filter, Exponential Interpolation, Clamp Overlap)
- Outside 5.2 (5.3+): 1 (Rasterize Points)
- Cannot judge from source: 1 (Tissue add-on; the Array asset list is also cannot-judge in the features table)
- Finding, not a claim: 1 (grid nodes not behind an experimental flag)

Section verdicts: holds 14, corrected 10, outside 5.2 1, not for Easy Text 0.

Searches run: 0 web searches. Source checks: about 35 `git grep` / `git show` calls at tag `v5.2.0`, plus one fetch of the Essentials asset blob, which returned a Git LFS pointer (131 bytes), so the asset list could not be read.
Hits: 15 source files and groups. Distinct URLs: 0 fetched (the URL base is given in the Hits section, built from the tag). Sections checked: 25.
