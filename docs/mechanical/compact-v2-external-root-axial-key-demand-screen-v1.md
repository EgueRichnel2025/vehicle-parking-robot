# Compact V2 — external root axial-key demand screen (V1)

**Status:** nominal demand-only screen. No material capacity, allowable or load-sharing behavior is verified.

## Geometry used

The current external key package has four lugs, two on each side. Each lug is 7.4 × 4.5 × 7.4 mm. The matching blind pocket is 3.5 mm deep into the side web and 7.4 mm high at its bearing face. The nominal pocket bearing area is therefore:

`A_b = 3.5 × 7.4 = 25.9 mm²`

The 3.304 mm residual side-web strip behind the pocket provides a simplified section area:

`A_w = 3.304 × 7.4 = 24.4496 mm²`

The key neck section normal to the axial load is:

`A_k = 4.5 × 7.4 = 33.3 mm²`

All dimensions come from the current Blender proxy, not a measured physical arm.

## Load inputs and distributions

The screen reuses the 90 axial root-group demand cases from the previous cable/bolt-group sensitivity study. The high reference case remains hypothetical: 250 N per strand, block reaction factor 6 and one-side-heavy retraction, producing 3,000 N total root-group axial demand.

It compares four prescribed distributions:

- balanced four-key share (25% per lug);
- one side takes all (50% per lug on that side);
- 75/25 side split;
- one key takes the entire demand.

Three screening factors (1.5, 2 and 3) back-calculate required nominal strengths. The source root-group torsion is retained in the output, but not yet converted to key-force vectors in this first screen.

## Critical hypothetical case

For 3,000 N total demand:

| Sharing assumption | Maximum load per key | Pocket bearing demand | Required pocket bearing strength at SF 2 |
|---|---:|---:|---:|
| Four equal keys | 750 N | 28.96 MPa | 57.92 MPa |
| Two keys on one side | 1,500 N | 57.92 MPa | 115.83 MPa |
| 75/25 side split | 1,125 N | 43.44 MPa | 86.87 MPa |
| One key takes all | 3,000 N | 115.83 MPa | 231.66 MPa |

The corresponding required nominal side-web strip strength at SF 2 is approximately 61.35 MPa, 122.70 MPa, 92.03 MPa and 245.40 MPa respectively for the maximum-loaded key in each scenario. The key-neck axial stress is also calculated in the 4,320-row output table.

These values are demands or back-calculated required strengths only. They are not material capacities and do not mean the beam or key can safely carry these loads.

## Model limits and next step

- Cable line tensions and 2/4/6 reaction multipliers remain hypothetical inputs.
- The assumed key load sharing is not proven by clamp stiffness, tolerances or contact behavior.
- Root torsion is not yet resolved into the key group; this needs an eccentric group-reaction/vector model.
- The local side-web strip formula is a simplified average section demand, not a complete block-shear or tear-out calculation.
- Local key bending, partial contact, stress concentration, notch effects, side-wall buckling, fatigue, clamp-to-boom joints and manufacturing tolerances remain open.

The next calculation should distribute both axial force and the inherited moment across the four key positions, then screen pocket bearing, side-web block shear/net section and key-root bending. A physical section drawing/measurement and material grade are still required before any capacity check.

## Evidence

- Script: `simulation/experiments/mechanical-design/screen_compact_v2_external_root_axial_key_demand_v1.py`
- JSON: `simulation/results/compact_v2_external_root_axial_key_demand_v1.json`
- CSV: `simulation/results/compact_v2_external_root_axial_key_demand_v1.csv`
- Tests: `tests/test_compact_v2_external_root_axial_key_demand_v1.py`

No loaded motion, vehicle lifting or manufacturing release is authorized.
