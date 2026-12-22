# First-arm pivot and return-lowering sweep V1

## Test setup
- Source assembly: `elantra_se_2025_robot_compact_v2_first_arm_module_integration_v2_4.blend`.
- Moving set: 49 mesh objects belonging to the front-left arm, contact-shoe module and attachment.
- Obstacles: 177 scene meshes and 25 provisional underbody component proxies.
- Vertical lift samples: every 2 mm; pivot samples: every 5 degrees; post-pivot return samples: every 2 mm down from the raised height.
- Collision method: world-space triangle BVH overlap.

## Result at 32 mm lift
The full vertical lift and 0–90 degree pivot are free of sampled intersections. The nominal global height margin is 17.7 mm against the published 139.7 mm ground-clearance reference. However, lowering the entire arm back to its original height after the pivot produces 27 detected pairwise overlaps. The unique moving/obstacle pairs are recorded in `simulation/results/first_arm_pivot_lowering_v1.json`.

## Design decision
Do not lower the complete arm after yaw deployment. Keep the arm and pivot carriage at the elevated Z level while the lateral telescope extends toward the tire. Introduce a separate local vertical drop at the shoe end-effector, so only the pad descends from the elevated arm plane to the tire-sidewall contact height. This is a new hypothesis to test, not a validated solution.

## Caveats
Underbody component shapes and locations are partly assumed. The 5-degree/2-mm samples do not prove continuous collision freedom between samples. No load, stiffness, fatigue, suspension articulation, tyre contact pressure or vehicle-lifting safety analysis has been performed.
