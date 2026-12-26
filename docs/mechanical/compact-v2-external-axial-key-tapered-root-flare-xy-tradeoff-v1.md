# Sharp tapered-root-flare V1 — independent X/Y section trade-off

**Status:** `INDEPENDENT_ROOT_XY_SECTION_STIFFNESS_AND_WEB_SENSITIVITY_ONLY`

## Scope

The flare root X width and Y thickness are varied independently at normalized factors 0.90, 1.00 and 1.10, producing nine whole-design candidates. The body section and flare Z bounds remain fixed. Every candidate recomputes the geometry-derived anisotropic beam stiffness and resolves all 180 V3 cheek-group source wrenches. The mortise relief assumes 0.20 mm side clearance on each side.

## Results

- Nine candidates were evaluated; all nine have positive residual X-station web under the assumed relief geometry.
- The residual X web ranges from 0.10 to 1.10 mm.
- The nominal stress proxy is 187.52 MPa; the candidate range is 143.87–250.87 MPa.
- Force and moment equilibrium are checked for all 180 group solutions per candidate.

## Limits

Positive residual web is not a strength allowable. The side clearance is an assumption, not a tolerance. These are whole-design X/Y variations; per-tongue mismatch is handled by the separate geometry-variation study. The analysis assumes four simultaneously engaged tongues and fixed V3 source wrenches. No contact nonlinearity, local stress concentration, fatigue, material capacity or FEA is included.

## Reproducibility

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.py`
- Results: `simulation/results/compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.json` and `.csv`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.py`
