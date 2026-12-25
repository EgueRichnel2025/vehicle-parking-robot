# Compact V2 — 3D cheek-to-cap tongue-group demand screen (V1)

**Status:** elastic point-support reaction and nominal face-bearing demand only. No tongue, mortise or cap capacity is verified.

## Purpose

The axial-key V2 architecture uses four small tongues per side cheek to engage blind mortises in the upper and lower caps. The preceding key-group screen calculated the force and moment entering each side cheek, but had not distributed that wrench through the four cheek/cap tongues. This screen closes that geometric load-transfer step.

## Tongue geometry

Each cheek has four tongues: two longitudinal stations at X = 118 and 124 mm, repeated at the top and bottom cap interfaces. The cheek-side Y centre is +30.5 mm or −30.5 mm, and the tongue Z centres are +9.225 and −9.225 mm.

Each tongue is 4.0 × 2.0 × 2.55 mm. Its nominal projected contact areas are:

| Direction | Contact face | Projected area |
|---|---|---:|
| Axial X | Y × Z = 2.0 × 2.55 | 5.10 mm² |
| Lateral Y | X × Z = 4.0 × 2.55 | 10.20 mm² |
| Vertical Z | X × Y = 4.0 × 2.0 | 8.00 mm² |

The face areas are nominal proxy geometry. They do not include local edge relief, partial contact, radii or actual tolerance stack.

## Wrench transfer and 3D reaction model

For each side cheek, the script takes the two key reaction vectors and their resultant force/moment about the existing M6 group centroid. It shifts the resultant to the centroid of the four cap tongues:

`M_C = M_O − (C − O) × F`

The four tongue centres form a symmetric X–Z rectangle. A simple equal-stiffness isotropic point-support model then solves the reactions:

`fᵢ = F/4 + ω × rᵢ`

`Sω = M_C`, where `S = Σ(|rᵢ|²I − rᵢrᵢᵀ)`.

For each tongue, the report stores X/Y/Z reaction components, resultant force and the nominal bearing demand on each of its three orthogonal mortise faces. It also verifies that all four reactions reproduce the shifted resultant force and moment.

This is an idealized 3D group model. It assumes all four tongues are simultaneously engaged, have equal stiffness and can transfer loads through all three orthogonal faces. Real mortise compliance is anisotropic, and the 0.20/0.125 mm nominal clearances mean contact may occur sequentially.

## High asymmetric load case

The inherited hypothetical case is 250 N per rope strand, block-reaction factor 6 and one-side-heavy retraction. The negative-side cheek receives approximately 3,156 N axial force. After shifting the wrench to the tongue-group centroid, the moment is:

- Mx = 0 N·mm;
- My = −3,156 N·mm;
- Mz = −9,487 N·mm.

The elastic model predicts these tongue reactions on the loaded cheek:

| Tongue | X position | Z position | Fx | Fy | Fz | Resultant |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 118 mm | +9.225 mm | 712 N | +791 N | −25 N | 1,064 N |
| 2 | 124 mm | +9.225 mm | 866 N | +791 N | −25 N | 1,173 N |
| 3 | 118 mm | −9.225 mm | 712 N | −791 N | +25 N | 1,064 N |
| 4 | 124 mm | −9.225 mm | 866 N | −791 N | +25 N | 1,173 N |

The strongest individual tongue has nominal demands:

| Face | Nominal bearing demand | Required nominal strength at factor 2 |
|---|---:|---:|
| Axial X face, 5.10 mm² | 169.88 MPa | 339.76 MPa |
| Lateral Y face, 10.20 mm² | 77.50 MPa | 155.01 MPa |
| Vertical Z face, 8.00 mm² | 3.14 MPa | 6.29 MPa |

The nominal axial bearing demand is not the only relevant component: torsion creates approximately 791 N lateral load at each of the four tongues on the heavily loaded cheek. The maximum tongue resultant is about 1.173 kN.

## Equilibrium and sweep size

The model processes all 90 source cable-reaction cases, both cheeks and four tongues per cheek. It expands each tongue into three screening-factor rows (1.5, 2 and 3), giving 180 group solutions and 2,160 demand rows.

Across all 180 group solutions:

- maximum force equilibrium residual: 0 N;
- maximum moment equilibrium residual: about `1.82×10⁻¹² N·mm`.

This confirms the algebraic reaction distribution. It does not prove the assumed stiffness, simultaneous engagement or material capacity.

## Main engineering implication

The cap interlock cannot be treated as a simple four-way split of the axial key load. The torsional wrench creates substantial lateral face demand, and the most loaded tongue carries more than the average axial share. The next study must examine contact sequence/backlash and the possibility that only a subset of tongues engages initially. Mortise sidewall tear-out, cap bending and tongue-root bending also need separate checks using measured section geometry and traceable material properties.

## Limitations

- Cable tensions and block reaction factors remain hypothetical sensitivity inputs.
- Equal stiffness and full simultaneous four-tongue engagement are assumed.
- No contact nonlinearity, backlash, partial contact, friction or local stress concentration is modeled.
- Nominal bearing pressures are not allowable stresses or capacities.
- Cap bending, mortise wall tear-out/block shear, tongue-root bending, fatigue, local yielding and bolt/clamp flexibility are not checked.
- No material, fastener grade, preload, manufacturing tolerance or design-code allowable is selected.

No structural release, loaded movement, vehicle lifting or manufacturing release is authorized.

## Evidence

- Script: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_cheek_cap_tongue_group_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_cheek_cap_tongue_group_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_cheek_cap_tongue_group_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_cheek_cap_tongue_group_v1.py`
- Key group source: `simulation/results/compact_v2_external_root_axial_key_group_demand_v1.json`
- M6 transfer source: `simulation/results/compact_v2_external_root_axial_key_m6_transfer_v1.json`
