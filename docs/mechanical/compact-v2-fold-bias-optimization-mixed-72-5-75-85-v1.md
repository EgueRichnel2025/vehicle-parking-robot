# Compact V2 mixed per-module fold-bias screen — V1

**Date:** 2026-12-30  
**Status:** Kinematic/proxy candidate only — `NOT_RELEASED`

## Candidate

This refinement follows the failed 72.5°/85° candidate, whose late-frame intermodule screen found three surface-intersection pairs. The two Front modules on `sy=-1` were raised to 75°; the three selected 85° modules were retained and the other three remain at 72.5°.

| Module | Fold bias |
|---|---:|
| Front/sx+1/sy+1 | 72.5° |
| Front/sx+1/sy-1 | 75° |
| Front/sx-1/sy+1 | 85° |
| Front/sx-1/sy-1 | 75° |
| Rear/sx+1/sy+1 | 85° |
| Rear/sx+1/sy-1 | 85° |
| Rear/sx-1/sy+1 | 72.5° |
| Rear/sx-1/sy-1 | 72.5° |

The per-module added yaw follows:

`effective_yaw = pivot_yaw + module_bias * clamp(1 - pivot_yaw / 90, 0, 1)`

Thus the extra bias decays to zero at deployed pivot yaw 90°, retaining the registered deployed contact-pad origins.

## Intermodule screen

- 8 modules and 168 moving meshes.
- 12,348 cross-module mesh pairs considered per frame.
- All 241 integer frames (1–241) sampled.
- 342 AABB candidate pair-frame cases, all refined with BVH surface tests.
- 0 sampled surface-intersection pairs, 0 pair-frame events and 0 affected frames.
- Nearest cross-module AABB gap is 0 mm at frame 1; positive surface clearance and tolerance margin are not established.

This is a sampled integer-frame screen, not a continuous-time collision proof. Sub-frame intersections remain possible.

## Underbody proxy interval screen

The V3 auditor screened the platform insertion and articulated deployment/retraction path against 25 estimated underbody proxy components:

| Metric | Result |
|---|---:|
| Robot meshes | 516 |
| Unique robot/underbody pairs | 12,900 |
| Insertion pair evaluations | 12,900 |
| Deployment intervals | 2,400 |
| Deployment interval/pair evaluations | 11,520,000 |
| BVH refinements | 10,355 |
| Unresolved nonpositive lower bounds | 0 |
| Minimum conservative lower bound | 1.002136 mm |

The minimum is for `Front_Arm_-1_1_RAISED_PATH_beam` against the estimated `front_right_lower_arm_inner` proxy. The value is positive but extremely small and is not an accepted design margin. The V3 method uses conservative swept AABB bounds with selected BVH refinements to sampled tube centrelines; it is not a complete exact mesh-mesh swept-volume proof. The proxies are not OEM CAD or surveyed vehicle geometry.

## Contact-pad endpoint and stow displacement

All 32 V6 contact meshes remain parented to their matching Stage2 telescope members. The deployed frame-121 origin shift is 0 mm. At the stowed frame 1, maximum shift is 1,915.500267 mm and mean shift is 1,052.084899 mm relative to the zero-fold-bias pose. These are large offsets: this is a relative optimization, not a compact stow solution.

## Release status and limitations

`engineering_release = NOT_RELEASED`. The production scene and builder source remain unchanged. No vehicle lifting, loaded motion, structural design or manufacturing release is authorized.

The work does not qualify actuator dynamics, structural strength, fatigue, fasteners, retention, tyre deformation, load transfer, tolerance stack, physical fit, suspension travel, floor irregularity or loaded operation. Same-module telescope, bearing, joint and contact interfaces are outside the cross-module screen.

## Reproduction

```bash
blender -b -t 2 --python cad/vehicle/tools/audit_compact_v2_fold_bias_optimization_mixed_72_5_75_85_v1.py
pytest -q tests/test_compact_v2_fold_bias_optimization_mixed_72_5_75_85_v1.py
```

Outputs:
- `cad/reports/robot/compact_v2_fold_bias_optimization_mixed_72_5_75_85_v1.json`
- `cad/reports/vehicle/compact_v2_fold_bias_optimization_mixed_72_5_75_85_underbody_v1.json`
