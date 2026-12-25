# Compact V2 — sharp tapered-root-flare all-telescope envelope V1

**Status:** discrete proxy collision screen of the verified sharp V1 flare concept.

## Coverage and method

The saved scene contains 16 clamp/fastener components and 16 telescope stage meshes spanning the front/rear corners and both telescoping stages. They are screened at frames 1, 61, 121, 181, 241, for 1,280 total component/stage pairs.

A world-space AABB broad phase first rules out disjoint pairs. Every AABB overlap is then checked with Blender's Exact Boolean `INTERSECT` solver.

| Metric | Result |
|---|---:|
| Pairs screened | 1,280 |
| AABB-disjoint pairs | 1,271 |
| AABB candidates | 9 |
| Exact Boolean tests | 9 |
| Collisions above 0.001 mm³ | 0 |

| Frame | Pairs | AABB candidates | Exact tests | Collisions |
|---:|---:|---:|---:|---:|
| 1 | 256 | 2 | 2 | 0 |
| 61 | 256 | 2 | 2 | 0 |
| 121 | 256 | 1 | 1 | 0 |
| 181 | 256 | 2 | 2 | 0 |
| 241 | 256 | 2 | 2 | 0 |

## Interpretation and limitations

No intersection was detected between the sharp V1 flare assembly and the saved telescope stage proxies at the five tested frames. AABB-disjoint pairs cannot intersect; only overlapping AABBs require the exact Boolean narrow phase.

This remains a discrete five-frame proxy test. It does not establish continuous collision freedom between frames, dynamic yaw clearance, loaded deflection, full vehicle clearance or physical metrology. No loaded motion, lifting or manufacturing release is authorized.

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.py`
- Report: `cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend`
