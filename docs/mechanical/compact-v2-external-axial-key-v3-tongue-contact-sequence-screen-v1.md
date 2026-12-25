# Compact V2 — V3 tongue contact-sequence and partial-engagement screen

**Status:** subset support-rank and load-redistribution sensitivity for the V3 tongue positions. Not a prediction of assembly contact order or a capacity check.

## V3 contact layout

The four tongues on each cheek are now centred at X = 118/124 mm, |Y| = 29.5 mm and Z = ±9.225 mm. The nominal clearances to the corresponding mortises remain X = 0.20 mm, Y = 0.20 mm and Z = 0.125 mm. These gaps mean all four interfaces are not guaranteed to touch at the same instant during assembly or when the clamp first sees load.

## Method

The V3 screen uses the recalculated V3 group wrench solutions, not the V2 |Y|=30.5 mm results. It enumerates all 15 non-empty contact subsets of the four tongue locations for every cheek wrench in the 90 inherited source cases (180 cheek groups total).

For each active set, it builds the 6×3N force/moment equilibrium matrix and solves it by minimum-norm least squares. The matrix rank and normalized wrench residual show whether that subset can support the particular force/moment combination. Where compatible, the screen reports each active tongue's reaction and nominal face-bearing demand.

A compatible two-tongue solution for one specific wrench does not imply that two tongues are generally sufficient or that the real interface will select that contact pair. It only means the point-support equations can balance that particular wrench in the idealized model.

## Results and interpretation

The JSON report gives the rank, compatibility count, residual and worst active-tongue demand by number of engaged tongues (one, two, three or four), and stores the critical high asymmetric retraction case. These V3 results supersede the V2 contact-sequence report for the shifted geometry.

The regenerated sweep contains **2,700 subset cases**. Its rank/compatibility summary is:

| Active tongues | Matrix rank | Wrench-compatible cases | Total cases |
|---:|---:|---:|---:|
| 1 | 3 | 0 | 720 |
| 2 | 5 | 360 | 1,080 |
| 3 | 6 | 720 | 720 |
| 4 | 6 | 180 | 180 |

The highest compatible partial-contact result occurs with two active tongues for one extension-heavy hypothetical wrench: approximately **5.704 kN** maximum reaction and **672.3 MPa** maximum nominal projected-face demand. The all-four-tongue baseline for the same complete source sweep reaches about **1.015 kN** and **169.9 MPa**. A three-tongue subset reaches at most about **1.686 kN** in the compatible cases. This is a mathematical concentration sensitivity; it is not a force capacity, a local finite-element stress, or evidence that the assembly will engage in that order.

The qualitative engineering concern remains: a clearance joint can engage only a subset first, and the first engaged tongues may temporarily carry a disproportionate part of the cheek wrench. The new report quantifies this for the V3 lever arms, but it must not be interpreted as a predicted real assembly sequence.

## Limitations

- The model uses isotropic point supports that can react tension and compression. Real mortise faces are directional and unilateral.
- No nonlinear contact, cap/cheek flexibility, friction, preload, selective shim thickness, backlash take-up or manufacturing metrology is included.
- Rank-deficient subsets may support special wrenches but are not robust to arbitrary directions.
- Loads remain hypothetical cable-reaction sensitivities; no physical material or capacity is verified.
- The contact sequence screen does not authorize loaded operation, vehicle lifting or manufacturing.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.py`
- V3 full-contact group input: `simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json`
- V3 geometry: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3.json`
