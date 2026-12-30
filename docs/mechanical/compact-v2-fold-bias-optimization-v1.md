# Compact V2 per-module fold-bias optimization — V1

**Date:** 2026-12-30  
**Status:** Candidate kinematic screen — `NOT_RELEASED`

## Objective

The previous asymmetric fold candidate eliminated the sampled intermodule surface intersections, but used 90-degree fold biases on three modules and still displaced one stowed V6 pad origin by 2,154.000831 mm. This study searched the choice of which member of each of the three residual 75-degree collision pairs should receive the larger fold bias. The selected assignment was then refined to 85 degrees and checked against both intermodule geometry and the two-platform underbody proxy model.

The production Blender scene and all builder sources remain unchanged. Only the in-memory audit pose law is modified.

## Selected per-module bias map

Five modules retain a 75-degree fold bias. Three receive an 85-degree bias:

| Module | Fold bias |
|---|---:|
| `Front/sx-1/sy+1` | 85° |
| `Rear/sx+1/sy+1` | 85° |
| `Rear/sx+1/sy-1` | 85° |
| Other five modules | 75° |

The added bias follows the same decay law:

```text
effective_yaw = pivot_yaw + module_bias * clamp(1 - pivot_yaw / 90, 0, 1)
```

Each additional bias therefore returns to zero at the deployed 90-degree pivot yaw, retaining the previously registered V6 pad positions at frame 121.

## Results

### Intermodule collision screen

| Item | Result |
|---|---:|
| Modules | 8 |
| Moving meshes | 168 |
| Cross-module mesh pairs per frame | 12,348 |
| Integer frames | 241 (1–241) |
| AABB candidate pair-frame cases | 342 |
| BVH surface tests | 342 |
| Unique surface-intersection pairs | 0 |
| Pair-frame intersection events | 0 |

No triangle-surface intersections were detected at the sampled integer frames. The nearest cross-module AABB pair still has a zero gap at frame 1. This means the bounding boxes touch or overlap; although its surfaces passed the BVH test, a positive minimum surface clearance has not been established.

### Underbody proxy screen

The V3 interval auditor was adapted in memory to apply the per-module yaw law to both rotor descendants and the 24 independent raised-path meshes. The scan includes the 25 estimated underbody components.

| Item | Result |
|---|---:|
| Robot meshes | 516 |
| Unique robot/underbody pairs | 12,900 |
| Insertion phase pair evaluations | 12,900 |
| Articulated intervals | 2,400 |
| Articulated interval pair evaluations | 11,520,000 |
| Exact mesh/BVH refinements | 10,378 |
| Unresolved nonpositive lower bounds | 0 |
| Minimum conservative lower bound | 1.002136 mm |

The minimum is for `Front_Arm_-1_1_RAISED_PATH_beam` against the `front_right_lower_arm_inner` proxy, over interval 174.8–174.9. The lower bound is positive, but it is extremely small and is not an accepted design clearance or tolerance margin.

### V6 pad-origin displacement

Displacement is measured against the zero-fold-bias pose at the same frame, for all 32 V6 contact-shoe meshes.

| Measure | Previous PR #19 candidate | Optimized candidate |
|---|---:|---:|
| Maximum stowed origin shift | 2,154.000831 mm | 1,972.033898 mm |
| Mean stowed origin shift | 1,085.744061 mm | 1,064.361990 mm |
| Maximum deployed frame-121 shift | 0 mm | 0 mm |

The maximum stowed displacement is lower by about 8.45% than the previous candidate, but remains almost two metres. This is a relative reduction, not evidence of a compact stow configuration.

## Interpretation

The selected 75°/85° module map passes the sampled intermodule surface-intersection screen and the V3 conservative underbody proxy lower-bound screen. It also preserves the V6 deployed pad-origin registration and retains all 32 pad meshes as children of their matching stage-2 telescopes.

This is a better screened candidate than the previous 75°/90° assignment, but it is not a mechanical solution. The intermodule test samples integer frames and does not establish a positive surface clearance. The underbody test is conservative interval AABB screening with selected BVH refinements to tube centrelines, not a complete exact mesh-mesh swept-volume proof. The 25 underbody components are estimated proxies, not OEM CAD or surveyed vehicle geometry.

## Explicit limitations and release gates

- No intermodule continuous swept-volume proof between integer frames.
- Zero nearest AABB gap for an intermodule pair at frame 1; no tolerance-aware positive surface clearance is certified.
- The underbody result uses 25 estimated proxy parts, not measured/OEM underbody geometry.
- Exact BVH refinements are applied only to selected tube-obstacle intervals; other bounds remain conservative swept AABB results.
- Tyre deformation, loaded contact pressure, retention, fasteners and load transfer are not qualified.
- Same-module telescope, bearing, joint and contact interfaces are outside this cross-module screen.
- Actuators, structural strength, fatigue, tolerances, physical fit and lifting loads are not qualified.

`loaded_motion_authorized`, `vehicle_lifting_authorized`, `structural_design_approved` and `manufacturing_release_authorized` remain false.

## Reproduction

Run both audits and regenerate the two JSON reports with Blender:

```bash
blender -b -t 2 --python cad/vehicle/tools/audit_compact_v2_fold_bias_optimization_v1.py
```

Outputs:

- `cad/reports/robot/compact_v2_fold_bias_optimization_v1.json`
- `cad/reports/vehicle/compact_v2_fold_bias_optimization_underbody_v1.json`
