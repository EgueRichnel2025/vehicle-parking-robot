# Compact V2 — sharp tapered-root-flare all-frame telescope envelope V2

**Status:** `SHARP_TAPERED_FLARE_CLEAR_OF_SAVED_TELESCOPE_PROXIES_AT_ALL_241_INTEGER_FRAMES`  
**Scope:** every integer frame of the saved sharp-sided root-flare V1 telescope animation; 16 clamp/fastener components against 16 front/rear telescope-stage proxies.

## Method

The audit reopens the saved V1 scene and first verifies its SHA-256 against the builder report. At each integer frame from 1 through 241, it evaluates all 256 clamp-component/stage pairs. AABB-disjoint pairs are rejected in the broad phase; every overlapping AABB receives Blender Exact Boolean `INTERSECT`.

The report stores one compact summary per frame, all exact-intersection candidates and any detected collision. It does not modify or resave the source scene.

## Results

| Metric | Result |
|---|---:|
| Saved integer frames screened | 241 / 241 |
| Clamp and M6 proxy components | 16 |
| Telescope stage proxies | 16 |
| Component/stage pairs | 61,696 |
| AABB-overlap candidates | 377 |
| Exact Boolean tests | 377 |
| Exact intersections above 0.001 mm³ | 0 |
| Minimum positive AABB separation | 1.199991 mm |

The minimum positive AABB separation occurs at frame 69 between `ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH` and `TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1`. Its rotor/world-axis separation vector is **[0, 1.199991, 0] mm**. This is a separation between bounding boxes, not an exact mesh-surface clearance or a manufacturing tolerance margin.

## Interpretation

No exact clamp/stage intersection above the stated volume threshold was found at any saved integer frame. The 377 broad-phase candidates were all checked by exact Boolean intersection. The other 61,319 pairs had disjoint AABBs and therefore could not intersect within the evaluated proxy geometry.

This extends the older five-keyframe audit to every integer frame in the saved animation. It is stronger coverage of that animation, but it is still a sampled timeline, not a mathematical continuous-collision proof.

## Limitations and authorization

- Sub-frame continuous collision detection and interpolation-bound proofs are not performed.
- Dynamic yaw is not included; see the separate yaw-envelope V1 study.
- The 16 moving-stage and 16 clamp/fastener meshes are CAD proxies, not physical metrology.
- Manufacturing tolerances, fastener engagement, loaded deflection, vibration, fatigue and material capacity are not evaluated.
- The result does not authorize loaded motion, vehicle lifting, structural release or manufacturing release.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.py
python3 -m pytest -q tests/test_compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.py
```

Evidence:

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.py`
- Report: `cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.json`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.py`
- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend`
