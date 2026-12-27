# Compact V2 Mecanum axial-width CAD candidate v1

## Candidate basis

This separate Blender scene implements the leading geometry-only case from `compact_v2_mecanum_axial_width_sweep_v1`: 0.5 mm radial clearance between the continuous side-plate rim and nominal roller tread, and 0.5 mm axial clearance between each side plate and the roller-core envelope.

The candidate preserves the nominal 44.2 mm roller tread-envelope radius, 35.2 mm roller centreline radius, 9 mm roller midspan radius and nine-roller / 45-degree arrangement. It shortens the roller Y half-span to 9.19 mm, giving a nominal roller axis length of 25.993 mm. The side plates are 87.4 mm in diameter and are positioned at ±16.871 mm from the wheel centre plane. The hub sleeve is shortened to the roller-core envelope.

## Generated files

- Blender scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_width_variant_v1.blend`
- Build report: `cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1.json`
- Render: `assets/renders/compact_v2_mecanum_axial_width_variant_v1/front_left_mecanum_wheel.png`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_axial_width_variant_v1.py`
- Independent validation report: `cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1_validation.json`

The original `compact_v2_platforms_mecanum_packaging_study_v1.blend` baseline is not overwritten.

## Current geometric intent

The target full wheel envelope is approximately 36.742 mm axially by 87.4 mm radially, compared with the 44 mm × 90 mm smooth-wheel reference envelope. The independent Blender validator reopened the saved scene and recomputed mesh topology, exact adjacent-roller intersections, exact pin/roller intersections, hole-edge ligaments, dimensional envelopes and per-corner axial gaps rather than accepting the sweep report alone. It passed all checks across the eight corners:

- 72 rollers, 16 side plates, 8 hub sleeves, 72 pins and 8 drive roots found.
- Maximum exact adjacent-roller intersection: 0.0 mm³.
- Maximum exact pin/roller intersection: 0.0 mm³.
- Minimum side-plate hole-edge ligament: 3.0658 mm.
- Complete axial wheel width: 36.7419 mm at all eight corners.
- Maximum side-plate diameter: 87.4000 mm.
- Side-plate-to-roller-core axial gap: 0.499994 mm.

Build report status: `AXIAL_WIDTH_VARIANT_BUILT_AND_INDEPENDENT_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY`. Validation report status: `INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY`.

## Limitations

This is a packaging geometry candidate, not a selected or released wheel. A shorter roller can reduce contact area and increase local contact pressure, roller deflection, pin bending and bearing loads. The model does not validate load-sharing contact, materials, roller bearings/bushings, pin strength, thrust retention, fastening, fatigue, friction, traction, thermal duty, braking, structural safety or physical contact. The 44.2 mm tread envelope remains conditional and is not a measured effective rolling radius. No loaded motion, lifting, or manufacturing is authorized.
