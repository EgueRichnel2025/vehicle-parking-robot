# Compact V2 asymmetric fold-transition screen — V1

**Date:** 2026-12-30  
**Status:** Candidate kinematic screen only — `NOT_RELEASED`

## Purpose

The uniform 75-degree stow-fold candidate reduced the V2 intermodule collision screen to 11 surface-intersection pairs distributed across three opposing module pairs. The uniform 90-degree candidate removed those sampled intersections, but produced a large displacement of the stowed contact-pad origins. This study tests a limited asymmetric alternative: retain a 75-degree fold bias on five modules and raise the bias to 90 degrees on one module in each of the three residual pairs.

The purpose is limited to screening cross-module surface intersections while preserving the already registered V6 pad positions at the fully deployed pose. It is not a mechanical design selection.

## Candidate pose law

The candidate uses a 75-degree base fold bias for all eight rotor/yoke modules. The following modules receive a 90-degree fold bias:

- `Front/sx+1/sy+1`
- `Rear/sx+1/sy+1`
- `Rear/sx+1/sy-1`

For each module, the added fold bias decays linearly with the primary pivot yaw:

```text
effective_yaw = pivot_yaw + module_fold_bias * clamp(1 - pivot_yaw / 90, 0, 1)
```

Therefore, the additional fold bias is zero when the primary pivot reaches 90 degrees. The deployed frame-121 pose remains coincident with the zero-fold-bias reference at the level of all 32 V6 contact-mesh origins.

## Audit method and coverage

The audit opens the committed two-stage contact-follow Blender scene in memory and does not save it. It reuses the existing world-space AABB broad phase and Blender BVH triangle-surface overlap check.

| Item | Coverage |
| --- | ---: |
| Moving rotor/yoke modules | 8 |
| Moving meshes | 168 (21 per module) |
| Cross-module mesh pairs per integer frame | 12,348 |
| Integer frames sampled | 241 (frames 1–241) |
| AABB candidate pair-frame cases | 342 |
| BVH surface tests | 342 |
| Unique surface-intersection pairs | 0 |
| Surface-intersection pair-frame events | 0 |
| Frames with detected surface intersections | 0 |

Every AABB candidate received a BVH surface test. The nearest cross-module AABB bounds overlap at frame 1 (`gap_mm = 0`); this is not a measured surface clearance. BVH found no triangle-surface intersection for that case, but this audit does not establish a positive minimum clearance.

## Contact-pad displacement

Displacement is measured against the zero-fold-bias pose for the same frame, using the world-space origins of the 32 V6 contact meshes.

| Measure | Result |
| --- | ---: |
| Maximum stowed origin shift, frame 1 | 2,154.000831 mm |
| Mean stowed origin shift across 32 mesh origins, frame 1 | 1,085.744061 mm |
| Maximum origin shift at fully deployed frame 121 | 0 mm |

The deployed endpoint is preserved, but the stowed geometry still moves by more than two metres at the maximum. This remains a substantial packaging problem and is not accepted as a compact stow arrangement.

## Interpretation

The asymmetric candidate passes the sampled intermodule triangle-surface intersection screen while retaining the V6 endpoint registration at frame 121. It is useful evidence that the remaining uniform-75-degree intersections are sensitive to per-module fold bias.

It does **not** demonstrate that the arms have a usable or safe stowed path. The zero AABB gap and large stowed pad displacement leave important geometric questions unresolved. The result is not a basis for changing the production scene or authorizing motion.

## Exclusions and limitations

- Only integer frames 1 through 241 are sampled. Intersections between frames are not ruled out; this is not continuous collision detection or a swept-volume proof.
- Only the 168 meshes descending from the eight yaw-rotor and pivot-yoke roots are included. Same-module telescope, bearing, joint and contact-shoe interfaces are excluded.
- Static chassis, suspension, tyre, drivetrain, rails, underbody proxies and the environment are excluded from this intermodule audit.
- AABB overlap is only a broad-phase condition. The audit does not compute a positive minimum surface-to-surface clearance or apply tolerance margins.
- The tyre meshes remain idealized geometry, and the V6 registration does not qualify loaded tyre deformation, contact pressure or a real load path.
- Actuators, joint limits, structural stiffness, fasteners, fatigue, manufacturing tolerances, physical fit and lifting loads are not qualified.

`loaded_motion_authorized`, `vehicle_lifting_authorized`, `structural_design_approved` and `manufacturing_release_authorized` remain false. The source Blender scene hash is unchanged.

## Reproduction and evidence

Run the audit from the repository root with Blender:

```bash
blender -b -t 2 --python cad/vehicle/tools/audit_compact_v2_asymmetric_fold_transition_v1.py
```

The generated report is `cad/reports/robot/compact_v2_asymmetric_fold_transition_v1.json`. It records input hashes, the per-module bias map, pad-origin displacement, full collision coverage, checks and explicit release limitations.
