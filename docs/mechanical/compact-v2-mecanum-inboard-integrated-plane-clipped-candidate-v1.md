# Compact V2 Mecanum integrated rebored and plane-clipped support candidate

## Why this integrated candidate exists

The earlier plane-clipped standoff scene inherited the original roller and axle proxy meshes from the cartridge-envelope scene. Those meshes still represented the original 3.2 mm bore and 3 mm pins. They could not validate the 8.0885 mm bore and 7.8885 mm pin sizing scenario.

A first integration run rebuilt rollers using the mechanical-design builder defaults and found 144 standoff-to-roller intersections. Investigation traced that mismatch to the helper default roller axis length of 50.742 mm, whereas this compact axial-width assembly is explicitly based on a 25.993245 mm roller axis length (Y half-span 9.19 mm). The integrated builder now overrides the helper to the compact variant roller length before generating the new bored barrels.

## Integrated geometry

The independent scene contains 8 wheel assemblies, 72 re-bored rollers, 72 replacement pin proxies, 144 cartridge envelopes and 144 obliquely plane-clipped standoff envelopes.

- Roller bore: 8.088530 mm
- Replacement pin diameter: 7.888530 mm
- Diametral bore-to-pin clearance: 0.200000 mm
- Compact variant roller axis length: 25.993245 mm
- Replacement pin length: 30.493245 mm
- Standoff start outer diameter: 12 mm
- Standoff nominal plate-end diameter: 10 mm
- Standoff bore: 8.088530 mm
- Oblique end rings are clipped to the measured sideplate inner-face Y plane.

## Blender and validation artifacts

- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_integrated_plane_clipped_candidate_v1.blend
- Builder: simulation/experiments/mechanical-design/build_compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.py
- Independent validator: simulation/experiments/mechanical-design/validate_compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.py
- Build report: simulation/results/compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.json
- Validation report: simulation/results/compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1_validation.json
- Tests: tests/test_mecanum_inboard_integrated_plane_clipped_candidate_v1.py

The builder and independent validator check roller, pin, cartridge, standoff and sideplate geometry together. Intended cartridge and sideplate interface contacts are reported separately from collisions. The pin fits have 0.2 mm diametral clearance in the screening geometry; no retention design is represented.

## Remaining blockers

The corrected integrated scene has no detected intersections between standoffs and rebuilt rollers, between replacement pins and rollers, or between replacement pins and cartridges. It also retains severe local packaging concerns: approximately 0.288 mm minimum clipped-end standoff wall and approximately 0.260 mm edge clearance to the sideplate perimeter. These are warnings, not structural acceptance.

This candidate still does not define the bearing model, axial pin retention, standoff attachment, plate reinforcement, carrier load path, material, fits, fatigue, strength, stiffness or loaded kinematic verification. No loaded motion, lifting, structural or manufacturing release is authorized.
