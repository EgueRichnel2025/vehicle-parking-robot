# Compact V2 Mecanum arm — telescopic hard stops and removable locks (V2)

**Status:** geometry / packaging study only  
**Scene:** `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.blend`

## Scope

This iteration starts from the V1 two-stage telescopic arm study and adds positive anti-extraction geometry plus removable cross-pin representations. It covers both robots and all four wheel arms on each robot: eight arm modules in total.

The goal is to check whether the stops, collars and pin stations can coexist with the current packaging proxies over the telescopic sequence. It does not define a production-ready locking or actuation system.

## Nominal geometry

| Feature | Study value |
|---|---:|
| Telescopic member length | 261 mm |
| Stage 1 section / channel | 34 × 7 mm / 28 × 5.5 mm |
| Stage 2 section | 22 × 3 mm |
| Root guide channel | 40 × 12 mm |
| Stage 1 extension | 96 mm |
| Stage 2 relative extension | 192 mm |
| Combined tip travel | 288 mm |
| Minimum root / inter-stage overlap targets | 50 mm / 69 mm |
| Outer capture collar | 6 × 38 × 10 mm |
| Inner capture collar | 6 × 26 × 4.5 mm |
| Root stop opening | 36 × 8 mm |
| Inner stop lugs | 2 × 3 × 3 mm |
| Outer / inner lock-pin nominal diameter | 4 mm / 3 mm |

Each of the eight modules has two fused root stop rings and a pair of inner-stage stop-lug stations. The assembly therefore contains 16 root rings and 32 inner stop lugs. The pin proxies provide stowed and deployed positions for the outer stage and nested and extended positions for the inner stage: 64 shafts and 64 heads across the full system.

## Motion stations

The 241-frame scene uses these key poses:

| Frame | Pose | Stage 1 | Stage 2 relative |
|---:|---|---:|---:|
| 1 | Stowed | 0 mm | 0 mm |
| 61 | Stage 1 extended | 96 mm | 0 mm |
| 121 | Fully extended | 96 mm | 192 mm |
| 181 | Stage 2 retracted | 96 mm | 0 mm |
| 241 | Fully retracted | 0 mm | 0 mm |

The lock-pin state changes are discrete animation states, not a physical actuator, operator procedure or safety interlock.

## Validation evidence

The recorded validation report is `cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2_validation.json`.

- All 12 grouped checks pass.
- The 32 arm structural meshes and 64 pin shafts are closed, connected meshes with positive volume.
- 40 exact stop-interface probes and 40 outer/inner kinematic lock-station checks are recorded as passing.
- 320 sampled pin-state alignments pass at the five key poses.
- No collision pairs were reported against the 176 Mecanum drive proxies, the rail/access-cover proxies or the underbody proxy envelopes.
- 135 underbody surface samples give a minimum sampled gap of 2.911 mm (the study threshold is 2.5 mm).

The boolean intersection probes report tiny residual numerical volumes in a few interfaces (maximum recorded combined value: 0.001201 mm³). These are treated as near-zero tolerance residuals by this geometric screen; they are not proof of a manufactured clearance or a contact-stress result. The underbody result is a sampled proxy-envelope check, not a complete surface-distance analysis against an OEM scan.

## Open engineering gates

Material selection, fasteners for the stop rings, stop impact capacity, pin shear and bearing stress, anti-loss pin retainers, insertion-force ergonomics, tolerances, wear, corrosion, fatigue and service procedure remain unresolved. No structural design approval, FEA, loaded motion, vehicle lifting or manufacturing release is authorized.

## Related files

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.py`
- Validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.py`
- Build inventory: `cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json`
- Validation report: `cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2_validation.json`
- Renders: `assets/renders/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2/`
