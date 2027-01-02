# Robot contact geometry

## Building the pieces

The starting surfaces are the reduced robot meshes shipped with each task. We compiled the models in MuJoCo and transformed their visual triangles into each rigid assembly’s local frame, including welded attachments. Moving joints separate assemblies. We kept calibrated gripper pads, the probe, sole pads and caster as independent contact surfaces.

For each remaining housing we constructed a convex hull with SciPy’s Qhull wrapper. We sampled the visible surface and the union of collision pieces from both directions along all three axes. Large discrepancies identified parts for subdivision. We clipped the original triangles against candidate planes aligned with local or principal axes and favored cuts reducing total convex volume. Some cuts overlap slightly to close narrow seams. We simplified each piece by starting with extremal vertices and adding support points where the full hull protruded beyond a face. Selected recesses on the Stretch chassis received finer box cuts. The G1 shoe shell retains 3 mm clearance above its original mesh position so the compliant sole pads bear the load.

The Stretch wheels use a continuous 50.8 mm radius, 11.5 mm wide rolling surface, a hub, an axle and ten rim sectors per side. The narrower tread leaves the spoke recess open and changes the lateral contact footprint. Wheel motion and slip remain dynamic.

## Loading and checking

Each model’s `shells.json` stores local vertices in metres. The loader builds zero-mass convex mesh geoms with ordinary collision masks, removes superseded proxies and retains the original visual meshes. The pieces move with their parent bodies and transmit contact forces through their joints. Imported masses, inertia tensors and actuator settings are unchanged.

Mechanical exclusions cover shared bearing faces, wheel mounts, the head yoke, nested telescoping sleeves, ankle guards and the waist shroud. The loader adds no blanket exclusion between robots. Exterior checks use the compiled hulls and six-view surface samples. A 2.5 mm radius gauge checks access to suspect recesses. Sampling can miss narrow features, and a finite probe may contact a nearer surface before reaching a deep slot. Neither test certifies a continuous error bound or hardware behavior.

The derived geometry retains each source model’s license and notices. Keep the corresponding `SOURCE.md`, license files and upstream notices with the assets.
