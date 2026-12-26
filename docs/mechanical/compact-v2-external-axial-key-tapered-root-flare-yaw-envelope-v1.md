# Compact V2 — sharp tapered-root-flare sampled yaw envelope V1

**Status:** `SHARP_FLARE_CLEAR_OF_SELECTED_VEHICLE_PROXIES_FOR_SAMPLED_0_TO_90_DEG_YAW`  
**Scope:** one front-left sharp V1 root-clamp assembly, 16 clamp/fastener components, 14 selected front vehicle/rail/keep-out/yaw-bearing proxies, and 91 integer-degree yaw samples.

## Yaw scenario and method

The saved `YAW_ROTOR_ROOT | Front | sx-1 sy-1` starts at approximately **−90°** and has no yaw animation, operating limit or hard-stop definition in this scene. This screen applies an additional **0° to 90°** yaw offset, producing a sampled world-yaw range of approximately **−90° to 0°**.

The 0°–90° span is borrowed as an exploratory scenario from the separate yaw-bearing-cartridge study. It is not evidence that this root-clamp assembly is mechanically permitted to travel through that range.

At saved frame 121, all 16 clamp and M6 proxy components are checked against all 14 selected vehicle proxies at each integer-degree offset. Object bounds are transformed into the moving rotor frame. AABB separation is used as the broad phase; any AABB overlap would receive Blender Exact Boolean `INTERSECT`.

## Results

| Metric | Result |
|---|---:|
| Yaw offsets sampled | 91 (0° through 90°, 1° step) |
| Clamp and M6 proxy components | 16 |
| Selected vehicle proxies | 14 |
| Component/proxy pairs | 20,384 |
| AABB-overlap candidates | 0 |
| Exact Boolean tests required | 0 |
| Exact collisions found | 0 |
| Minimum positive AABB distance | 75.644446 mm |

The minimum positive AABB distance occurs at a **72° offset** (approximately −18° world yaw), between the upper clamp/bridge and `HOLLOW_SIDE_RAIL | Front | RIGHT`. The rotor-frame AABB separation vector is **[41.107565, 0, 63.500002] mm**.

Because all 20,384 pairs had disjoint AABBs, no exact Boolean intersection was required. This establishes separation only for the selected mesh proxies at the 91 sampled poses.

## Interpretation

The selected vehicle proxy set remains AABB-disjoint from the tested clamp and fastener proxies throughout this assumed 0°–90° offset sweep. The inclusion of all 12 M6 proxy parts extends the earlier single-frame vehicle audit, which considered only the four structural clamp solids.

The minimum AABB distance is a bounding-box metric, not a measured physical clearance. It does not include a tolerance allowance or account for unmodeled hardware and deformation.

## Limitations and authorization

- The 0°–90° range is a sensitivity scenario, not a selected operating range; hard stops and actual travel remain undefined.
- One-degree samples do not prove clearance at every intermediate angle.
- Only 14 selected front vehicle, rail, keep-out and yaw-bearing proxies are included; the complete vehicle and other robot modules are not certified.
- Suspension articulation, cable/hose routing, tolerance stack, fastener engagement, loaded deflection and dynamic effects are excluded.
- No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.py
python3 -m pytest -q tests/test_compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.py
```

Evidence:

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.py`
- Report: `cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.py`
- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend`
