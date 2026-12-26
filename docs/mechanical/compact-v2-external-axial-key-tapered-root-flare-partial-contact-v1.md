# Sharp tapered-root-flare V1 — partial-contact subset screen

**Status:** `PARTIAL_CONTACT_WRENCH_COMPATIBILITY_SCREEN_ONLY`

## Scope and method

For each of the 180 V3 cheek-group source wrenches, the screen enumerates every non-empty subset of the four sharp V1 tongues: 15 subsets per group and 2,700 subset cases in total. It assembles an idealized geometry-derived anisotropic translational-spring stiffness matrix and solves the six-component equilibrium system by least squares. A subset is called wrench-compatible only when the residual is no greater than `max(1e-6 N, 1e-9 × wrench norm)`.

## Results

- 2,700 contact subsets were screened.
- 1,260 subsets were compatible with the source wrench under the numerical criterion; 1,440 were incompatible.
- The largest compatible reaction resultant is 5,703.70 N.
- The largest compatible nominal root normal-stress proxy is 728.73 MPa.
- The compatible cases meet the reported force and moment residual checks.

## Limits

This is not a unilateral contact solver and does not resolve initial gaps, preload, friction, contact opening/closure or actual sequential engagement. The cap and cheeks are rigid, rotational support stiffness is omitted, and the source V3 wrench remains fixed. Nominal section demand is not a local peak stress or material-capacity prediction. The high reaction/stress figures are indicators of sensitivity to assumed support subsets, not validated physical loads.

## Reproducibility

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.py`
- Results: `simulation/results/compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.json` and `.csv`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.py`
