# Compact V2 — external axial-key cap interlock with thickened roof

**Status:** independently reopened geometry and selected vehicle-proxy clearance passed. No structural strength, physical material, bolt preload or manufacturing release is selected.

## Why V2 exists

V1 added cheek tongues and matching cap mortises, then fused the bridge links and lateral rails into the upper cap. Its upper mortise roof was only **0.25 mm** thick. That was recorded as a clear local strength/manufacturing risk, so V2 adds a 2 mm roof doubler to the upper cap while leaving the tongue and mortise interfaces unchanged.

## Upper cap geometry

| Parameter | V1 | V2 |
|---|---:|---:|
| Original cap base top | 11.0 mm | 11.0 mm |
| New outside top | 11.0 mm | 13.0 mm |
| Overall cap thickness (Z = 8…top) | 3.0 mm | 5.0 mm |
| Blind mortise depth | 2.75 mm | 2.75 mm |
| Roof above mortise | 0.25 mm | 2.25 mm |
| Roof increase | — | +2.0 mm |

The doubler is Boolean-unified with the existing `ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH`. Before union, four Ø11.5 mm head-well cutters are assembled into one compound cutter and applied to the doubler. This preserves the aligned M6 head recesses through the new 2 mm layer and avoids the non-manifold edges seen when the bores were cut sequentially.

The existing vertical M6 stack remains at X = 112/130 mm, Y = ±36 mm. The base stack still has Ø6.5 mm nominal shaft clearances and Ø11.5 mm head recesses. In the doubler, the Ø11.5 mm counterbores continue from Z = 9.5 to 13.1 mm, so the modeled head remains seated at its original Z location and is approximately 2 mm below the new upper surface.

### Fastener-access item still open

The source report records a nominal M6 head across-corners size of 11.54 mm, while the counterbore is Ø11.5 mm. The head mesh itself is a simplified proxy and does not establish a real fastener fit. The V2 extension also deepens the head well by 2 mm. Head seating, actual across-corners tolerance, socket/driver clearance and tool access must be resolved against the selected physical fastener before this stack can be adopted.

## Geometry validation

The builder and independent reopen validator both confirm:

- four primary solids (two keyed cheeks, upper bridge/cap monolith and lower cap), each closed, one connected component and positive volume;
- all eight cheek tongues and eight cap mortises remain present, with nominal 0.20 mm X, 0.20 mm Y and 0.125 mm Z clearance;
- upper cap top at Z = 13 mm and mortise roof of 2.25 mm;
- all 12 existing M6 shaft/head/nut envelope meshes have zero Boolean intersection with the upper and lower cap solids;
- both cheeks have zero solid interpenetration with either cap;
- all five telescope key frames remain clear of Stage 1 and Stage 2.

The complete assembly clearance validator evaluates 32 exact Boolean pairs per frame, 160 in total across frames 1, 61, 121, 181 and 241. It records zero intersections.

## Selected vehicle-proxy envelope audit

The thickened monolith was also compared in rotor-local coordinates with 14 selected front-vehicle proxy meshes: front side rails, top access covers, underbody keep-out volumes, lower control-arm keep-outs, front lower body/bumper and the front yaw-bearing housing. All 14 candidate AABBs are disjoint from the V2 monolith.

The nearest selected proxy is `YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1`, with an AABB distance of 108 mm. The smallest positive axis gaps across the candidate set are 93 mm in X, 14 mm in Y and 57.5 mm in Z (these minima can come from different objects).

This is an AABB screen of selected CAD proxies, not a complete vehicle certification. Hidden keep-out meshes are included. Dynamic yaw and loaded deflection are not represented.

## What remains unverified

- The 2.25 mm roof thickness is a geometric change only. No cap bending, mortise sidewall bearing/tear-out, local stress concentration, fatigue or plastic deformation calculation is included.
- No key/tongue capacity or actual load sharing is verified. The earlier key-group calculations assumed equal stiffness and full contact under hypothetical cable reactions.
- No M6 grade, preload, torque, proof load, thread capacity, head seating or tool access is selected.
- The Boolean-unified bridge is a single proxy solid; no actual one-piece machining, forming, welding or other manufacturing process is selected.
- Selected AABB checks cover 14 front-vehicle proxy meshes only. They do not establish complete vehicle clearance, dynamic yaw clearance or real-world tolerance.
- The five discrete telescope states do not prove continuous swept clearance between frames.

No loaded motion, vehicle lifting, structural release or manufacturing release is authorized.

## Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_interlock_study_v2.py`
- Build report: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v2.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_interlock_study_v2.py`
- Validation report: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v2_validation.json`
- Vehicle envelope audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_cap_vehicle_envelope_v2.py`
- Vehicle envelope report: `cad/reports/robot/compact_v2_external_axial_key_cap_vehicle_envelope_v2.json`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v2.blend`
- Render: `assets/renders/compact_v2_external_axial_key_cap_interlock_study_v2/external_axial_key_cap_interlock.png`
- Tests: `tests/test_compact_v2_external_axial_key_cap_interlock_study_v2.py` and `tests/test_compact_v2_external_axial_key_cap_vehicle_envelope_v2.py`
