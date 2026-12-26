# Compact V2 — sharp tapered-root-flare M6 vertical tool-access corridor V1

**Status:** geometric access screen for an assumed straight 5 mm across-flats hex key. This is not a confirmation of the actual installed fastener or service tool.

## Method

The audit places a conservative cylindrical corridor around the circumscribed radius of a 5 mm AF hex key, with an additional 0.10 mm radial margin. Four M6 head proxy centres are taken from the saved scene. Each probe runs vertically from 0.10 mm above the simplified head proxy to 5 mm above the upper-cap top. Blender Exact Boolean intersections are checked against the upper cap/bridge monolith, both side cheeks and the bottom cap.

## Results

- Fastener positions screened: **{d['fastener_count']}**.
- Tool-corridor/structural-solid pairs: **{d['pair_count']}**.
- Exact Boolean intersections above 0.001 mm³: **{d['collision_count']}**.
- Assumed hex-key circumscribed radius: **{d['tool_assumption']['circumradius_mm']:.3f} mm**.
- Conservative corridor radius: **{d['tool_assumption']['screen_corridor_radius_mm']:.3f} mm**.

| Fastener | Root-local XY (mm) | Head top Z (mm) | Corridor Z (mm) | Structural collisions |
|---|---:|---:|---:|---:|
| 1N | 125.00, -40.00 | 28.50 | 28.60–35.50 | 0 |
| 1P | 125.00, 32.00 | 28.50 | 28.60–35.50 | 0 |
| 2N | 143.00, -40.00 | 28.50 | 28.60–35.50 | 0 |
| 2P | 143.00, 32.00 | 28.50 | 28.60–35.50 | 0 |

## Interpretation and limitations

The assumed straight, vertical access corridor is geometrically clear of the four tested clamp solids. The tool probe stops 0.10 mm above the simplified fastener-head mesh; it does not model engagement within the internal hex recess. The actual M6 head type, socket/recess dimensions and tool were not established. Angled approach, hand access, torque-wrench body clearance, swing angle, cable obstruction and full vehicle service envelope are not evaluated.

This does not establish actual fastener/tool compatibility or serviceability under load. No structural, loaded-motion or manufacturing release is authorized.

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.py`
- Report: `cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend`
