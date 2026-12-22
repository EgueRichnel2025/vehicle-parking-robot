# Front-arm tip vertical drop stage — concept V1

## Purpose
The full first arm remains at the 32 mm raised level during its 90-degree yaw motion. Only the end-effector carrier translates downward by 32 mm after the pivot is complete. This avoids the previously detected collisions caused by lowering the entire arm.

## Datum and layout
The stage is located from the distal face of the moving telescope mesh (`YawMoving_Front_Compact_v2_retracted_36`) in the V1 lifted-and-pivoted pose. The distal face is estimated from the outermost mesh vertices along the radial telescope direction. The interface plane is vertical and its normal follows the radial telescope approach.

## Concept dimensions
- Local vertical drop: 32 mm.
- Two Ø6 mm vertical guide rods, 28 mm centre spacing, 56 mm span.
- M5 lead-screw/nut concept.
- Moving carriage plate: 60 × 42 × 6 mm.
- Vertical pad interface envelope: 70 × 50 mm.
- Separate stage root, fixed guides and moving carriage control.

## Motion sequence
Frames 1 and 16: drop stage retracted. Frame 34: arm has completed 32 mm lift and 90° yaw; drop stage remains retracted. Frame 40: only the end-effector carriage has moved down 32 mm.

## Important limits
This is a packaging/kinematic concept only. The interface envelope is not the final conformal V6 tyre shoe. No collision test against the tyre, chassis or underbody, no continuous collision detection, no guide-bushing tolerance, screw torque, lock design, stress, fatigue, vehicle-support or lifting-safety validation has been performed. The measured telescope end-face datum is a geometric placement reference, not proof of correct tyre contact.

## Files
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v1.blend`
- Builder: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_tip_drop_stage_v1.py`
- Report: `cad/reports/robot/front_arm_tip_drop_stage_v1.json`
