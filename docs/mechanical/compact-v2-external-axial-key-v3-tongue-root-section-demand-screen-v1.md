# Compact V2 — V3 cheek/cap tongue-root section-demand screen

**Status:** nominal rectangular-section demand proxy built from the V3 equal-isotropic point-support reactions. It is not a stress analysis, material capacity check or structural release.

## Scope and section proxy

This study maps the V3 four-tongue and partial-contact reaction sensitivities into a nominal tongue-root section estimate. It reads the V3 cheek/cap group report and recomputes all 15 non-empty engagement subsets for each of the 180 cheek-group wrenches: **2,700 cases** in total.

The assumed root section is the tongue's nominal 4 × 2 mm footprint, giving area 8 mm² and rectangular section moduli:

- `Sx = 4 × 2² / 6 = 2.667 mm³`;
- `Sy = 2 × 4² / 6 = 5.333 mm³`.

The assumed root plane is |Z| = 8.0 mm and the tongue centroid is |Z| = 9.225 mm, giving a 1.225 mm lever. This is a simple section idealization, not a verified effective load path into the cheek or beam.

## Calculation method

For each point-support reaction `(Fx, Fy, Fz)`, the screen calculates:

- axial normal demand `|Fz| / A`;
- bending normal demand from `Fy × L` and `Fx × L` divided by the corresponding rectangular section moduli;
- a conservative corner normal proxy by adding the absolute axial and bending contributions;
- average transverse shear proxy `sqrt(Fx² + Fy²) / A`.

The report also back-calculates required normal-strength figures for illustrative multipliers 1.5, 2 and 3. These are screening demands only, not material allowables.

## Results

Of the 2,700 subset cases, 1,260 are wrench-compatible under the idealized point-support equations. Full engagement accounts for 180 compatible cases; all 720 three-tongue subsets are compatible in this model; 360 of 1,080 two-tongue cases are compatible; none of the one-tongue cases are compatible.

| Engaged tongues | Compatible cases | Maximum root normal proxy | Maximum average shear proxy |
|---:|---:|---:|---:|
| 1 | 0 / 720 | — | — |
| 2 | 360 / 1,080 | 1,519.5 MPa | 237.3 MPa |
| 3 | 720 / 720 | 702.5 MPa | 210.3 MPa |
| 4 | 180 / 180 | 444.5 MPa | 126.8 MPa |

The worst full-contact result is approximately **444.5 MPa** nominal corner normal proxy at a tongue carrying about **1.015 kN**. The worst compatible partial-contact result is approximately **1,519.5 MPa** at a tongue carrying about **5.704 kN**. For that partial-contact point-support case, the factor-2 back-calculated normal-strength demand is about **3,038.9 MPa**.

The large partial-contact escalation is a warning about load concentration sensitivity, not a prediction that the physical assembly will generate these exact stresses. The solution is based on minimum-norm equilibrium with equal isotropic point supports and idealized active sets; real mortise contacts are unilateral and direction-dependent, and actual gaps, contact order, stiffness and local deformation are unknown.

## Important limitations

- The 4 × 2 mm rectangle is the nominal tongue footprint, not a measured, filleted or qualified root section.
- No fillet radius, notch concentration, surface finish, grain direction, weld, machining damage or fatigue effect is included.
- Point supports may react in tension or compression. The model does not enforce real one-sided contact or contact-pressure distributions.
- The stress proxy adds absolute axial and bending contributions at a rectangular corner; it is not a beam/solid FEA solution and does not calculate a local peak stress.
- The calculation does not verify the 0.5 mm inboard cheek-to-beam ligament or the actual effective section continuity.
- No physical material grade, yield strength, ultimate strength, fatigue allowable or design code is selected.

The result justifies keeping the tongue/cheek interlock in study status until the load path, material, root fillet and physical contact are resolved. It does not authorize loaded operation, vehicle lifting or manufacturing.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.py`
- V3 tongue group source: `simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json`
- V3 partial-contact source: `simulation/results/compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.json`
