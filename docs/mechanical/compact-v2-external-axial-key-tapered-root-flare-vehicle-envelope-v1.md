# Compact V2 — sharp tapered-root-flare vehicle proxy envelope V1

**Status:** selected front vehicle-proxy screen at frame 121; not a complete vehicle or dynamic yaw certificate.

## Scope

The four sharp V1 clamp structural solids are compared against 14 selected front underbody, rail, body, keep-out and yaw-bearing proxy meshes, for 56 AABB pairs. Hidden keep-out proxies are included. Because all pairs are disjoint, no exact mesh intersection is possible within this selected proxy set.

## Results

| Metric | Result |
|---|---:|
| Clamp solids | 4 |
| Selected vehicle proxies | 14 |
| AABB pairs | 56 |
| AABB overlaps | 0 |
| Nearest proxy | YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1 |
| Nearest distance | 108.0 mm |
| Minimum positive axis gaps across all tested pairs | X 93.0 / Y 10.6 / Z 57.5 mm |

The axis gaps are minima from different object pairs, not a single clearance vector.

## Limitations

The audit covers only the selected proxies, at one saved frame. It does not include a complete vehicle mesh, hoses/cables, full suspension articulation, dynamic yaw, loaded deflection or manufacturing tolerances. AABB disjointness applies only to the selected proxy boxes. No loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.py`
- Report: `cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend`
