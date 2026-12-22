# Front-left arm deployment sequence V4

## Architecture

The active front-left arm is represented by four nested 150 mm U-channel stages. Their retracted start offsets are 0, −15, −30 and −45 mm. In the deployed state, the three moving stages start at −138, −276 and −413.897 mm, giving a nominal 563.897 mm reach with 12 mm overlap between consecutive sections.

The channel geometry is raised 8 mm relative to the pivot datum to clear the fixed chassis rail. The folded tip stage is lowered an additional 5 mm for storage, and the stored conformal shoe is also lowered by 5 mm. Together, these changes provide 5 mm nominal vertical-envelope headroom. The shoe is placed in a separate inboard parking pocket, 135 mm from its former slot datum.

## Motion sequence

| Frame | Phase | Lift | Yaw | Telescope reach | Tip state |
|---:|---|---:|---:|---:|---|
| 1 | Stowed | 0 mm | 0° | 195 mm | Folded; shoe in parking pocket |
| 16 | Raised | 36 mm | 0° | 195 mm | Folded |
| 34 | Pivoted | 36 mm | 90° | 195 mm | Folded |
| 40 | Tip stow slide retracted | 36 mm | 90° | 195 mm | Folded |
| 70 | Telescope extended | 36 mm | 90° | 563.897 mm | Folded |
| 72 | Tip vertical alignment | 36 mm | 90° | 563.897 mm | Raised 13 mm from the lowered stowed datum |
| 76 | Tip unfolded | 36 mm | 90° | 563.897 mm | Deployed |
| 158 | Contact position | 36 mm | 90° | 563.897 mm | 36 mm local drop |

The terminal's total vertical movement from its compacted storage pose to the deployed datum is 13 mm: 5 mm additional stow compaction plus the original 8 mm alignment allowance. The 70 mm lateral stow slide and 90° fold remain conceptual kinematic controls. The stored V3 shoe is hidden at frame 76 and the deployed V6 shoe is shown at the tip. This is a visual state change only: the physical shuttle, pickup coupling and positive locking handover are not modelled.

## Collision screening

The V4 collision validator was run on the generated Blender scene using BVH candidate generation and exact triangle–triangle separating-axis tests against static scene obstacles.

| Motion phase | Sample count | Exact triangle intersections |
|---|---:|---:|
| Vertical lift, 0–36 mm at 1 mm | 37 | 0 |
| Yaw, 0–90° at 1° | 91 | 0 |
| Tip stow slide, 70–0 mm at 5 mm | 15 | 0 |
| Telescopic extension, 5 mm increments | 150 | 0 |
| Tip vertical alignment, 13 mm at 1 mm | 14 | 0 |
| Tip unfolding, −90–0° at 1° | 91 | 0 |
| Local shoe drop, 0–36 mm at 1 mm | 37 | 0 |
| **Total** | **435** | **0** |

The existing front-left pivot support Front_Compact_v2_deployed_35 is excluded as the intentional bolted/mating interface for the new boom. Each moving member was checked against static scene obstacles. The moving members were not collision-tested against one another; the nested telescopic sections have intentional geometric overlap and their sliding clearances are not yet designed or checked.

## Stowed envelope

The measured bounding envelope of the stored arm and tip assembly is:

| Axis | Min (mm) | Max (mm) | Span (mm) |
|---|---:|---:|---:|
| X | −1356.01 | −1152.17 | 203.84 |
| Y | −147.00 | 45.56 | 192.56 |
| Z | 33.50 | 85.00 | 51.50 |

The measured envelope is within the current nominal compact envelope of 620 × 384 × 90 mm, with 5 mm nominal vertical headroom. This is a geometric screen only; it does not establish manufacturing tolerances or deformation clearance.

## Remaining engineering work

- Design and validate real nested sliding pads, tube-wall thicknesses, end stops, positive locks and the telescopic actuator.
- Replace the abstract 70 mm slide and 90° tip fold with a dimensioned hinge/shuttle assembly and mechanical retention.
- Design the actual transfer of the stored conformal V3 shoe to the deployed V6 carrier; the current hide/show transition is not a mechanism.
- Check moving-member-to-moving-member collisions, inter-stage sliding clearances and continuous motion between the discrete samples.
- Perform structural, buckling, fatigue, deflection, screw torque, tire deformation, suspension and vehicle-lifting safety analyses before any physical prototype is loaded.

No load rating, fabrication readiness or vehicle-lifting safety is claimed.

## Files

- Blender scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v4.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_deployment_sequence_v4.py
- Collision validator: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_deployment_sequence_v4.py
- Build report: cad/reports/robot/front_arm_deployment_sequence_v4.json
- Collision report: cad/reports/robot/front_arm_deployment_sequence_v4_collision_validation.json
- Individual renders and contact sheet: assets/renders/elantra_se_2025_compact_v2_front_arm_deployment_v4/
