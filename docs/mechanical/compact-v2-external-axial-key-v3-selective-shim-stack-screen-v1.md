# Compact V2 — V3 selective-shim and residual-backlash screen

**Status:** selective-fit sensitivity derived from the V3 combined tolerance model. No shim stock, inspection process or manufacturing schedule is selected.

## Method

The screen consumes `compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.json`, which includes independent position and size error. For each axis, it carries forward the worst-case gap interval:

`g_min = g_nominal − 2p − s` and `g_max = g_nominal + 2p + s`.

A hypothetical one-sided shim is selected by rounding down the measured gap's conservative lower bound to the next shim increment. A possible ±u measurement error gives a conservative bound of `g_max − 2u` for the largest-gap interface. The worst residual backlash bound is one shim increment plus `2u`.

The sweep spans four position bands, four feature-size bands, four shim increments and four measurement-uncertainty bands across X/Y/Z: **768 interface cases** grouped into **256 configurations**.

## Illustrative candidate

One model combination meets the internal 0.05 mm residual target without pre-shim interference:

- independent position tolerance: ±0.05 mm;
- independent full-size tolerance: ±0.01 mm;
- shim increment: 0.025 mm;
- measurement uncertainty: ±0.005 mm.

The resulting maximum safe stack sensitivity is 0.300 mm in X, 0.300 mm in Y and 0.225 mm in Z. The conservative residual bound is 0.035 mm on all three axes. **84 of 256** swept configurations satisfy both the no-interference test and the internal residual target.

This candidate is intentionally illustrative, not a manufacturing recommendation. The associated V3 worst-case Z gap still spans 0.015 to 0.235 mm, so selective fit-up would be essential to remove the geometric spread in this model.

## Limitations

The model does not select commercial shim stock, shim material, retention, preload or a measurement method. Shims are treated as rigid thickness increments; compression, embedment, creep, fretting, surface flatness and fatigue are omitted. Selective shimming can reduce geometric backlash but does not prove simultaneous tongue contact or equal load sharing under deformation. Any negative pre-shim minimum gap requires rework or rejection; no force-fit is credited.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_selective_shim_stack_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_v3_selective_shim_stack_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_v3_selective_shim_stack_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_v3_selective_shim_stack_v1.py`
- Input fit report: `simulation/results/compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.json`
