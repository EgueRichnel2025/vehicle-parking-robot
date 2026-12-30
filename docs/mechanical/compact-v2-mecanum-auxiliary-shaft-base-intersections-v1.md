# Compact V2 Mecanum auxiliary shaft/base interference — v1

## Exact-solid findings

| Component family | Baseline positives | Baseline volume (mm³) | After 6.5 mm shift positives | After-shift volume (mm³) |
|---|---:|---:|---:|---:|
| `CONTINUOUS_OUTPUT_SHAFT` | 8 | 115981.929 | 8 | 115981.929 |
| `GEARBOX_ENVELOPE` | 0 | 0.000 | 8 | 38760.059 |
| `DRIVE_WHEEL_RING` | 6 | 0.269 | 0 | 0.000 |

## Interpretation

Redesign the wheel-to-base interface around both the Mecanum roller-pin axis paths and the continuous drive-output-shaft path. Do not use whole-module outboard translation as a clearance fix.

The whole-module shift is rejected: it does not remove the existing continuous output shaft/base intersections and introduces gearbox-envelope/base intersections. The pin/seat-only clearance result therefore cannot be treated as a viable wheel-module relocation.

## Limitations

- The base members are welded cuboid proxy solids reconstructed from the presentation scene; they are not verified production chassis profiles.
- The exact Boolean volumes do not predict stress, bearing reaction, load transfer or acceptable reinforcement design.
- The gearbox and drive wheel ring geometries include proxy/envelope meshes; collision findings require review against authoritative CAD and intended interfaces.
- The 6.5 mm root translation is diagnostic only and was never saved to a scene.
- No holes, slots, bearing bores, shafts, brackets, retainers or structural changes were selected.

## Machine-readable evidence

`simulation/results/compact_v2_mecanum_auxiliary_shaft_base_intersections_v1.json`
