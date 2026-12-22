# Front-left tip vertical drop stage — integrated concept V2

## What changed from V1
V1 was placed at the end of the folded/retracted 112 mm telescope proxy and was hundreds of millimetres short of the tyre. V2 instead starts from the deployed V6 scene, where the front-left arm is already extended to the tyre and the real conformal V6 shoe is present.

## Integrated reference geometry
- Outer arm: approximately 563.92 mm.
- Telescope: approximately 503.92 mm, ending at the front-left tyre.
- Existing transverse offset link: 108 mm.
- The stage is mounted at the measured distal face of `Front_Compact_v2_deployed_37`, after shifting the selected arm/telescope upward by 32 mm.
- The actual V6 offset link, lift stem, spherical seat, rubber and backing are the moving payload.

## Drop-stage concept
- 32 mm local vertical drop.
- Two Ø6 mm guide rods, 28 mm spacing and 64 mm span.
- M5 lead-screw concept.
- Open perimeter carriage frame with annular guide bushings and nut representation.
- A short transition bridge connects the carriage to the existing 108 mm offset link.

## Sequence shown
Frame 34: arm extended, raised 32 mm, already at 90° deployment; shoe payload is raised with the arm.
Frame 40: only the offset link, stem, spherical seat and V6 shoe payload move down 32 mm. The arm and telescope remain raised. The payload returns to its original V6 contact-pose coordinates.

## What is and is not validated
The V6 contact shoe was previously reported with a 2.0 mm minimum and 5.74 mm P95 geometric gap to the tyre mesh. This builder preserves those V6 shoe world coordinates at frame 40. This does not constitute a new collision sweep of the added stage hardware or the 32 mm motion. This V2 is an integrated packaging/kinematic concept for one front-left end-effector only. The full arm lift/yaw/extension path, new-stage collision margins, fasteners, guide-bore tolerances, actuator torque, locking, load, strength, fatigue, tyre deformation, vehicle support and lifting safety remain unvalidated.

## Files
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v2.blend`
- Builder: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_tip_drop_stage_v2.py`
- Report: `cad/reports/robot/front_arm_tip_drop_stage_v2.json`
- Renders: `assets/renders/elantra_se_2025_compact_v2_tip_drop_v2/`
