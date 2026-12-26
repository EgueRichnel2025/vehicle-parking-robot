# Compact V2 — positive yaw-stop concept V1

**Status:** `POSITIVE_YAW_STOPS_PASS_SAVED_SCENE_GEOMETRY_SCREEN_STUDY_ONLY`  
**Input:** the independently validated two-row yaw-bearing cartridge V1 scene.  
**Output:** `compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_study_v1.blend`.

## Objective and architecture

The cartridge V1 separated the rotating spindle from the lift yoke but left the yaw travel limits undefined. This follow-on adds a positive geometric stop pair to all eight yaw modules without modifying the cartridge V1 source scene:

- Two fixed stop bosses are Boolean-integrated into the underside of each yoke-mounted support bridge.
- One radial dog/flag is Boolean-integrated into each rotating spindle.
- The dog travels between the two fixed bosses and is geometrically blocked if it is driven beyond either end.

This is a CAD stop concept, not a qualified impact-load path. The stop bosses use the current bridge body as their support; no separate attachment or material has been selected.

## Geometry assumptions

| Feature | Nominal study geometry |
|---|---:|
| Travel scenario | 0° to 90° |
| Stop contact radius | 13.0 mm |
| Fixed boss radial × tangential × height | 6.0 × 8.0 × 4.1 mm |
| Boss overlap into support bridge | 0.1 mm |
| Integral dog radial extent | 4.8–16.2 mm |
| Dog width × thickness | 4.0 × 2.0 mm |
| Spindle collar OD / bore / height | 13.0 / 9.8 / 2.0 mm |
| Nominal tangential end gap | 0.25 mm |

The 90° span is inherited from the saved kinematic animation to test the geometry against the existing motion envelope. It is not an established operating range, a vehicle requirement or a hard-stop setting selected from system-level requirements.

## Independent validation

The validator reopens the saved scene and verifies the scene/source hashes, all sixteen modified bridge/spindle meshes, both stops on every module and the stop interface through the complete saved animation.

| Check | Result |
|---|---:|
| Yaw modules | 8 |
| Fixed stop bosses | 16 |
| Integral rotating flags | 8 |
| Stop-pad pairs across 181 frames | 2,896 |
| AABB-overlap candidates in permitted motion | 0 |
| Exact stop collisions during permitted motion | 0 |
| Minimum positive stop AABB gap | 0.249982 mm |
| Start stops blocking 1° prohibited overtravel | 8/8 |
| End stops blocking 1° prohibited overtravel | 8/8 |
| Modified bridge/spindle overlaps with selected Mecanum proxies | 0 |
| Modified bridge/spindle overlaps with selected underbody proxies | 0 |

For a representative module, the first exact Boolean contact appears at approximately **0.911°** beyond the start limit and **0.908°** beyond the end limit. At 1° prohibited overtravel, every module shows positive intersection with the matching stop and zero intersection with the opposite stop. This measures geometric lost motion only; it is not a rated stopping tolerance.

The modified parts retain positive AABB separation from the selected drive and underbody proxy sets: **7.823 mm** minimum to the drive proxies and **3.000 mm** minimum to the underbody proxies. These are proxy-box results, not surface-metrology clearances.

## Static torque sensitivity follow-on

A separate 54-case analytical screen examines six hypothetical yaw torque inputs and nine dog section variants. For the present 4 × 2 mm dog, the nominal cantilever-root bending proxy is 118.3 MPa at 1 Nm, 591.3 MPa at 5 Nm and 1,182.7 MPa at 10 Nm. These are sensitivity results only; the yaw torque is not specified, no material allowable is selected and the model is not FEA. The result points to the dog root section as a critical follow-up, but does not select a new geometry. See `compact-v2-mecanum-yaw-stop-torque-sensitivity-v1.md`.

## CAD section variants and static comparison follow-on

The 6 × 3 mm and 8 × 4 mm dog sections have now been regenerated as separate Blender scenes and independently validated. Both preserve the nominal 0.25 mm tangential gap, show no stop interference over the 181-frame packaging scenario, and block 1° prohibited overtravel on all eight modules. Their static section sensitivity is compared against this 4 × 2 mm baseline in `compact-v2-mecanum-yaw-stop-cad-variants-v1.md`. Neither larger section is selected or structurally rated.

## Dynamic impact-energy sensitivity follow-on

A 768-case undamped first-peak energy screen now explores how hypothetical inertia, angular speed, continuing drive torque and equivalent stop stiffness influence the three dog sections. The load-input register remains `NOT_SPECIFIED` for the actual mechanism. See `compact-v2-mecanum-yaw-stop-load-inputs-v1.md` and `compact-v2-mecanum-yaw-stop-impact-energy-v1.md`.

## Load-path demand follow-on

A separate audit has traced the 768 hypothetical first-peak cases through the known dog/contact geometry and marked the boss-root, bridge/yoke, spindle/rotor, bearing and yoke/carriage interfaces that still lack physical joint and section definitions. See `compact-v2-mecanum-yaw-stop-load-path-demands-v1.md`.

## Limits and unresolved design work

- The 0–90° travel remains an inherited simulation scenario; the required operating range and end angles still need a system-level definition.
- Integer-frame checks cover the 181 saved animation frames, not continuous-time interpolation or unsampled dynamic motion.
- The 0.25 mm end gap and approximately 0.91° first-contact angle exclude manufacturing tolerance, wear, thermal growth and elastic deflection.
- No stopping torque, inertia, impact energy, contact pressure, local bearing stress, boss shear-out, spindle torsion or fatigue calculation is performed.
- No material, heat treatment, stop-face hardness, sacrificial bumper, fastener or manufacturing route is selected.
- The bearing cartridge, axial retention, yaw motor/reducer, brake, position sensor, homing/indexing, cable routing and emergency-stop strategy remain unqualified.
- No structural release, FEA approval, loaded motion, vehicle lifting or manufacturing release is authorized.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_positive_stops_study_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_positive_stops_study_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_positive_stops_study_v1.py
```

## Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_positive_stops_study_v1.py`
- Build report: `cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_positive_stops_study_v1.py`
- Validation report: `cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json`
- Tests: `tests/test_compact_v2_mecanum_yaw_positive_stops_study_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_study_v1.blend`
- Render: `assets/renders/compact_v2_mecanum_yaw_positive_stops_study_v1/positive_yaw_stops_detail.png`
