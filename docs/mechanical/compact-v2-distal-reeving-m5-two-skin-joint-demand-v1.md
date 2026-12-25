# Compact V2 — M5 through-bolt two-skin demand screen (V1)

**Status:** load-share sensitivity only. No M5 capacity, material allowable or joint release is established.

## Proxy geometry used

The separate Blender section audit found a hollow 54 × 16 mm root-beam proxy. At the four M5 rows, the measured proxy walls are approximately:

- upper skin: 2.976 mm;
- lower skin: 0.960 mm;
- internal face-to-face gap: 12.064 mm.

The M5 holes are located at root-local Y = ±15 mm, inside the cavity. Each through-bolt therefore crosses both skins, with a long unsupported span through the cavity. There is no crush sleeve or internal compression spacer in the current scene. These are mesh measurements, not physical gauges.

## Demand model

The script reuses all 90 load scenarios and maximum M5 bolt resultants from the preceding elastic bolt-group sensitivity study. It varies the fraction `alpha` assigned to the thinner lower skin, from 0 to 1, and compares six load shares and three screening factors, for 1,620 rows.

For each skin independently:

`A_so = 2 × (e_center − d_hole/2) × t_skin`

`tau_demand = F_skin / A_so`

`tau_required = tau_demand × SF`

The nominal edge distance is 7 mm, the clearance bore is 5.5 mm, and the clear edge ligament is 4.25 mm. A nominal bearing demand `F_skin/(d×t_skin)` is also reported.

## Critical hypothetical case

The inherited high sensitivity case is 250 N per cable strand, reaction multiplier 6 and one-side-heavy retraction. The maximum M5 bolt resultant is 1,893.9 N. At a screening factor of 2:

| Load-sharing assumption | Bottom-skin required shear strength | Top-skin required shear strength |
|---|---:|---:|
| Top skin takes all load | 0 MPa | 149.7 MPa |
| Equal 50/50 force split | 232.1 MPa | 74.9 MPa |
| Share proportional to skin thickness | 113.2 MPa | 113.2 MPa |
| Bottom skin takes all load | 464.2 MPa | 0 MPa |

The proportional split is only the idealized case that equalizes nominal shear stress; it is not demonstrated load sharing. The real joint may distribute force differently due to panel flexibility, bolt bending, clearances, preload and local contact.

For comparison, treating the entire 16 mm outer depth as one solid plate gives only 13.9 MPa nominal tear-out demand in this simplified formula. That is about 16.7 times lower than assigning the full load to the 0.96 mm lower proxy skin. The 16 mm envelope must not be used as a single bearing thickness across the hollow cavity.

## Design implication

An internal crush sleeve or fitted compression spacer is needed as a packaging concept to bridge the approximately 12.1 mm gap and prevent the two skins from being pulled together by bolt preload. It must fit in the cavity around the M5 shank and bear against both inner faces. Such a sleeve would address one compression/bending issue only; it would not automatically solve skin tear-out, edge distance, fatigue or the side-web load transfer.

## Limitations

- Cable loads and reaction factors remain hypothetical, not measured design loads.
- The two proxy skin gauges are not physical material thicknesses.
- Load split between the two skins is unknown.
- No sleeve exists in the current scene; crush, panel bending and bolt bending are not calculated.
- No local buckling, block shear, nonlinear contact, fatigue, FEA, material allowable or fastener capacity is included.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_m5_two_skin_joint_demand_v1.py`
- JSON: `simulation/results/compact_v2_distal_reeving_m5_two_skin_joint_demand_v1.json`
- CSV: `simulation/results/compact_v2_distal_reeving_m5_two_skin_joint_demand_v1.csv`
- Tests: `tests/test_compact_v2_distal_reeving_m5_two_skin_joint_demand_v1.py`
- Section audit: `cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json`
