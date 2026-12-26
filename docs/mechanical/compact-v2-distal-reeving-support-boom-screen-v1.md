# Compact V2 — distal reeving support-boom stiffness and section screen (V1)

**Status:** parametric screening only; no section, material, cable tension or support attachment selected.

## Geometry under study

Two stationary support booms carry the fixed cable blocks for the distal-anchor reeving concept:

- Extension boom: 251 mm nominal free span (root return at149 mm to fixed extension block at400 mm).
- Retraction boom: 451 mm nominal free span (root return at149 mm to fixed retraction block at600 mm).
- Sheave/cable lane eccentricity from the support-boom neutral axis: 16 mm estimated from the packaging sketch.
- Current CAD envelope candidate: square 14 × 14 mm booms, 18 × 18 × 18 mm root plates, 20 × 20 × 20 mm distal plates, and 28 × 22 × 20 mm root saddle ties.

These values describe proxy geometry only. The fixed blocks still need measured chassis mounting datums, attachment plates and a verified force path.

## Simplified cantilever model

The screen uses Euler–Bernoulli beam relations for a square section of side s:

- Area A=s²; second moment I=s⁴/12; outer fibre c=s/2.
- Axial stress is P/A.
- Eccentric end moment M=P·e produces bending stress M·c/I.
- Total tip deflection is approximated as axial PL/(EA) plus eccentric moment ML²/(2EI).

Assumptions are E=200 GPa, Fy=250 MPa placeholder and a 150 MPa combined-stress screen. These are not material selections or allowable design values.

## Sensitivity results

For one retraction boom taking a block reaction of 6 times the assumed per-strand cable tension:

| Assumed line tension | Block resultant | 8 × 8 mm boom deflection | 14 × 14 mm boom deflection |
|---:|---:|---:|---:|
| 10 N/strand | 60 N | 1.43 mm | — |
| 25 N/strand | 150 N | 3.58 mm | — |
| 100 N/strand | 600 N | — | 1.53 mm |
| 250 N/strand | 1500 N | — | approximately 3.83 mm |

At 600 N the 14 × 14 mm boom has an estimated combined normal stress of 24.05 MPa in this simplified model. For a 451 mm span and 6T reaction, the model requires roughly 13.1 mm square to stay under 2 mm deflection at 100 N/strand, and roughly 16.5 mm square at 250 N/strand. The 14 mm envelope therefore covers only the former illustrative scenario.

## Vehicle envelope sweep

The two boom sections were swept from 8 to24 mm square against the complete vehicle proxy scene at 21 animation samples. No proxy collisions appeared in the sampled range. Underbody lower-bound clearance decreased as the booms grew:

| Boom section | Minimum underbody proxy gap |
|---:|---:|
| 8 × 8 mm | 11.21 mm |
| 14 × 14 mm | 8.11 mm |
| 20 × 20 mm | 5.01 mm |
| 24 × 24 mm | 2.95 mm |

The 2.5 mm threshold is only a concept-screen proxy margin. The sweep changes the two booms only; it does not rebuild plates, saddles, block housings, welds, fasteners or chassis joints for every section.

## What this does not establish

The actual cable tension, block resultant, number of booms sharing load, sheave bearing reaction and support load path are unknown. The model omits shear deformation, local plate bending, torsion, lateral-torsional buckling, compression buckling, impact, fatigue, welds, bolts, joint slip, chassis flexibility and load redistribution. The 16 mm eccentricity is a packaging estimate. The 14 × 14 mm section must not be treated as a selected or qualified design.

Next, the rope topology and measured vehicle/chassis attachment datums must be fixed so a real load vector can be calculated. Then the support plates, saddle ties, boom joints and block shafts can be designed and subjected to a detailed structural review or FEA. No loaded movement, vehicle lifting or manufacturing release is authorized.

## Evidence

- Stiffness model: simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_support_boom_stiffness_v1.py
- Stiffness report and sweep: simulation/results/compact_v2_distal_reeving_support_boom_stiffness_v1.json, simulation/results/compact_v2_distal_reeving_support_boom_stiffness_sweep_v1.csv
- Section/clearance sweep: simulation/experiments/mechanical-design/sweep_compact_v2_distal_reeving_support_boom_sections_v1.py
- Section/clearance report and CSV: simulation/results/compact_v2_distal_reeving_support_boom_section_sweep_v1.json, simulation/results/compact_v2_distal_reeving_support_boom_section_sweep_v1.csv
