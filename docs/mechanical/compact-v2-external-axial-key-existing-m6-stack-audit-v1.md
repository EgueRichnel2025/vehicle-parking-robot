# Compact V2 — audit of the existing vertical M6 clamp stack (V1)

**Status:** existing packaging fasteners verified at five discrete telescope states; no fastener capacity or positive bridge load path is released.

## Existing fastener architecture

The external axial-key V2 scene inherits the original root clamp's **four vertical M6 through-bolts**. Their axes are along Z; they clamp the top and bottom caps across the two keyed side cheeks. This is not the separate two-horizontal-screw-per-cheek arrangement explored in the later positive-stop V3 experiment.

| Item | Existing proxy geometry |
|---|---:|
| Bolt centres | X = 112 / 130 mm; Y = ±36 mm |
| X pitch | 18 mm (3D) |
| Row spacing | 72 mm |
| Nominal shaft diameter | 6 mm |
| Cap clearance holes | Ø6.5 mm, four aligned bores in each cap |
| Top-cap head counterbores | Ø11.5 mm nominal |
| Shaft Z envelope | −17.5…+9.5 mm |
| Head Z envelope | +9.5…+11 mm |
| Nut Z envelope | −17.5…−13 mm |

The fasteners sit outboard of the side-cheek faces. The two axial keys on each cheek are farther inboard, so the vertical fastener arrangement does not require new horizontal shanks through the key or telescope region.

## Collision audit

The four shafts, four heads and four nuts were independently tested against Stage 1 and Stage 2 at frames 1, 61, 121, 181 and 241:

- 12 fastener meshes;
- 120 exact Boolean pairs;
- 24 pairs per sampled frame;
- zero intersections at every sampled frame.

This establishes that the existing M6 envelopes are clear of both moving telescope members at those five states. It is not continuous collision detection or a structural check.

## Corrected load-path direction

The intended architecture should retain these four vertical M6 fasteners and the existing cap/cheek arrangement. The key lugs are integrated into the side cheeks and engage the root-beam side pockets. The cheek-to-cap interface still needs positive axial engagement; the new concept will add integral cheek tongues at the top and bottom edges with matching cap mortises. Those tongues should transfer axial load by bearing on the mortise faces, rather than relying solely on clamping friction.

The bridge links and lateral rails currently overlap the top cap geometrically, but no positive link-to-cap joint is qualified. The next CAD study will fuse the link/rail/cap envelopes into a single continuous proxy body, retaining counterbores and through-holes for the existing M6 stack.

## Important distinction from the 22 mm side-screw study

The 22 mm M6 pitch screen investigated an alternative horizontal side-screw layout. It is not the geometry used by the existing root clamp. This audit identifies the existing four-bolt vertical through-stack as the cleaner basis for integrating the external axial keys. The horizontal side-screw concept is therefore superseded as the preferred attachment route; its analysis remains archived for traceability.

## Limitations

- M6 shafts, heads, nuts, caps, cheeks and bridge members are proxy envelopes, not selected fasteners or manufacturing details.
- No proof load, preload, torque, thread engagement, bearing, tear-out, fatigue or bolt-group capacity is calculated.
- The cheek-to-cap interface remains friction/contact only until the proposed tongues and mortises are implemented and validated.
- The bridge-link-to-cap and bridge-rail connection is presently geometric overlap only.
- Five discrete motion states do not prove a continuous swept clearance envelope or dynamic yaw compatibility.

No loaded motion, vehicle lifting, structural release or manufacturing release is authorized.

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_existing_m6_stack_v1.py`
- JSON: `cad/reports/robot/compact_v2_external_axial_key_existing_m6_stack_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_existing_m6_stack_v1.py`
