# Compact V2 — V3 cheek/cap tongue-group demand screen

**Status:** recalculated elastic reaction distribution for the V3 tongue locations. No tongue, mortise or cap capacity is verified.

## Why the V2 load distribution is not reused

V3 moves each cheek's tongue/mortise row inboard from |Y| = 30.5 mm to |Y| = 29.5 mm to separate the top mortise from the Ø12 mm M6 headwell. This changes the centroid of the cap-tongue group and therefore changes the moment transferred from the M6 cheek group to the tongue group. The V2 tongue reactions are consequently not carried forward as if the geometry were unchanged.

## V3 geometry and model

Each cheek still has four tongues at X = 118 and 124 mm, with upper/lower Z centres ±9.225 mm. The new Y centre is +29.5 or −29.5 mm. Tongue size and nominal contact areas remain 4 × 2 × 2.55 mm:

- axial X face: 5.10 mm²;
- lateral Y face: 10.20 mm²;
- vertical Z face: 8.00 mm².

The screen takes the force/moment on each cheek from the preceding M6 transfer model, shifts that wrench from the M6 group centroid to the V3 tongue centroid, and distributes it through four 3D equal-stiffness point supports. It expands the results across all 90 inherited hypothetical load cases, both cheeks, four tongues per cheek and three screening factors.

## Results and traceability

The V3 JSON and CSV retain, for every source load case:

- the transferred force and moment about the new tongue centroid;
- the geometry-dependent reaction at each of the four V3 tongue positions;
- force and moment equilibrium residuals;
- nominal bearing demand on each orthogonal mortise face;
- back-calculated required face strengths for screening factors 1.5, 2 and 3.

This new report is the reference for V3. The older `compact_v2_external_axial_key_cheek_cap_tongue_group_v1` results describe the |Y|=30.5 mm V2 geometry and remain historical only.

The regenerated V3 sweep contains **180 cheek-group cases** and **2,160 per-tongue rows**. The maximum four-tongue reaction magnitude is approximately **1.015 kN**, with a maximum nominal projected-face demand of **169.9 MPa**. At a demand multiplier of 2, the corresponding back-calculated face-strength requirement is **339.8 MPa**. These are elastic point-support screening outputs, not stress predictions or material allowables.

## Important limitations

The four-point distribution assumes equal tongue stiffness and simultaneous engagement. The V3 mortises retain nominal clearances of 0.20 mm in X, 0.20 mm in Y and 0.125 mm in Z; tolerance and contact sequence may prevent equal load sharing. The model does not include nonlinear or unilateral contact, friction, preload, cap/cheek flexibility, local stress concentration or actual fit-up shims.

The source cable tensions, reaction multipliers and M6 cheek-group loads are hypothetical sensitivity inputs. No physical material, allowable, local bearing/tear-out capacity, fatigue life or manufacturing tolerance has been selected. The 0.5 mm nominal inboard cheek ligament is only a packaging dimension and must be checked with traceable physical geometry and material data.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.py`
- V3 geometry: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3.json`
- M6 transfer input: `simulation/results/compact_v2_external_root_axial_key_m6_transfer_v1.json`
