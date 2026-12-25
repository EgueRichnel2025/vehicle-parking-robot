# Compact V2 — rounded-root-flare all-telescope stage envelope V1

**Status:** five-frame geometric collision screen of the V2 rounded-root-flare clamp assembly against every saved telescope stage mesh proxy. This does not establish continuous motion, dynamic yaw or loaded clearance.

## Coverage

The study reopens the saved rounded-root-flare V2 scene and screens all 16 clamp components (upper/lower cap, two side cheeks, and twelve M6 shaft/head/nut proxies) against all 16 saved telescope stage meshes (front/rear, four corners, outer and inner stage). It evaluates five frames: 1, 61, 121, 181 and 241.

This creates **1,280 clamp-component/stage pairs** across the five frames.

## Two-phase collision method

Every pair first receives a world-space AABB test. A disjoint AABB proves that the two corresponding mesh proxies cannot intersect, so no expensive Boolean operation is required for that pair. Any overlapping/touching AABB is passed to Blender's Exact Boolean `INTERSECT` solver as the narrow phase.

Results:

| Frame | Pairs screened | AABB candidates | Exact Boolean tests | Collisions |
|---:|---:|---:|---:|---:|
| 1 | 256 | 2 | 2 | 0 |
| 61 | 256 | 2 | 2 | 0 |
| 121 | 256 | 1 | 1 | 0 |
| 181 | 256 | 2 | 2 | 0 |
| 241 | 256 | 2 | 2 | 0 |
| **Total** | **1,280** | **9** | **9** | **0** |

The remaining 1,271 pairs are separated by their AABBs. All nine exact narrow-phase checks return zero intersection volume above the 0.001 mm³ collision threshold.

## Interpretation

The rounded-root-flare clamp does not intersect any of the saved telescope stage proxies at the five tested frames. Coverage includes front/rear and all four corners, rather than only the matching front-left telescope. This is stronger discrete coverage than the 160-pair local check in the builder report.

## Limitations

- Only five discrete frames are evaluated; there is no continuous collision detection between frames.
- No full dynamic yaw sweep, loaded deflection, tire motion or full vehicle envelope is evaluated.
- The telescope and clamp solids are CAD proxies, not measured physical hardware.
- The test does not address fastener access, material strength, wear or manufacturing tolerance.
- No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_rounded_root_flare_all_telescope_envelope_v1.py`
- Report: `cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_all_telescope_envelope_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_rounded_root_flare_all_telescope_envelope_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend`
