# Compact V2 — rounded-root-flare vehicle proxy envelope V1

**Status:** selected-proxy clearance screen at frame 121. It is not a complete vehicle CAD certificate or a dynamic yaw check.

## Scope

The audit checks all four modified clamp structural solids (upper cap/bridge monolith, lower cap, negative cheek and positive cheek) against fourteen selected front chassis, underbody, rail, body and yaw-bearing proxy meshes. Hidden keep-out meshes are included.

The 56 pairs are compared in the yaw-rotor local frame using axis-aligned bounding boxes. AABB-overlap pairs would receive an exact Boolean intersection; in this audit there are no AABB overlaps and therefore no exact narrow-phase operations are necessary.

## Results

| Metric | Result |
|---|---:|
| Structural clamp solids | 4 |
| Selected vehicle proxies | 14 |
| Clamp/proxy pairs | 56 |
| AABB overlaps | 0 |
| Exact Boolean follow-ups | 0 |
| Proxy intersections above 0.001 mm³ | 0 |
| Nearest selected proxy | Front yaw-bearing housing, 108.0 mm |

The minimum positive AABB separation by rotor-local axis across the tested pairs is:

- X: **93.0 mm**;
- Y: **10.6 mm**;
- Z: **57.5 mm**.

These minima occur on different pairs and are not a single 3D clearance vector. The nearest individual proxy is the yaw-bearing housing, separated by 108.0 mm along X.

## Interpretation and limitations

The rounded-root flares and matching entry reliefs do not enlarge the selected front clamp envelope enough to create any AABB overlap with the fourteen tested vehicle proxies at frame 121. Because all 56 boxes are disjoint, no exact mesh intersection is possible for those tested proxy pairs.

The audit does not include a complete vehicle mesh, all cable/hoses, suspension motion, dynamic yaw, loaded deflection or manufacturing tolerance. AABB separation is conservative for each selected object but does not prove physical clearance outside this proxy set. No loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_rounded_root_flare_vehicle_envelope_v1.py`
- Report: `cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_vehicle_envelope_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_rounded_root_flare_vehicle_envelope_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend`
