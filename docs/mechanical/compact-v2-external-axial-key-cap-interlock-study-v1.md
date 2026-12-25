# Compact V2 — external axial-key cheek/cap interlock and bridge monolith (V1)

**Status:** independent geometry and sampled telescope-clearance validation passed. No bearing capacity, bolt preload, material, manufacturing process or structural release is selected.

## Architecture

The earlier M5 vertical through-bolts and internal crush sleeves were rejected because their shafts/sleeves entered the moving telescope envelope in the stowed states. The external side-key V2 avoids the guide channel but initially relied on the cheeks simply being captured between the top and bottom clamp caps. The bridge links and lateral rails also only overlapped the top cap geometrically.

This V1 adds positive axial engagement at both interfaces:

1. Each keyed side cheek receives four integral tongues: two longitudinal X stations at 118 and 124 mm, one each at its upper and lower edges.
2. Matching blind mortises are cut into the top and bottom caps. Axial motion of the cheek now loads the side faces of those mortises rather than relying only on friction between flat cheek/cap faces.
3. The two bridge links and two lateral support rails are Boolean-unified into one upper-cap/bridge proxy. This removes the four separate overlapping bridge interfaces in the CAD assembly.
4. The existing four vertical M6 through-bolts are retained at X = 112/130 mm, Y = ±36 mm. The four Ø6.5 mm clearance bores and Ø11.5 mm head counterbores are re-opened through the added bridge-link material.

## Tongue and mortise geometry

| Feature | Candidate geometry |
|---|---:|
| Tongue count | 8 total, 4 per cheek |
| Tongue X stations | 118 and 124 mm |
| Tongue Y centres | ±30.5 mm |
| Tongue X × Y × Z size | 4.0 × 2.0 × 2.55 mm |
| Mortise X × Y × Z envelope | 4.4 × 2.4 × 2.8 mm |
| Nominal clearance per side | 0.20 mm X, 0.20 mm Y, 0.125 mm Z |
| Top-cap residual roof above mortise | 0.25 mm |
| Bottom-cap residual outer wall below mortise | 2.25 mm |

The 8 tongues sit in blind mortises rather than passing through the cap. The small positive clearances avoid nominal Boolean penetration and provide an assembly allowance in the proxy.

## Upper bridge body

The original top cap, both bridge links and both lateral support rails are unified into one closed, single-component solid. The M6 clearance bores and head counterbores are then restored at all four existing fastener locations. The separate bottom cap remains as the opposing clamp member.

The 12 existing M6 shaft/head/nut envelopes have zero exact Boolean intersection with either cap body in the reopened model. The cheeks likewise have zero solid intersection with either cap; their tongues occupy the mortise volumes with the recorded nominal clearance.

## Independent validation

The separate reopen validator checks the saved scene hash, four primary structural meshes, one closed positive-volume component per mesh, the 8 tongue / 8 mortise inventory, M6 centre preservation, fastener-to-cap non-interference, cheek/cap non-interpenetration, disappearance of the four old overlapping bridge parts and exact collision against both telescoping stages:

- 4 primary structural solids;
- 12 M6 fastener envelope meshes;
- 160 exact Boolean stage intersections;
- 32 pairs per sampled frame;
- zero collisions at frames 1, 61, 121, 181 and 241.

The five states are discrete key positions, not a continuous swept-volume proof or dynamic yaw clearance result.

## Critical structural concern

The upper mortise leaves only **0.25 mm** of nominal cap material above its blind depth in the current proxy. This is a thin geometric roof and a clear follow-up risk for cap bending, local tear-out and manufacturing damage. The lower cap retains 2.25 mm on the outside. V1 should therefore be treated as a packaging/interface proof only; the top cap needs a thicker roof or shallower mortise before strength screening is meaningful.

The next variant will increase the upper cap thickness outward while preserving the M6 counterbore stack and revalidate the full vehicle envelope.

## Limitations

- Tabs, mortises, clamp parts and fasteners remain proxy geometry; real dimensions and materials are unverified.
- No tab bearing, mortise sidewall tear-out, cap bending, M6 bolt capacity, preload, fatigue or local contact analysis is included.
- The monolithic bridge is a Boolean-unified solid. No actual one-piece manufacturing, welding, forming or machining process is selected.
- Tongue/mortise tolerances, surface treatment, burrs, thermal effects and wear are not modelled.
- The distal cable reaction and key-group loads remain hypothetical sensitivities.
- No loaded movement, vehicle lifting, structural release or manufacturing release is authorized.

## Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_interlock_study_v1.py`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_interlock_study_v1.py`
- Build report: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v1.json`
- Validation report: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v1_validation.json`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v1.blend`
- Render: `assets/renders/compact_v2_external_axial_key_cap_interlock_study_v1/external_axial_key_cap_interlock.png`
- Tests: `tests/test_compact_v2_external_axial_key_cap_interlock_study_v1.py`
