# Sharp tapered-root-flare V1 — partial-contact rank tolerance

**Status:** `PARTIAL_CONTACT_RANK_AND_COMPATIBILITY_CLASSIFICATION_ROBUST`

## Scope

This study repeats the 2,700 non-empty four-tongue contact-subset stiffness systems at three relative singular-value rank thresholds: 1e-12, 1e-10 and 1e-8. It checks both numerical rank and wrench-compatibility labels against the partial-contact screen, using the same 180 source-wrench groups and the same compatibility residual threshold.

## Results

- All 2,700 subsets were re-evaluated at each of the three rank thresholds.
- Rank classifications were invariant across the three thresholds.
- Wrench-compatibility classifications were invariant across the three thresholds.
- At the default 1e-10 threshold, the result reproduces the partial-contact screen's 1,260 compatible and 1,440 incompatible subsets.

## Limits

This establishes numerical classification stability for the stated matrix model only. It does not validate unilateral physical contact, clearance take-up, friction, preload, cap/cheek flexibility, contact sequence or structural capacity. It is not FEA and does not authorize loaded motion or manufacture.

## Reproducibility

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.py`
- Results: `simulation/results/compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.json` and `.csv`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.py`
