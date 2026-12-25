# Rounded-root-flare V2 — profile and artifact integrity reassessment V1

**Current gate status: `ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED`**

The original rounded profile generator omitted the final point of each 90-degree corner arc. This changes the actual section profile and invalidates the prior interpretation of the V2 corner radii as a continuous rounded rectangle. The corrected generator must include both endpoints of every quarter-circle, then produce a newly saved scene, builder report and independent reopen validation referring to the same scene hash.

## Current source-to-scene gate

| Check | Result |
|---|---|
| builder source exists | PASS |
| validator source exists | PASS |
| rounded rectangle arc endpoints are included | PASS |
| scene exists | PASS |
| builder report exists | PASS |
| independent validation report exists | PASS |
| builder scene hash matches current scene | PASS |
| independent validation hash matches current scene | PASS |
| independent validation all checks passed | PASS |
| flare root overlap parameter recorded | PASS |

- Builder source SHA-256: `8143a0c2264922cf95d5c30b6483ce6de177c5991c8aa44104b1e1ea769c2522`
- Saved scene SHA-256: `65458fda2504df1d58c9ea716a089fe8457270915f46491cfbf400a57dd60347`
- Builder report scene SHA-256: `65458fda2504df1d58c9ea716a089fe8457270915f46491cfbf400a57dd60347`
- Independent validation scene SHA-256: `65458fda2504df1d58c9ea716a089fe8457270915f46491cfbf400a57dd60347`
- Root penetration parameter in current builder source: `0.25` mm
- Builder source newer than saved scene: `True`

## Decision

Do not treat the rounded-root-flare V2 scene/report as a currently validated rounded geometry. The source, saved scene and independent validation are missing, stale or inconsistent.

A previous green Boolean/manifold report cannot override this provenance gate. Any all-telescope or vehicle-envelope report made against a different scene hash is stale for the corrected profile and must be rerun. This reassessment itself does not prove strength, local stress, fatigue, physical contact, fastener/tool fit or manufacturing readiness.

## Evidence

- Reassessment: `simulation/experiments/mechanical-design/reassess_compact_v2_external_axial_key_rounded_root_flare_profile_integrity_v1.py`
- Report: `cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_profile_integrity_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_rounded_root_flare_profile_integrity_v1.py`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.py`
- Validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.py`
