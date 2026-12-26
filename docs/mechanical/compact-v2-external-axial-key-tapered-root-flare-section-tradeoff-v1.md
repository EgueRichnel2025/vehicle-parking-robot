# Sharp tapered-root-flare V1 — section and cap-web trade-off

**Status:** `ANALYTICAL_SECTION_SIZE_STIFFNESS_AND_CAP_WEB_TRADEOFF_ONLY`

## Scope

This screen scales the sharp V1 flare root footprint in X and Y together while keeping the tongue body dimensions and flare Z bounds fixed. Six normalized root-size candidates (0.85, 0.90, 0.95, 1.00, 1.05 and 1.10) are evaluated against the same 180 V3 cheek-group source wrenches. Each candidate recomputes the beam stiffness and load distribution; the nominal 5 × 3 mm root footprint is the 1.00 reference.

## Results

- Six candidates were evaluated; all six leave a positive geometric X-station web under the assumed 0.20 mm clearance on each side of the mortise relief.
- The nominal residual web is 0.60 mm. Across the candidate set, positive web ranges from 0.10 to 1.35 mm.
- The nominal root normal-stress proxy is 187.52 MPa; the candidate range is 143.87–293.54 MPa.
- All 180 source-wrench solutions close force and moment equilibrium within the numerical thresholds encoded by the tests.

## Limits

The 0.20 mm side-clearance value is an assumption, not a drawing tolerance. A positive web is only a geometric observation; no minimum cap-web strength or manufacturing criterion has been defined. The model assumes four simultaneously engaged tongues, fixed V3 source wrenches and an idealized beam compliance model. It is not FEA, fatigue analysis, a material allowable or a structural release.

## Reproducibility

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.py`
- Results: `simulation/results/compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.json` and `.csv`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.py`
