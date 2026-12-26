# Compact V2 — cheek/cap tongue contact-sequence screen (V1)

**Status:** support-set rank and load-concentration sensitivity only. This is not a prediction of the assembly contact sequence or a structural capacity check.

## Why contact sequence matters

Each side cheek has four tongues engaging blind cap mortises. The nominal one-sided clearances are 0.20 mm in X, 0.20 mm in Y and 0.125 mm in Z. Even when the nominal geometry is symmetric, tolerance, flatness, cap/cheek compliance and clamping can cause only some tongues to touch first.

The full four-tongue model assumes simultaneous engagement and equal stiffness. This new study removes one or more tongues from the active contact set and checks whether the remaining points can equilibrate the same six-component force/moment wrench.

## Model

For each source cheek wrench and each non-empty subset of the four tongue locations, the script builds the equilibrium matrix:

`Σfᵢ = F` and `Σ(rᵢ × fᵢ) = M`

The 6 × 3N system is solved by minimum-norm least squares. Its rank measures the number of independently supported wrench directions; the residual shows whether that particular source wrench can be equilibrated by the subset. The active tongue reactions are then converted into the same nominal X/Y/Z face-bearing demands used in the full-contact screen.

All 15 non-empty subsets are evaluated for 180 side-group wrenches (90 source cases × two cheeks), giving 2,700 subset rows.

## Results by number of engaged tongues

| Engaged tongues | Equilibrium rank | Compatible wrench rows | Incompatible rows | Maximum reaction among compatible rows |
|---:|---:|---:|---:|---:|
| 1 | 3 | 0 / 720 | 720 | — |
| 2 | 5 | 360 / 1,080 | 720 | 5.824 kN |
| 3 | 6 | 720 / 720 | 0 | 1.818 kN |
| 4 | 6 | 180 / 180 | 0 | 1.173 kN |

A single point cannot transmit any general moment. Two points lose one rotational degree of freedom (rank 5) and can support only wrenches that happen to satisfy the remaining compatibility condition. Three non-collinear points and the full four-point rectangle have rank 6 in this idealized model.

## Critical asymmetric retraction example

For the inherited high sensitivity case (250 N/strand, reaction factor 6, one-side-heavy retraction), the negative-side cheek is the loaded side. Under the full four-tongue assumption, its largest individual reaction is about 1.173 kN with maximum nominal face-bearing pressure 169.88 MPa.

If only the two tongues at X = 118 mm (one top, one bottom; subset 1–3) are engaged, that same specific wrench is still mathematically compatible with a rank-5 support set. The predicted reactions increase to:

- maximum tongue resultant: **5.824 kN**;
- maximum nominal face-bearing pressure: **672.32 MPa**;
- required nominal face strength at a comparison factor of 2: **1,344.64 MPa**.

The two tongues at X = 124 mm (subset 2–4) are also compatible for this case, but still produce about 4.869 kN maximum tongue resultant and about 540.81 MPa maximum nominal face pressure. These are severe concentration results under the subset model, not predicted operating stresses.

With three active tongues, the same source case remains fully supported but the worst subset produces about 1.818 kN on one tongue and about 329.89 MPa nominal face bearing. The full four-tongue result is substantially lower.

## Engineering implication

The current nominal mortise clearance does not guarantee that all four tongues engage together. If two tongues touch first, a subset may either be unable to equilibrate the applied wrench in this support idealization or may carry a highly concentrated compatible wrench. The cap/cheek assembly therefore needs a controlled contact strategy rather than assuming equal four-way engagement.

Possible design actions to investigate next include:

- tightening and measuring the four mortise/tongue position and height stack so the contact sequence is controlled;
- adding defined shims or selective-fit features to establish simultaneous engagement;
- increasing tongue bearing area and mortise wall thickness where the package allows;
- adding a compliant equalizing feature only if its stiffness and travel can be specified and verified.

No one of these options is selected in this study.

## Limitations

- Every subset is a hypothetical active-contact state, not a simulation of a real assembly sequence.
- The point supports are isotropic and allow tension/compression reactions. Real mortise faces have directional stiffness and unilateral contact.
- The model does not include preload, friction, face flatness, backlash, elastic cap/cheek deformation or nonlinear contact.
- A rank-deficient subset can still balance a special wrench; it is not robust to arbitrary force/moment directions.
- Cable loads, block reaction factors and source group wrenches remain hypothetical sensitivities.
- Nominal face-bearing demand is not a capacity check; no physical material, allowable, fatigue or design code is selected.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tongue_contact_sequence_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_tongue_contact_sequence_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_tongue_contact_sequence_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_tongue_contact_sequence_v1.py`
- Full-contact baseline: `simulation/results/compact_v2_external_axial_key_cheek_cap_tongue_group_v1.json`

This screen identifies the need for controlled contact engagement; it does not authorize loaded use of the current cap interlock.
