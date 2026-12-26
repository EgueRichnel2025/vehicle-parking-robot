## Root-flare evidence and decision register

- Decision note: `docs/mechanical/compact-v2-external-axial-key-root-flare-decision-record-v1.md`
- Aggregator/report: `assemble_compact_v2_external_axial_key_root_flare_decision_record_v1.py` / `cad/reports/robot/compact_v2_external_axial_key_root_flare_decision_record_v1.json`
- Tests: `test_compact_v2_external_axial_key_root_flare_decision_record_v1.py`

# Compact V2 — V3 external axial-key evidence index

This page collects the V3 cheek/cap interlock geometry, verification artefacts and follow-on sensitivity studies. All V3 items remain study-only: no structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Geometry and CAD verification

| Purpose | Main artefact | Report / evidence |
|---|---|---|
| V3 base interlock geometry | `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_interlock_study_v3_base.py` | `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json` |
| V3 independent base reopen validation | `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_interlock_study_v3_base.py` | `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base_validation.json` |
| V3 thickened cap and Ø12 headwell | `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_interlock_study_v3.py` | `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3.json` |
| V3 independent scene validation | `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_interlock_study_v3.py` | `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_validation.json` |
| V3 selected vehicle proxy envelope | `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_cap_vehicle_envelope_v3.py` | `cad/reports/robot/compact_v2_external_axial_key_cap_vehicle_envelope_v3.json` |
| Exact mortise/headwell cutter separation | `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.py` | `cad/reports/robot/compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.json` |
| Exact Boolean land sensitivity | `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_land_tolerance_v1.py` | `simulation/results/compact_v2_external_axial_key_v3_land_tolerance_v1.json` and `.csv` |

## Separate tapered-root-flare CAD concept

Rounded-root V2 source/scene provenance gate: `compact-v2-external-axial-key-rounded-root-flare-profile-integrity-v1.md` (current gate: `ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED`).


- Geometry sizing: `compact-v2-external-axial-key-v3-tapered-root-flare-sizing-screen-v1.md`
- CAD concept: `compact-v2-external-axial-key-tapered-root-flare-cad-study-v1.md`
- Builder: `build_compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.py`
- Independent reopen validator: `validate_compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend`
- Builder report: `cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json`
- Reopen validation: `cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1_validation.json`
- Render: `assets/renders/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1/tapered_root_flare.png`

Rounded-corner successor concept V2:

- Design note: `compact-v2-external-axial-key-rounded-root-flare-cad-study-v2.md`
- Builder: `build_compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.py`
- Independent reopen validator: `validate_compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend`
- Builder report: `cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.json`
- Reopen validation: `cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2_validation.json`
- Render: `assets/renders/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2/rounded_root_flare.png`
- All-telescope screen: `audit_compact_v2_external_axial_key_rounded_root_flare_all_telescope_envelope_v1.py`
- All-telescope report: `cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_all_telescope_envelope_v1.json`
- All-telescope tests: `test_compact_v2_external_axial_key_rounded_root_flare_all_telescope_envelope_v1.py`
- All-telescope note: `compact-v2-external-axial-key-rounded-root-flare-all-telescope-envelope-v1.md`
- Vehicle proxy audit: `audit_compact_v2_external_axial_key_rounded_root_flare_vehicle_envelope_v1.py`
- Vehicle proxy report: `cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_vehicle_envelope_v1.json`
- Vehicle proxy tests: `test_compact_v2_external_axial_key_rounded_root_flare_vehicle_envelope_v1.py`
- Vehicle proxy note: `compact-v2-external-axial-key-rounded-root-flare-vehicle-envelope-v1.md`

## Sharp-sided tapered-root-flare M6 tool-access corridor

- Serviceability note: `compact-v2-external-axial-key-tapered-root-flare-m6-tool-access-v1.md`
- Audit/report: `audit_compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.py` / `compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.json`
- Tests: `test_compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.py`
- Four vertical 5 mm AF assumed-key corridors; actual head style, key engagement and torque-tool swing remain unverified.

## Sharp-sided tapered-root-flare all-telescope and vehicle envelope

- Telescope note: `compact-v2-external-axial-key-tapered-root-flare-all-telescope-envelope-v1.md`
- Telescope audit/report: `audit_compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.py` and `compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.json`
- Telescope tests: `test_compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.py`
- Vehicle note: `compact-v2-external-axial-key-tapered-root-flare-vehicle-envelope-v1.md`
- Vehicle audit/report: `audit_compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.py` and `compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.json`
- Vehicle tests: `test_compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.py`

## Sharp-sided tapered-root-flare all-frame envelope extension

- Design note: `compact-v2-external-axial-key-tapered-root-flare-all-frame-envelope-v2.md`
- Audit: `audit_compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.py`
- Report: `compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.json`
- Tests: `test_compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.py`
- Every integer frame from 1 to 241 is checked: 61,696 pairs, 377 exact Boolean tests, zero exact collisions. Sub-frame continuous detection remains out of scope.

## Sharp-sided tapered-root-flare sampled yaw envelope

