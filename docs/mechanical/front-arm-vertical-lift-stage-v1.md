# Front-left vertical lift and yaw stage — concept V1

## Design decision
The initial horizontal pivot sweep intersected the front drive wheel. A lift-then-pivot path was tested against 177 scene meshes and 25 provisional underbody component proxies. The first tested vertical lift with zero sampled intersections was 32 mm. The next lower tested value, 30 mm, still collided with the drive-wheel envelope.

## Kinematic sequence
| Frame | State | Pivot lift | Arm yaw |
|---:|---|---:|---:|
| 1 | Stowed | 0 mm | 0° |
| 16 | Raised | 32 mm | 0° |
| 34 | Raised and deployed | 32 mm | 90° |

The arm pivot is elevated before rotation. The yaw rotor is a separate control from the vertical carriage so the carriage and its linear guides do not rotate with the arm.

## Prototype hardware represented
- Two vertical Ø8 mm guide rods, 22 mm centre spacing.
- A cantilever carriage plate, 122 × 42 × 6 mm.
- Two sliding bearing blocks and an M6 lead-screw/nut concept.
- A 32 mm Z-axis carriage stroke and a separate 90° vertical-axis yaw pivot.

## Clearance screen
At a 32 mm lift, all 19 yaw samples from 0° to 90° in 5° increments passed the triangle-BVH screen. The moving assembly reaches 122 mm at its highest point. Against the published global 139.7 mm minimum ground-clearance reference, the nominal arithmetic margin is 17.7 mm. The underbody proxy model includes 25 components, but their local positions and sections are partly assumed; this is not a measured vehicle clearance.

## Important remaining motion
The arm must remain elevated while it passes over the drive wheel. After the telescope reaches the tire, the contact shoe needs a compensating vertical drop of approximately 32 mm to return to the intended sidewall-contact height. That drop stage and the telescope extension are not yet modelled or validated in this V1.

## Limitations
This is a kinematic and packaging concept, not a load-rated mechanism. Guide-bore tolerances, bearing lengths, M6 screw lead/torque, anti-backdrive locking, fastener sizing, structural stress, fatigue, vehicle support and lifting safety remain open. The 32 mm result is based on sampled collision geometry and provisional underbody proxies.

## Files
- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_vertical_lift_stage_v1.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_vertical_lift_stage_v1.py
- Report: cad/reports/robot/front_arm_vertical_lift_stage_v1.json
- Sweep: simulation/results/first_arm_vertical_clearance_sweep_v1.json
- Renders: assets/renders/elantra_se_2025_compact_v2_vertical_lift_v1/
