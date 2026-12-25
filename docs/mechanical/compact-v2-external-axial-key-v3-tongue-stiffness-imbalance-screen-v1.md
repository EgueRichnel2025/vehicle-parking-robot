# Compact V2 — V3 four-tongue relative-stiffness load-sharing screen

**Status:** linear isotropic point-spring sensitivity for four simultaneously engaged tongues. Stiffness factors are hypothetical; actual contact stiffness and simultaneous engagement are not verified.

## Why this screen was added

The earlier V3 full-contact group analysis assumes all four tongue supports have equal stiffness. Manufacturing variation, local geometry, contact finish and cap/cheek flexibility can make one tongue stiffer or softer than the others. This screen quantifies the effect of relative stiffness variation while holding the four-tongue engagement set fixed.

## Method

For each of the 180 V3 cheek-group source wrenches, the screen exhausts all `3⁴ = 81` assignments of normalized stiffness factors `{0.5, 1.0, 2.0}` to the four tongues, producing **14,580 cases**.

Each tongue is represented as a three-dimensional isotropic linear point spring. A six-degree-of-freedom rigid-body translation/rotation is solved from the assembled 6×6 stiffness matrix, then each tongue reaction is recovered from its support displacement. The stress output uses the same nominal 4 × 2 mm tongue-root rectangular-section proxy as the companion root-section screen.

The all-equal stiffness case is recomputed independently for every source wrench. Its results reproduce the earlier V3 equal-stiffness group reactions exactly (zero reported maximum root-demand difference).

## Results

| Maximum-to-minimum stiffness ratio | Configurations | Maximum root normal proxy | Mean amplification vs equal stiffness | Maximum amplification |
|---:|---:|---:|---:|---:|
| 1:1 | 540 | 444.5 MPa | 1.000× | 1.000× |
| 2:1 | 5,040 | 550.5 MPa | 1.147× | 1.319× |
| 4:1 | 9,000 | 653.6 MPa | 1.282× | 1.580× |

Across the full sweep, the maximum root-normal proxy rises to **653.6 MPa**, 1.47× the equal-stiffness reference for that same source wrench. The largest relative amplification is **1.58×** in a different source wrench: 98.4 MPa versus 62.3 MPa. A total of 5,976 cases exceed 1.25× the corresponding equal-stiffness result; 144 exceed 1.5×; none exceed 2×.

Force and moment equilibrium remain closed to numerical precision (maximum force residual about 2.1×10⁻¹² N and moment residual about 7.7×10⁻¹² N·mm).

## Interpretation and limitations

The results show that unequal support stiffness can materially redistribute load even when all four tongues are assumed engaged. They do not establish the actual stiffness spread of the physical joint or predict the load sharing of a real contact interface.

- All four tongues are assumed to be simultaneously engaged; sequential contact and clearance take-up are not included.
- Each tongue uses one isotropic scalar stiffness factor, identical across X/Y/Z. Real mortise contact is anisotropic, unilateral and nonlinear.
- Factors 0.5, 1 and 2 are normalized hypothetical values, not measured stiffnesses.
- The cap and cheeks are rigid bodies in the load-sharing model; local deformation is not solved.
- The root stress remains a nominal rectangular-section proxy, not FEA or a notch stress.
- No material capacity, fatigue life, preload or safe operating envelope is established.

This sensitivity complements, but does not replace, the partial-engagement screen. A robust design still needs controlled fit-up and a validated physical contact/load path.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.py`
- Baseline group reactions: `simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json`
- Root-section proxy: `simulation/results/compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.json`
