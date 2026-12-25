# Compact V2 — root-flare evidence and decision record V1

**Sharp-sided V1 evidence status:** `SHARP_V1_EVIDENCE_INCOMPLETE`  
**Rounded-corner V2 profile status:** `ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED`

This register keeps the two CAD concepts separate. Sharp V1 is a distinct geometry study and has its own builder/reopen checks, discrete collision screens and analytical load studies. Rounded V2 is admitted as a current rounded-profile concept only when its source, saved scene and independent validation hashes all pass its provenance gate.

## Sharp-sided V1 evidence

| Workstream | Current check |
|---|---|
| Sharp V1 builder report exists | PASS |
| Independent Blender reopen validation | PASS |
| Scene hash alignment across builder, reopen, telescope, vehicle and M6 audits | PASS |
| All-telescope envelope screen | PASS |
| Selected vehicle-proxy envelope screen | PASS |
| Anisotropic beam load sharing (180 groups) | PASS |
| Per-tongue geometry variation (14,580 cases) | PASS |
| Section/web trade-off (6 candidates) | FAIL |
| Partial contact subsets (2,700 cases) | FAIL |
| Rank tolerance robustness (3 SVD thresholds) | FAIL |

#### M6 service-access check

Four vertical access corridors for an assumed 5 mm AF hex key are clear of the saved clamp solids. The installed fastener head type, recess engagement and torque-tool swing remain unverified. See `compact-v2-external-axial-key-tapered-root-flare-m6-tool-access-v1.md`.

## Analytical load studies

- Anisotropic beam model groups: 180.
- Geometry variation cases: 1.2209135416345538 maximum amplification reported across the 14,580-case screen.
- Section/web candidates: n/a.
- Partial contact subsets: n/a; compatible n/a, incompatible n/a.
- Rank tolerance status: None.

### Independent X/Y section sweep

The root width and thickness are varied independently in nine candidates, with all 180 source load groups re-solved for each. This separates their effects on directional section stiffness from the X-station ligament width. See `compact-v2-external-axial-key-tapered-root-flare-xy-tradeoff-v1.md`.

## Rounded-corner V2 gate

Rounded V2 status is **`ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED`**. It is not merged into the Sharp V1 evidence above. If the provenance gate is not green, its earlier Boolean or envelope reports must not be treated as evidence for the corrected arc profile.

## Engineering boundaries

- The sharp V1 is a separate geometric/analytical study concept, not a released replacement for the V3 baseline.
- The load-sharing models are analytical sensitivities, not FEA, local contact mechanics or material capacity verification.
- AABB and exact Boolean collision screens cover saved CAD proxies and discrete frames; no continuous motion, dynamic yaw or loaded deflection is certified.
- No physical M6 fastener/tool qualification, material allowable, structural release, loaded motion, vehicle lifting or manufacturing release is authorized.
- The rounded V2 concept remains separately gated by its own current source/scene/independent-validation provenance status.

## Evidence register

- Aggregator: `simulation/experiments/mechanical-design/assemble_compact_v2_external_axial_key_root_flare_decision_record_v1.py`
- JSON record: `cad/reports/robot/compact_v2_external_axial_key_root_flare_decision_record_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_root_flare_decision_record_v1.py`
