# Compact V2 Mecanum internal through-fastener corridor ray screen V1

## Purpose

Independently check the internal wheel-space clearance behind the side plates at the 144 candidate fastener centres identified by the previous attachment-zone study. This audit uses world-space ray casts against the actual saved Blender meshes, rather than reusing the earlier 2D projected silhouettes.

The screen is deliberately limited to the internal path beginning just behind the side plate. It does not create or validate the matching bores through the side plate, monoblock or external cap.

## Inputs and artefacts

- Integrated source scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.blend
- Candidate centre CSV: simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv
- Audit: simulation/experiments/mechanical-design/audit_compact_v2_mecanum_through_fastener_internal_corridor_ray_screen_v1.py
- Report: simulation/results/compact_v2_mecanum_through_fastener_internal_corridor_ray_screen_v1.json
- Tests: tests/test_mecanum_through_fastener_internal_corridor_ray_screen_v1.py

Reproduce from the repository root:

    blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_through_fastener_internal_corridor_ray_screen_v1.py
    pytest -q tests/test_mecanum_through_fastener_internal_corridor_ray_screen_v1.py

## Method

For each of the 16 wheel-side interfaces, the audit:

1. Pairs the matching side plate, monoblock and cap using robot end, wheel position and face side.
2. Selects the 9 candidate centres inherited from the 3.2 mm shaft-clearance / 0.5 mm face-edge-margin attachment-zone map.
3. Collects the complete internal obstacle inventory for that wheel: 18 axial standoffs, 18 cartridges, nine rollers, nine replacement axle pins and one hollow hub sleeve.
4. Builds BMesh BVHTrees after transforming each obstacle mesh into world coordinates.
5. Starts rays 0.2 mm inboard of the inner plate face, aimed toward the wheel centre.
6. Samples each candidate passage at its centre and at three radial rings: 0.7, 1.4 and 2.1 mm. The three noncentral rings use 16 angular samples each.

This produces 49 rays per candidate hole, 7,056 rays in total. The 2.1 mm outer sample radius corresponds to a 1.6 mm nominal hole radius plus 0.5 mm radial clearance. Each ray is checked for up to 500 mm of internal path.

## Results

| Metric | Result |
|---|---:|
| Wheel-side interfaces | 16 |
| Candidate hole centres | 144 |
| Internal obstacle meshes screened | 880 |
| Ray samples per hole | 49 |
| Total world-space rays | 7,056 |
| Rays without internal obstacle hit | 7,056 / 7,056 |
| Rays with internal obstacle hit | 0 |
| Maximum screened ray length | 500 mm |

Every sampled point at every candidate location cleared the projected internal component geometry in the integrated raised-pivot scene. The result independently supports the internal corridor geometry for the candidate Ø3.2 mm passage plus 0.5 mm radial clearance scenario.

## Critical scope limitation

The side plate, monoblock and external clamp cap were excluded from the obstacle list on purpose. Their aligned holes have not been cut into the saved solids yet. Therefore:

- This is an internal clearance ray screen, not a completed through-hole model.
- The 49 samples per location are discrete rays; they do not prove a continuous swept-cylinder clearance envelope.
- No fastener, thread, nut, washer, head, tightening tool or retention method is selected.
- No material, preload, joint capacity, cap stiffness, local plate bending, fatigue or load transfer is validated.

The earlier 2D projection and this 3D sample-based screen agree that there is room behind the side plate at the selected centres under the stated radius and clearance assumptions. The coordinated bore geometry through all three external layers remains the next CAD step.

## Release status

- Internal sampled-ray screen: passed for this geometry scenario.
- Continuous cylindrical clearance: not proven.
- Matching bores through cap, monoblock and plate: not created.
- Fastener family or attachment method: not selected.
- Structural, loaded-motion and manufacturing release: not authorized.
