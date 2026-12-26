# Compact V2 — positive axial-stop bolt-group demand screen (V1)

**Status:** nominal demand screen only; fastener capacity is not qualified.  
**Scope:** four M5 root bolts, four M6 side screws and the twin-strap positive-stop bracket.

## 1. Model

The screen covers 90 combinations of rope line-tension sensitivity (5–250 N/strand), reaction factors (2, 4, 6), imbalance (balanced, 50%, 100%) and the heavy-side direction.

The M5 root group uses the existing four-hole coordinates in beam-root local millimetres:

`(7,−15), (7,+15), (31,−15), (31,+15)`.

The centroid is (19,0) mm and the group polar sum is `J = Σ(xᵢ²+yᵢ²) = 1476 mm²`. Direct in-plane shear is divided equally among four bolts. Torsional shear is distributed as:

`qtx = −Mz·yi/J`  
`qty = Mz·xi/J`

The resultant M5 bolt demand is calculated by vector addition of direct and torsional shear. The total root axial load is `Rext + Rret`; the root torque is `|Rext−Rret| × 32 mm`.

Each strap reaction is divided equally between its two M6 side screws.

## 2. Demand references

| Case | Maximum M5 bolt shear | M5 gross-shank shear stress | Maximum M6 screw shear | M6 gross-shank shear stress |
|---|---:|---:|---:|---:|
| 100 N/strand, 6T, balanced | 300 N | 15.28 MPa | 300 N | 10.61 MPa |
| 250 N/strand, 6T, balanced | 750 N | 38.20 MPa | 750 N | 26.53 MPa |
| 250 N/strand, 6T, half imbalance | 1,298 N | 66.10 MPa | 1,125 N | 39.79 MPa |
| 250 N/strand, one-side-heavy | 1,894 N | 96.46 MPa | 1,500 N | 53.05 MPa |

## 3. Interpretation

Load imbalance creates root-group torque even when the total axial force is unchanged. That increases the peak M5 bolt demand above the equal-share `F/4` value. The M6 side screw demand also rises on the more heavily loaded strap.

This screen is not a strength check. It uses gross shank areas, equal load sharing, idealized bolt-group elasticity and nominal member thicknesses. No bolt grade, proof strength, thread capacity, preload, tightening procedure, joint slip, bearing failure, tear-out, block shear, fatigue or allowable stress is selected. No safety factor is applied.

The 5–250 N line-tension values and 2/4/6 reaction factors are sensitivity inputs, not measured or derived cable loads. The final continuous-rope topology must be solved to obtain actual block reaction vectors.

## 4. Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.py`
- JSON: `simulation/results/compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.json`
- CSV: `simulation/results/compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.csv`
- Tests: `tests/test_compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.py`
- Follow-on joint strength screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.py` and `simulation/results/compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.json` / `.csv`.
