# Compact V2 Mecanum drilled clamp-cap interface candidate V1

## Purpose

Create coordinated clearance bores through the external clamp cap, fused spider monoblock and side plate at the 144 reference candidate centres. This candidate is built from the raised-pivot integration scene; the undrilled source scene remains unchanged.

The design intent is a three-layer geometric passage. It is not a released fastener pattern or a structurally validated joint.

## Candidate geometry

| Parameter | Result |
|---|---:|
| Wheel-side interfaces | 16 |
| Candidate centres per interface | 9 |
| Aligned passage locations | 144 |
| Outer layers | cap / monoblock / side plate |
| Openings in each outer layer | 144 |
| Total aligned layer openings | 432 |
| Illustrative clearance diameter | 3.2 mm |
| Cutter segments per hole | 64 |
| Boolean targets modified | 32 |
| New bores cut | 288 |
| Cap openings reused | 144 |

The centres are inherited from the 3.2 mm attachment-zone study with 0.5 mm planar edge margin and 0.5 mm projected internal-obstacle clearance. No fastener standard is selected.
## Source and artefacts

- Source scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.blend
- Drilled scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend
- Reference centres: simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv
- Builder: simulation/experiments/mechanical-design/build_compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1.py
- Build report: simulation/results/compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1.json
- Independent validator: simulation/experiments/mechanical-design/validate_compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1.py
- Validation report: simulation/results/compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1_validation.json
- Tests: tests/test_mecanum_drilled_clamp_cap_interface_candidate_v1.py

## Build process

For each interface, one cutter mesh combines nine 64-segment cylinders. Exact Boolean Difference is applied to the monoblock and side plate. The cap already contains matching openings and is reused unchanged. No internal wheel component is drilled.

The candidate is a new scene. It does not overwrite the source integration scene.
## Independent reopen validation

The validator reopens the saved Blender scene and samples each layer at all nine inherited centres. For every hole and each of the three layers, it checks the centre, 16 radial samples at 1.55 mm and 16 wall samples at 1.70 mm.

| Check | Result |
|---|---:|
| Cap / monoblock / plate objects | 16 / 16 / 16 |
| Aligned openings | 432 |
| Centre rays clear | 432 / 432 |
| 1.55 mm samples clear | 6912 / 6912 |
| 1.70 mm wall samples hit | 6912 / 6912 |
| Closed, connected outer-layer meshes | 48 / 48 |
| Maximum contact-plane deviation | 0 mm |
| Axial package width | 43.241877 mm |
| Axial package limit | 44.0 mm |
| Remaining nominal axial margin | 0.758123 mm |

No sample failures were recorded. All 48 solids remain watertight, single-component meshes with positive signed volume.

## Reproduction

    blender -b --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1.py
    blender -b --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1.py
    pytest -q tests/test_mecanum_drilled_clamp_cap_interface_candidate_v1.py
## Important limitations

The centre and radial ray samples verify the expected openings and surrounding material but do not mathematically prove a continuous cylindrical clearance envelope or a manufacturing tolerance stack.

The earlier internal-wheel-space audit sampled 7056 rays from just inboard of the plates and found no hits in standoffs, cartridges, rollers, pins or hub sleeves. That is also a discrete screen, not a swept fastener-cylinder proof.

No screw, nut, washer, thread, head form, preload, torque, tool access, retention method or tightening sequence is selected. Blind-thread feasibility in the 3 mm side plate is not established. No contact pressure, edge tear-out, plate bending, monoblock stress, cap stiffness, fatigue, joint capacity or load transfer is calculated.

Bearings and axle-pin axial retention remain unresolved. Structural and manufacturing release remain unauthorized.

## Next design gate

Define the actual clamping and retention architecture around these coordinated bores. The next study must account for both wheel faces, tool access, nut or alternative retention envelopes, tolerance stack, minimum local ligament and the load path through the cap, monoblock and side plate before selecting hardware or calculating joint strength.
