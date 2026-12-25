# Compact V2 — V3 cheek/cap tongue fit-tolerance screen

**Status:** combined location/size tolerance sensitivity for the shifted V3 tongue/mortise geometry. No manufacturing tolerance or fit process is released.

## V3 source geometry

This screen reads the V3 base-builder report directly. It does not reuse the older V1/V2 report as its geometry source. The eight tongue/mortise pairs remain centred at |Y| = 29.5 mm, with tongue size 4.0 × 2.0 × 2.55 mm and mortise size 4.4 × 2.4 × 2.8 mm.

The nominal one-sided gaps are 0.200 mm in X, 0.200 mm in Y and 0.125 mm in Z.

## Worst-case model

For independent per-feature centre-position tolerance ±p and independent full-size tolerance ±s on both tongue and mortise, the one-sided gap bounds are:

- minimum gap: `g_min = g_nominal − 2p − s`;
- maximum gap: `g_max = g_nominal + 2p + s`;
- worst-case spread between interfaces: `4p + 2s`.

The parameter sweep covers seven position bands and six size bands across all three axes (**126 rows**). The 0.05 and 0.10 mm gap-spread targets are internal comparison bands only.

## Results

For a hypothetical ±0.01 mm position tolerance and ±0.01 mm size tolerance on each feature, the worst-case gaps are:

| Axis | Minimum one-sided gap | Maximum one-sided gap | Across-interface spread |
|---|---:|---:|---:|
| X | 0.170 mm | 0.230 mm | 0.060 mm |
| Y | 0.170 mm | 0.230 mm | 0.060 mm |
| Z | 0.095 mm | 0.155 mm | 0.060 mm |

This example avoids geometric interference, but exceeds the internal 0.05 mm gap-spread band. A parameter pair of ±0.01 mm position and ±0.005 mm size reaches the 0.05 mm spread boundary while retaining at least 0.100 mm minimum Z gap in this scalar worst-case model. It is an example of the model boundary, not a recommended or released drawing tolerance.

A looser ±0.05 mm position and ±0.05 mm size case can produce **−0.025 mm** minimum Z gap, indicating possible interference before assembly.

## Interpretation and limitations

The study extends the prior position-only sensitivity by adding independent feature-size error. It still omits flatness, parallelism, perpendicularity, angularity, burrs, coatings, thermal effects, correlated datums and cap/cheek deformation. It does not establish simultaneous contact, equal load sharing, wear life or structural capacity. Positive clearances do not prove that the tongues will share load evenly.

The V3 interlock therefore remains a study geometry. Actual inspection datums, achievable machining capability, selective fitting and any shim arrangement still need to be designed against a traceable manufacturing process.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.py`
- Source geometry: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json`
