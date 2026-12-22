# Contact-shoe kinematic end-effector — concept V1

## Objective
Convert the actual V3 stowed contact shoe into the V6 sidewall-contact orientation using a separate guided and lockable end-effector.

## Proposed architecture
- Two parallel 8 mm guide rods in a 150 mm cassette; carriage travel is 60 mm longitudinally.
- Clevis hinge with an 8 mm shaft rotating 90 degrees about X.
- Two guided telescopic support rods creating 9 mm additional stand-off/travel. The hinge axis is offset 4 mm above the shoe centroid; the telescopic stage starts 4 mm behind the pivot, preserving the stowed shoe centre while lifting the final contact patch by approximately 4 mm.
- Three distinct retention interfaces: 6 mm slide pin, 6 mm hinge detent and 5 mm extension pin.

## Motion sequence
| Frame | State | Slide | Rotation | Support extension |
|---:|---|---:|---:|---:|
| 1 | Stowed | 0 mm | 0° | 0 mm |
| 21 | Slide and lock | 60 mm | 0° | 0 mm |
| 41 | Rotate and lock | 60 mm | 90° | 0 mm |
| 61 | Extend and lock | 60 mm | 90° | 9 mm |

## Scope and limitations
This is one representative front-left module and reuses the actual V3 rubber/backing meshes. A 4 mm upward hinge offset is compensated in the stowed state by the support-stage datum, so the shoe centre is maintained in storage and rises about 4 mm after rotation. The existing robot arm provides the remaining approximately 572 mm lateral travel to the tyre after the module’s net 5 mm normal-direction offset. This module is not yet integrated into all eight positions. Exact mesh collision checking, bearing tolerances, pin-hole geometry, actuator design, full kinematic path, underbody clearance, strength, load, fatigue and vehicle-lifting safety have not been validated. The 9 mm extension is a support-stage stroke; it does not reshape the backing mesh itself from 3 mm to 12 mm.

## Files
- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoe_kinematic_module_v1.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_contact_shoe_kinematic_module_v1.py
- Report: cad/reports/robot/contact_shoe_kinematic_module_v1.json
- Renders: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/renders/contact_shoe_kinematic_module_v1/
