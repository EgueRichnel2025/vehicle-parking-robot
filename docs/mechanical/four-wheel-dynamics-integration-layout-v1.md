<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Four-wheel dynamic integration — module layout audit V1

Date: 2026-12-10
Status: **coordinate-transform audit PASS; dynamic integration not yet performed**.

## Reference dimensions

- Wheelbase: 2720 mm; axle X coordinates: +1360 mm front and -1360 mm rear.
- Front track: 1593 mm; wheel-centre Y coordinates: +/-796.5 mm.
- Rear track: 1603 mm; wheel-centre Y coordinates: +/-801.5 mm.
- Single-module native wheel centre: (0, +796.5, +317.25) mm.

## Four module transforms

- Front right: root translation (+1360, 0, 0) mm; yaw 0 degrees.
- Front left: root translation (+1360, 0, 0) mm; yaw 180 degrees.
- Rear right: root translation (-1360, +5, 0) mm; yaw 0 degrees.
- Rear left: root translation (-1360, -5, 0) mm; yaw 180 degrees.

The 180-degree yaw mirrors the local X/Y arrangement while retaining world-up Z. The rear +/-5 mm translation compensates for the 5 mm difference between the rear half-track and the module's native 796.5 mm wheel-centre offset.

## Inventory after duplication

- 4 modules; 432 CAD proxy primitives (108/module).
- 24 tread rollers (6/module), 8 support arms (2/module), 8 wedge sliders and 8 TR24x5 screw representations.

## Validation

`simulation/experiments/mechanical-design/audit_four_wheel_module_layout_v1.py` checks wheelbase, both tracks, all four transformed wheel centres, left/right mirroring and duplicated component counts. Result: 10/10 PASS.

Output: `simulation/results/four_wheel_module_layout_audit_v1.json`.

## Boundary

This is only a coordinate-transform and inventory audit. It does not prove inter-module clearance, vehicle-body collision freedom, dynamic load sharing, pitch/roll stability, synchronization or physical feasibility. Those are required in the next integrated MuJoCo model.
