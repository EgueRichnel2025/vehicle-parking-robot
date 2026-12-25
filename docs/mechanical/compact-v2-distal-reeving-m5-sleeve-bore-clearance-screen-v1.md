# Compact V2 — M5 crush-sleeve bore clearance trade screen (V1)

**Status:** bore/fit sensitivity only. No sleeve bore or fastener fit is released.

## Why the bore was revisited

The first crush-sleeve candidate uses an ID of 5.5 mm around a nominal 5 mm M5 shaft. Its nominal radial clearance is 0.25 mm. Under an illustrative ±0.2 mm per-feature tolerance sensitivity (minimum sleeve bore and maximum shank), only 0.05 mm radial clearance remains. At ±0.3 mm per feature, the assumed bore and shaft envelopes interfere.

## OD8 bore trade-off

| Sleeve ID | Radial sleeve wall | Annular area | Nominal stress at 5 kN |
|---:|---:|---:|---:|
| 5.5 mm | 1.25 mm | 26.51 mm² | 188.6 MPa |
| 5.7 mm | 1.15 mm | 24.75 mm² | 202.0 MPa |
| 5.8 mm | 1.10 mm | 23.84 mm² | 209.7 MPa |
| 6.0 mm | 1.00 mm | 21.99 mm² | 227.4 MPa |
| 6.2 mm | 0.90 mm | 20.07 mm² | 249.1 MPa |

An ID5.8 mm gives 0.20 mm worst-case radial clearance at the ±0.2 mm sensitivity while retaining a 1.10 mm nominal sleeve wall with OD8. This is recorded as a candidate for a next geometry iteration, not a final bore selection. The larger bore reduces annular area and increases compressive stress for the same axial force.

The full screen also varies OD7/8/9 mm and symmetric per-feature sensitivity bands from ±0.05 to ±0.3 mm, including side-web fit. The side-web clearance remains more restrictive than the bore fit for large OD variants.

## Limitations

The shank and cavity are still proxy geometry. No ISO fit class, fastener tolerance, material, manufacturing method or process capability has been selected. This screen does not check bearing strength, sleeve yielding, buckling, contact flatness, bolt bending or actual installation clearance.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_m5_sleeve_bore_clearance_v1.py`
- JSON: `simulation/results/compact_v2_distal_reeving_m5_sleeve_bore_clearance_v1.json`
- CSV: `simulation/results/compact_v2_distal_reeving_m5_sleeve_bore_clearance_v1.csv`
- Tests: `tests/test_compact_v2_distal_reeving_m5_sleeve_bore_clearance_v1.py`
