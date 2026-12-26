# Compact V2 — M5 crush-sleeve fit and compression screen (V1)

**Status:** geometric fit and axial compression demand sensitivities only. No sleeve material or allowable is selected.

## Diameter/clearance trade-off

The screen fixes the inner diameter at 5.5 mm to retain the current M5 clearance concept. It varies outside diameters from 6 to 11 mm. The cavity fit is calculated using the minimum cavity half-width from the eight-arm proxy audit: `(54 − 2×6.912)/2 = 20.088 mm`. The hole row is offset 15 mm from the centreline, so minimum radial clearance to the inner side web is `20.088 − 15 − OD/2`.

| Sleeve OD | Annular area | Radial side-web clearance | Geometric result |
|---:|---:|---:|---|
| 6 mm | 4.52 mm² | 2.088 mm | Fits, very thin wall |
| 7 mm | 14.73 mm² | 1.588 mm | Fits |
| 8 mm | 26.51 mm² | 1.088 mm | Packaging candidate |
| 9 mm | 39.86 mm² | 0.588 mm | Fits proxy, tighter margin |
| 10 mm | 54.78 mm² | 0.088 mm | Nearly touches web; less than 0.5 mm clearance |
| 11 mm | 71.27 mm² | −0.412 mm | Interference with proxy web |

Ø8 mm is retained as the packaging candidate because it provides more than 1 mm radial clearance while increasing annular area significantly relative to Ø6/Ø7. This is not an optimized or released dimension; tolerance stack and actual profile measurements are absent.

## Axial compression sensitivity

For an annulus, area is `A = π/4 × (OD² − ID²)` and nominal uniform stress is `σ = F/A`. For the Ø8/5.5 mm candidate, annular area is 26.507 mm²:

| Illustrative axial compression per sleeve | Nominal compressive stress |
|---:|---:|
| 250 N | 9.43 MPa |
| 500 N | 18.86 MPa |
| 1 kN | 37.73 MPa |
| 2 kN | 75.45 MPa |
| 3 kN | 113.18 MPa |
| 5 kN | 188.63 MPa |
| 8 kN | 301.80 MPa |

At an illustrative 5 kN per sleeve and comparison factor 2, the required compressive strength would be 377.26 MPa. This is only a back-calculated sensitivity, not an actual preload or a selected sleeve material strength.

## Model limits

The screen assumes perfectly flat, parallel end faces and concentric compression. It does not include contact pressure nonuniformity, sleeve eccentricity, buckling, bending, material yield/creep/fatigue, skin indentation, tube crushing or torque/preload derivation. These loads are separate illustrative axial compression cases and must not be confused with the prior transverse cable-reaction loads.

The inner gap, skin gauges, cavity width and web locations are measured from the Blender proxy, not from the physical arm. No manufacturing or structural release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_m5_crush_sleeve_compression_v1.py`
- JSON: `simulation/results/compact_v2_distal_reeving_m5_crush_sleeve_compression_v1.json`
- CSV: `simulation/results/compact_v2_distal_reeving_m5_crush_sleeve_compression_v1.csv`
- Tests: `tests/test_compact_v2_distal_reeving_m5_crush_sleeve_compression_v1.py`
