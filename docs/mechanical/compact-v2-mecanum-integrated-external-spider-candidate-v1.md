# Compact V2 Mecanum integrated external spider candidate

## Objective

Revisit the earlier external spider reinforcement after correcting the source-scene mismatches. This candidate is built on the integrated compact-variant assembly, which already contains the 25.993245 mm rebored rollers, 7.888530 mm replacement pins and 144 plane-clipped axial standoffs. It does not rebuild those components a second time.

The previous external spider result was not a reliable basis for rejection: it used the default 50.742 mm roller length rather than the compact-variant length, and the original standoff geometry protruded through the sideplate outer face. This version uses the corrected integrated assembly.

## Geometry

The candidate contains 16 hub rings, 144 radial arms and 144 elliptical support pads (304 proxy components total). The pad radial semi-axis is reduced to 4.5 mm; the tangential semi-axis remains 7.0711 mm. The reinforcement thickness remains 2 mm.

The builder reports a maximum outer diameter of 87.7602 mm against an 88.4 mm tread envelope, leaving approximately 0.3199 mm radial clearance. The total axial wheel width is approximately 40.7419 mm against a 44 mm packaging reference, leaving approximately 3.2581 mm.

## Artifacts

- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integrated_external_spider_candidate_v1.blend
- Builder: simulation/experiments/mechanical-design/build_compact_v2_mecanum_integrated_external_spider_candidate_v1.py
- Independent validator: simulation/experiments/mechanical-design/validate_compact_v2_mecanum_integrated_external_spider_candidate_v1.py
- Build report: simulation/results/compact_v2_mecanum_integrated_external_spider_candidate_v1.json
- Validation report: simulation/results/compact_v2_mecanum_integrated_external_spider_candidate_v1_validation.json
- Tests: tests/test_mecanum_integrated_external_spider_candidate_v1.py

The independent validator reopens the saved Blender scene, checks reinforcement counts, recalculates each support-pad centre in the wheel XZ plane, checks the pad's contact plane, then screens the reinforcement against rebored rollers, hubs, cartridges, integrated standoffs and replacement pins.

## Engineering boundary

This is a packaging geometry result only. The rings, arms and pads are separate proxy meshes and are not yet fused into one continuous carrier. The radial and axial envelope clearances are geometric screens, not tolerance stacks or strength margins. Attachment to the sideplate, material, fastener/weld layout, local plate bending, stress concentration, stiffness, fatigue, bearing life, pin retention and loaded motion are still unvalidated.

No bearing, material, weld, fastener, retention method or manufacturing process is selected. Structural and manufacturing release remain false.