- Design note: `compact-v2-external-axial-key-tapered-root-flare-yaw-envelope-v1.md`
- Audit: `audit_compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.py`
- Report: `compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.json`
- Tests: `test_compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.py`
- Sixteen clamp/fastener components are screened against fourteen selected vehicle proxies at 91 yaw offsets. The 0–90° offset is an exploratory scenario, not a defined operating range.

## Sharp-sided tapered-root-flare geometric size variation

- Design note: `compact-v2-external-axial-key-tapered-root-flare-geometry-variation-v1.md`
- Screen: `screen_compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.py`
- JSON/CSV: `compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.json` and `.csv`
- Tests: `test_compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.py`
- 14,580 geometry-derived per-tongue load-sharing combinations; tolerance factors are illustrative, not production values.

## Sharp-sided tapered-root-flare anisotropic beam sensitivity

- Design note: `compact-v2-external-axial-key-tapered-root-flare-anisotropic-load-share-v1.md`
- Screen: `screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py`
- JSON: `compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.json`
- CSV: `compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.csv`
- Tests: `test_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py`
- This model is tied to the sharp-sided CAD concept V1, not the currently gated rounded-root V2 profile.

## Sharp-sided tapered-root-flare analytical follow-on screens

- Section/web trade-off: `compact-v2-external-axial-key-tapered-root-flare-section-tradeoff-v1.md` — six root-size candidates.
- Independent X/Y trade-off: `compact-v2-external-axial-key-tapered-root-flare-xy-tradeoff-v1.md` — nine whole-design candidates.
- Partial-contact subset screen: `compact-v2-external-axial-key-tapered-root-flare-partial-contact-v1.md` — 2,700 non-empty subsets from 180 wrench groups.
- Rank tolerance robustness: `compact-v2-external-axial-key-tapered-root-flare-rank-tolerance-v1.md` — three SVD thresholds.

## Tongue reactions, contact and root-section demand

| Purpose | Screen | Result |
|---|---|---|
| Four-tongue V3 elastic group reactions | `screen_compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.py` | `compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json` and `.csv` |
| Partial contact subsets and equilibrium rank | `screen_compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.py` | `compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.json` and `.csv` |
| Nominal root-section stress proxy | `screen_compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.py` | `compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.json` and `.csv` |
| Four-tongue relative stiffness imbalance | `screen_compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.py` | `compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.json` and `.csv` |

Full documentation:

- `compact-v2-external-axial-key-v3-tongue-group-demand-v1.md`
- `compact-v2-external-axial-key-v3-tongue-contact-sequence-screen-v1.md`
- `compact-v2-external-axial-key-v3-tongue-root-section-demand-screen-v1.md`
- `compact-v2-external-axial-key-v3-tongue-stiffness-imbalance-screen-v1.md`

## Fit tolerance, shimming and M6 tool-access sensitivity

| Purpose | Screen | Result |
|---|---|---|
| V3 location + size tolerance | `screen_compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.py` | `compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.json` and `.csv` |
| V3 selective shim stack | `screen_compact_v2_external_axial_key_v3_selective_shim_stack_v1.py` | `compact_v2_external_axial_key_v3_selective_shim_stack_v1.json` and `.csv` |
| M6 axial tubular-tool envelope | `screen_compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.py` | `compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.json` and `.csv` |

Full documentation:

- `compact-v2-external-axial-key-v3-tongue-fit-tolerance-screen-v1.md`
- `compact-v2-external-axial-key-v3-selective-shim-stack-screen-v1.md`
- `compact-v2-external-axial-key-v3-m6-axial-tool-access-screen-v1.md`

## Tests

The V3-specific test modules are named:

- `test_compact_v2_external_axial_key_cap_interlock_study_v3.py`
- `test_compact_v2_external_axial_key_cap_vehicle_envelope_v3.py`
- `test_compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.py`
- `test_compact_v2_external_axial_key_v3_land_tolerance_v1.py`
- `test_compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.py`
- `test_compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.py`
- `test_compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.py`
- `test_compact_v2_external_axial_key_v3_selective_shim_stack_v1.py`
- `test_compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.py`
- `test_compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.py`
- `test_compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.py`
- `test_compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.py`
- `test_compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.py`

Run the axial-key family with:

```bash
python3 -m pytest -q tests/test_compact_v2_external_axial_key*.py tests/test_compact_v2_external_root_axial_key*.py
```

Run the full repository suite with:

```bash
python3 -m pytest -q
```

Latest verification on this branch: **1,289 passed** in the full repository suite. The axial-key family accounts for **194 passed**. The V3 sensitivity scripts, tapered-flare builder and independent reopen validator pass Python bytecode compilation.

## Interpretation boundary

The CAD checks establish only the geometric properties explicitly reported (discrete telescope clearances, selected proxy envelopes, topology, and exact Boolean intersections). The load screens use hypothetical source cases and idealized point supports. Fit and shim studies use synthetic tolerances and idealized rigid shim thicknesses. The M6 access study uses two unresolved head envelopes and a hypothetical tubular tool. None of these checks establishes actual fastener fit, real contact order, material capacity, fatigue life, manufacturing capability or safe lifting.

The current V3 summary and open items are in `compact-v2-external-axial-key-cap-interlock-study-v3.md`.
