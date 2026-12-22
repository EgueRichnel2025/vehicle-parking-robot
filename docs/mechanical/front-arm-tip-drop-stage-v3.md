# Front-left tip drop stage — opposite arm stowed V3

## Current assembly state
The selected front-left V6 arm/telescope is shown in its deployed reference pose, raised 36 mm, with the V6 conformal shoe and new two-axis tip-drop stage. The opposing front-left arm, telescope and conformal shoe have been replaced by their actual stored meshes from the stowed V3 scene.

## Design decision
The selected arm retains its 563.92 mm outer deployed reach and 503.92 mm telescope reference. The opposing arm is stored so it no longer blocks the selected arm's yaw corridor. The stored replacement uses the existing retracted arm/telescope and stowed conformal shoe geometry.

## End-effector stage
- Vertical stroke: 36 mm.
- Two Ø6 mm vertical guides, 28 mm spacing, 66 mm guide length.
- M5 screw concept.
- Radial clearance stroke: 10 mm on +Y.
- The moving payload is the actual V6 offset link, lift stem, spherical seat, rubber and backing.

## Motion path
| Frame | Vertical drop | +Y clearance shift |
|---:|---:|---:|
| 34 | 0 mm | 10 mm |
| 44 | 4.5 mm | 8 mm |
| 54 | 9 mm | 8 mm |
| 64 | 13.5 mm | 6 mm |
| 74 | 18 mm | 6 mm |
| 84 | 22.5 mm | 4 mm |
| 94 | 27 mm | 4 mm |
| 104 | 31.5 mm | 2 mm |
| 114 | 36 mm | 0 mm |

## Validation
The end-effector path is checked at 37 positions, one millimetre per step, using exact triangle intersections against the rest of the scene. The accompanying validator also runs a 91-state, 1-degree increment yaw clearance sweep with the opposing arm in its actual stowed V3 configuration.

Important limitation: the isolated yaw test keeps the selected arm at its fully deployed telescope length. At yaw 0 that geometry extends beyond the nominal compact base envelope, and the tip stage itself is not yet folded into the stowed envelope. Therefore, the yaw test isolates the interference caused by the opposing deployed arm; it is not a complete stowed-to-deployed sequence. The next design task is to retract the selected telescope before pivot and provide a compact folded storage position for the tip stage.

## Limits
This is a CAD/kinematic concept, not a manufacturing release. It does not validate continuous collision between samples, stage-internal sliding fits, telescope actuation, locking, load, strength, fatigue, tyre deformation, suspension movement or vehicle-lifting safety.

## Final deliverables
- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v3.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_tip_drop_stage_v3.py
- Collision validator: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_tip_drop_stage_v3.py
- Reports: cad/reports/robot/front_arm_tip_drop_stage_v3.json and cad/reports/robot/front_arm_tip_drop_stage_v3_collision_validation.json
- Renders: assets/renders/elantra_se_2025_compact_v2_tip_drop_v3/
