# Compact V2 — sharp tapered-root-flare geometric variation sensitivity V1

**Status:** geometry-derived analytical load-sharing sensitivity. Scale factors are illustrative only and do not represent selected manufacturing tolerances.

## Scope and method

For each of the 180 V3 cheek-group source wrenches, the study varies the four tongue section sizes independently through normalized geometric scale factors **0.95, 1.00 and 1.05**. The 3⁴ assignments produce **81 patterns per source group**, or **14,580 cases** in total.

Each tongue receives its own stiffness matrix. Root and body X/Y dimensions are scaled together while flare/tongue lengths are held fixed. The directional stiffness is recomputed from the sharp V1 tapered section using axial, Euler–Bernoulli bending and Timoshenko-style transverse shear compliance. The resulting support reactions are solved by a six-degree-of-freedom rigid-body equilibrium model. The nominal root-normal section proxy also uses that tongue's own scaled dimensions.

## Configuration classes

| Maximum/minimum geometric scale | Configurations | Maximum root-normal proxy | Maximum amplification vs equal geometry |
|---:|---:|---:|---:|
| 1.000000× | 540 | 218.444 MPa | 1.1662× |
| 1.050000× | 2,520 | 185.419 MPa | 1.0236× |
| 1.052632× | 2,520 | 215.764 MPa | 1.1955× |
| 1.105263× | 9,000 | 213.496 MPa | 1.2209× |

## Key results

- Maximum nominal root-normal proxy across the complete sweep: **218.444 MPa**.
- Maximum reaction magnitude: **1108.442 N**.
- Maximum matched-case amplification over the equal-geometry reference: **1.2209×**.
- Cases above 1.10× amplification: **6,552**.
- Cases above 1.20× amplification: **144**.
- Maximum force-equilibrium residual: 9.375e-13 N.
- Maximum moment-equilibrium residual: 4.982e-12 N·mm.
- Equal-geometry reconstruction error against saved V3 point-support reactions: 4.434e+01 N.

Worst absolute root-demand case is group 177 (`negative`), geometry scale tuple (0.95, 0.95, 0.95, 0.95); demand 218.444 MPa. The largest relative amplification is a separate group 86 (`positive`), tuple (0.95, 0.95, 0.95, 1.05), at 1.2209×.

## Interpretation and limitations

This analysis ties relative load redistribution to geometric section variation rather than arbitrary scalar spring factors. It remains a simplified sensitivity: each tongue's root/body X and Y dimensions change together, while independent X/Y tolerances, angular errors, local profile distortion, and variations in flare length are omitted. All four tongues are assumed simultaneously engaged. Mortise contacts are not unilateral and clearance take-up is not sequenced. The source V3 wrenches are held fixed, so the changed stiffness is not coupled back to the winch/rope/vehicle dynamics.

Poisson ratio 0.30 and shear correction 5/6 are assumptions. No actual Young's modulus, material allowable, notch concentration, fatigue life, FEA result or manufacturing tolerance is established. No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.py`
- Geometry source: `cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json`
- Load source: `simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json`


## Reference-model distinction

The equal-geometry baseline is the geometry-derived anisotropic beam model with all four tongue scales set to 1.0. Its individual support reactions are not expected to reproduce the older V3 equal-isotropic point-support split; the current report records a maximum per-tongue delta of 44.34 N. The source V3 six-component wrench is still balanced, and the separate force/moment residual checks remain near numerical precision. This distinction prevents the two different compliance assumptions from being conflated.
