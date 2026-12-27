# Compact V2 Mecanum external spider reinforcement: failed envelope candidate

## Objective

Test whether a face-mounted external reinforcement can spread the inboard cartridge reactions across the outer side plate without enlarging the wheel's radial envelope. The candidate adds a central annular ring, nine radial arms and nine elliptical support pads to each side of each wheel assembly. It also updates the roller bores and axle-pin proxies to the inboard support sizing scenario so the scene is internally consistent for that redesign case.

## Scenario contents

- 8 wheel assemblies and 72 rollers.
- All 72 roller bores rebuilt to 8.0885 mm.
- 72 axle pins rebuilt to 7.8885 mm diameter and 30.4932 mm length, ending at the outer faces of the inboard cartridge envelopes.
- 144 inboard cartridges and 144 tapered axial standoffs retained.
- 16 hub reinforcement rings, 144 radial arms and 144 elliptical support pads.
- 2.0 mm reinforcement thickness on each external side.
- Total axial wheel width: 40.7419 mm against a 44 mm reference package.

## Result: rejected

The complete reinforcement candidate does not pass its geometry screen:

- 432 reinforcement-to-existing-component surface-intersection object pairs are detected, primarily at the support pads and radial arms against roller/standoff envelopes.
- The full reinforcement mesh vertex envelope reaches 88.5504 mm diameter, exceeding the 88.4 mm tread reference by approximately 0.1504 mm in diameter (0.0752 mm radially).
- The axial package itself remains within the 44 mm reference, with approximately 3.2581 mm remaining.
- The replacement 7.8885 mm pins have zero detected surface intersections with the 8.0885 mm re-bored roller meshes in the pin-to-roller screen.

The centerline-only radial margin computed for the pads is not the true outer envelope; the full vertex envelope is the controlling geometric measure. This is recorded explicitly in the JSON report.

## Artifacts

- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_reinforcement_candidate_v1.blend`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_external_spider_reinforcement_candidate_v1.py`
- Report: `simulation/results/compact_v2_mecanum_external_spider_reinforcement_candidate_v1.json`
- Tests: `tests/test_mecanum_external_spider_reinforcement_candidate_v1.py`

## Interpretation and next design gate

The outside face of the side plate is not a clear mounting plane: roller-end and standoff geometry occupy the nominal reinforcement zones. A flat radial-arm spider with support pads placed directly over the projected cartridge axes is therefore not a viable topology. The next carrier concept should be scalloped or offset around the roller-end volumes, or should use an independent inboard ring/lug structure whose load path avoids these occupied regions. It must be checked against the complete roller, pin, cartridge, standoff and side-plate geometry before structural work begins.

The axial package passing does not offset the radial and interference failures. No bearing/material choice, attachment, plate bending, stress, stiffness, fatigue, fastener/weld group, retention, lubrication or manufacturing validation has been completed. Loaded movement, vehicle lifting, structural release and manufacturing remain unauthorized.
