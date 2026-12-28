# Compact V2 — Mecanum shear-key root-fillet radius sweep V1

**Status:** geometry-envelope comparison only. Three candidates were built and independently reopened; the R0.50 mm candidate was rejected by the mating-face support screen. No strength or manufacturing release is established.

## Purpose and controlled variables

The independently validated V1 positive shear-key scene is the common source. The radius study builds each variant separately from that source, so no radius inherits edits from another candidate. The 5.0 × 3.0 mm key section, 1.0 mm key projection, 5.3 × 3.3 mm main mortise, 1.2 mm main-mortise depth and 0.15 mm nominal main-mortise side clearance are held constant.

Only two linked dimensions change with radius `R`:

```text
root fillet radius                = R
entry relief radial length        = 5.0 + 2 × (0.15 + R) mm
entry relief tangential width     = 3.0 + 2 × (0.15 + R) mm
entry relief depth                = R
```

The shallow entry relief is a clearance envelope for the enlarged root transition. It is not counted as a bearing surface. The original main mortise remains below it.

## Results

| Root radius | Entry relief (radial × tangential) | Mean added monoblock volume per interface | Min. counterbore edge gap | Min. outer radial ligament | Min. inner radial ligament | Geometry screen |
|---:|---:|---:|---:|---:|---:|---|
| 0.15 mm | 5.6 × 3.6 mm | 0.7737 mm³ | 2.7018 mm | 5.3713 mm | 12.5713 mm | Passed |
| 0.25 mm | 5.8 × 3.8 mm | 2.1739 mm³ | 2.6018 mm | 5.2330 mm | 12.4330 mm | Passed (V2 baseline) |
| 0.35 mm | 6.0 × 4.0 mm | 4.3095 mm³ | 2.5018 mm | 5.0944 mm | 12.2944 mm | Passed |
| 0.50 mm | 6.3 × 4.3 mm | — | — | — | — | Rejected: entry-relief ring crosses an opening |

For the three saved variants, all 16 monoblocks and 16 side plates remain closed, single-component meshes. The enlarged entry-relief ring had 360/360 face-support samples pass per interface. The counterbore gap and radial ligaments clear the study's geometric screening thresholds.

The R0.50 mm design does not pass the actual side-plate mating-face support test: at the first tested interface (`Front / front_left / LEFT`, site 1), the enlarged relief footprint crosses a face opening. No `.blend` candidate or build report was saved for that rejected radius. The test is not waived based on a favourable counterbore or ligament estimate.

## Independent reopen validation

R0.15 and R0.35 each pass an independent scene reopen in Blender 5.2.6. Each validation checks:

- 144 root-fillet flank rays;
- 144 preserved tongue-tip projection rays;
- 144 main-mortise floor rays;
- 144 shallow entry-relief floor rays;
- preservation of all 144 fastener envelopes and 144 captive-nut envelopes;
- closed single-component topology for all 16 monoblocks and 16 side plates.

The R0.25 baseline was independently validated in the previous V2 task. These checks validate the saved nominal geometry, not stress or fit under manufacturing tolerances.

## Interpretation

Increasing the radius from 0.15 to 0.35 mm increases the nominal geometric volume added by the bevel and consumes some clearance and radial ligament margin. This does not quantify stress-concentration reduction or prove that the larger radius is mechanically better. The R0.50 mm variant is not acceptable in the present interface layout because the matching relief is not fully supported by the mating face.

No radius is selected as the final design from this screen. R0.15, R0.25 and R0.35 remain geometry candidates for a subsequent material-specific, tolerance-aware local contact/stress analysis. The radius values are analyst-selected exploration points, not standard or manufacturing specifications.

## Explicit exclusions

- No material, temper, certified yield strength or bearing allowable is assigned.
- No actual Mecanum drive torque ceiling, transient torque envelope or measured load path is used.
- No key load-sharing distribution, local contact pressure, root stress concentration factor, notch fatigue or fretting life is calculated.
- No mesh-converged FEA, contact analysis, tolerance stack, prototype measurement or physical test is included.
- No structural release, manufacturing release or loaded-operation authorization is provided.

## Reproduction and artefacts

- Sweep builder: `simulation/experiments/mechanical-design/sweep_compact_v2_mecanum_shear_key_root_fillet_radius_variants.py`
- Sweep report: `simulation/results/compact_v2_mecanum_shear_key_root_fillet_radius_sweep_v1.json`
- Generic independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_shear_key_root_fillet_radius_variant.py`
- R0.15 scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_r015.blend`
- R0.35 scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_r035.blend`
- Tests: `tests/test_mecanum_shear_key_root_fillet_radius_sweep_v1.py`

```bash
/snap/bin/blender -b --python simulation/experiments/mechanical-design/sweep_compact_v2_mecanum_shear_key_root_fillet_radius_variants.py
/snap/bin/blender -b --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_shear_key_root_fillet_radius_variant.py -- --radius-mm 0.15 --variant-id r015 --scene <r015-scene> --build-report <r015-report> --output <r015-validation>
/snap/bin/blender -b --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_shear_key_root_fillet_radius_variant.py -- --radius-mm 0.35 --variant-id r035 --scene <r035-scene> --build-report <r035-report> --output <r035-validation>
python3 -m pytest -q tests/test_mecanum_shear_key_root_fillet_radius_sweep_v1.py
```


## Fine face-support boundary refinement (27 December 2026)

The original 0.5 mm support screen was refined in two read-only audits. The first used a maximum 0.25 mm pitch and found `R0.40 mm` as the largest passing radius and `R0.41 mm` as the next failing radius. A second pass increased the spatial sampling pitch to at most 0.10 mm and tested `R0.400` through `R0.410 mm` in 0.001 mm increments. It found `R0.401 mm` passing all 144 sites and `R0.402 mm` failing at 16 sites (one missing ring point per interface), with the first failure at `Front / front_left / LEFT`, site 3. The refined report and limits are in `docs/mechanical/compact-v2-mecanum-shear-key-root-fillet-face-support-boundary-refinement-v1.md`.

This is a sampled geometric boundary only. The very small gap between the last passing and first failing radius must not be used as a manufacturing tolerance or as a selected design radius. The existing R0.15/R0.25/R0.35 variants remain independent geometry candidates; no final radius is selected without material, process, tolerance, load, local contact/stress analysis and suitable testing.
