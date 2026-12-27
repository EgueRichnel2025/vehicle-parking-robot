# Compact V2 — yaw-stop dog static torque sensitivity V1

**Status:** `STATIC_YAW_STOP_TORQUE_SENSITIVITY_SCREEN_COMPLETE_NOT_RATED`  
**Geometry source:** the independently validated positive yaw-stop concept V1.  
**Scope:** nominal static sensitivity of the rotating dog, stop face and boss base under explicitly hypothetical yaw torques.

## Method

The study takes the saved stop radius (13 mm), radial flag root (4.8 mm), 6 mm radial overlap and 6 × 4.1 mm fixed-boss radial/height face. It screens six hypothetical torque values against three flag widths and three flag thicknesses, producing 54 cases.

The nominal calculations are:

- Tangential stop force: `F = T / r`.
- Dog root moment: `M = F × (13.0 − 4.8 mm)`.
- Rectangular section modulus for in-plane bending about the axial axis: `Z = thickness × width² / 6`.
- Nominal root bending: `σ = M / Z`.
- Average root shear: `τavg = F / (width × thickness)`.
- Average stop-face pressure: force divided by the smaller of the assumed flag overlap area and boss face area.
- Average boss-base shear: force divided by the idealized 6 × 4.1 mm boss-base area.

## Baseline 4 × 2 mm dog sensitivity

| Hypothetical yaw torque | Tangential stop force | Nominal root bending | Average root shear | Average face pressure |
|---:|---:|---:|---:|---:|
| 1 Nm | 76.9 N | 118.3 MPa | 9.6 MPa | 6.4 MPa |
| 2 Nm | 153.8 N | 236.5 MPa | 19.2 MPa | 12.8 MPa |
| 5 Nm | 384.6 N | 591.3 MPa | 48.1 MPa | 32.1 MPa |
| 10 Nm | 769.2 N | 1,182.7 MPa | 96.2 MPa | 64.1 MPa |
| 15 Nm | 1,153.8 N | 1,774.0 MPa | 144.2 MPa | 96.2 MPa |
| 20 Nm | 1,538.5 N | 2,365.4 MPa | 192.3 MPa | 128.2 MPa |

At the illustrative 10 Nm case, increasing the dog section from 4 × 2 mm to 8 × 4 mm reduces the nominal cantilever bending proxy from approximately **1,183 MPa to 147.8 MPa**. That large sensitivity is a reason to keep the present 4 × 2 mm dog as an unqualified geometry envelope, not evidence of an acceptable stop design.

## Interpretation

The idealized static model is useful for exposing the effect of dog width and thickness. It does not identify the actual yaw-drive torque, gear stall torque, brake torque, transmitted torque, peak stop force or impact energy. It also does not select a stronger geometry: increasing the dog dimensions changes the cartridge package, the stop bosses, available clearance and the surrounding interfaces, which would need to be regenerated and revalidated.

The calculated nominal stresses are not compared to any material allowable. No pass/fail strength statement, safety factor or allowable torque is issued.

## Dynamic energy follow-on

A separate undamped first-peak energy sensitivity screen now accounts for hypothetical yaw inertia, contact speed, continuing drive torque and equivalent stop stiffness across the 4×2, 6×3 and 8×4 dog sections. It calculates kinetic energy, first-peak torque, tangential force and equivalent compression, but remains a one-degree-of-freedom scenario model rather than transient FEA. See `compact-v2-mecanum-yaw-stop-impact-energy-v1.md` and `compact-v2-mecanum-yaw-stop-load-inputs-v1.md`.

## Limitations and authorization

- Torque cases (1, 2, 5, 10, 15 and 20 Nm) are sensitivity inputs, not specified or measured system loads.
- The model is a nominal rectangular cantilever screen, not FEA; it omits notch concentration, three-dimensional contact, local plasticity and stress redistribution.
- Angular velocity, yaw inertia, stop compliance, impact duration, damping and rebound are unknown. Peak impact force and absorbed kinetic energy are not calculated.
- Face pressure and boss-base shear are average stresses over idealized projected areas; edge contact and local bearing stress are not modeled.
- Material, heat treatment, fatigue allowable, wear limit, temperature, corrosion, manufacturing route and safety factor are not selected.
- No design torque, structural release, FEA approval, loaded motion, vehicle lifting or manufacturing release is authorized.

## Reproduction

```bash
python3 simulation/experiments/mechanical-design/screen_compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.py
```

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.py`
- JSON: `simulation/results/compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.json`
- CSV: `simulation/results/compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.csv`
- Tests: `tests/test_compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.py`
- Positive stop geometry source: `docs/mechanical/compact-v2-mecanum-yaw-positive-stops-study-v1.md`
