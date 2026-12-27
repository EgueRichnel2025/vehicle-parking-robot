# Compact V2 — yaw-stop undamped first-peak energy sensitivity V1

**Status:** `UNDAMPED_FIRST_PEAK_ENERGY_SENSITIVITY_COMPLETE_NOT_RATED`  
**CAD candidates:** independently validated 4×2 mm baseline, 6×3 mm and 8×4 mm dog sections.  
**Scope:** parametric first-peak response of a one-degree-of-freedom torsional spring at first stop contact.

## Purpose and missing inputs

The static dog-section comparison did not convert rotating kinetic energy into a stop reaction. The reviewed design records still do not specify the yaw assembly inertia, angular speed at contact, drive torque into the stop, equivalent structural stiffness, damping or brake response. These gaps are recorded as `NOT_SPECIFIED` in `compact-v2-mecanum-yaw-stop-load-inputs-v1.md` and `cad/reports/robot/compact_v2_mecanum_yaw_stop_load_input_register_v1.json`.

This screen therefore uses explicit numerical sensitivity axes. It shows how first-peak response depends on the missing parameters; it does not estimate a measured robot load.

## Model and equations

The yaw assembly is represented by an equivalent polar inertia `I_yaw` contacting a linear torsional spring `k_theta` at zero initial spring compression. Positive angular speed is directed into the stop. A constant, nonnegative actuator torque `T_drive` continues to push into the stop until the first maximum compression. Damping is excluded.

`I_yaw * theta_ddot + k_theta * theta = T_drive`

Initial kinetic energy:

`E_k = 0.5 * I_yaw * omega_contact^2`

At the first maximum compression `delta_theta`:

`0.5 * k_theta * delta_theta^2 = E_k + T_drive * delta_theta`

Solving the quadratic:

`T_peak = T_drive + sqrt(T_drive^2 + k_theta * I_yaw * omega_contact^2)`

`delta_theta = T_peak / k_theta`

For the stated undamped initial-value problem:

`t_peak = (pi - atan2(omega_contact, T_drive / sqrt(k_theta * I_yaw))) / sqrt(k_theta / I_yaw)`

The peak yaw torque is mapped to one dog/stop pair at the 13 mm contact radius. The same nominal dog-root lever and projected contact areas from the static screen calculate root bending, average root shear and average face pressures. No load sharing between two stops or modules is assumed.

## Sensitivity axes

| Input | Values used | Status |
|---|---|---|
| Equivalent yaw polar inertia | 0.005, 0.02, 0.05, 0.1 kg·m² | Hypothetical |
| Angular speed at contact | 30, 60, 90, 120°/s | Hypothetical |
| Equivalent stop torsional stiffness | 25, 50, 100, 250 N·m/rad | Hypothetical |
| Drive torque continuing into stop | 0, 1, 2, 5 N·m | Hypothetical |

There are 256 unique assumed load combinations and 3 dog sections, resulting in **768 computed cases**. Each CAD candidate is tied to its saved scene hash and independently passing geometry-validation report before entering this screen.

## Results

The maximum peak torque and tangential force over the scenario grid are the same for all three dog sections because the section dimensions do not change the assumed inertia, speed, drive torque, stop stiffness or contact radius. Only the nominal section and projected contact-area proxies change.

| Candidate | Maximum peak torque | Maximum tangential force | Maximum nominal dog-root bending | Maximum average stop-face pressure |
|---|---:|---:|---:|---:|
| 4×2 mm | 16.60 N·m | 1,277 N | 1,963.8 MPa | 106.4 MPa |
| 6×3 mm | 16.60 N·m | 1,277 N | 581.9 MPa | 71.0 MPa |
| 8×4 mm | 16.60 N·m | 1,277 N | 245.5 MPa | 53.2 MPa |

The worst nominal dog-root bending case uses the upper inertia, speed and drive-torque axes, with the highest stiffness axis:

- `I_yaw = 0.1 kg·m²`
- `omega_contact = 120°/s`
- `k_theta = 250 N·m/rad`
- `T_drive = 5 N·m`
- `T_peak = 16.604 N·m`
- `F_peak = 1,277.3 N`
- `delta_theta = 3.805°`

A middle grid point (`0.05 kg·m²`, `90°/s`, `100 N·m/rad`, `2 N·m`) produces 0.06169 J initial kinetic energy, 6.042 N·m first-peak torque, 464.8 N tangential force, 3.462° equivalent compression and a 46.7 ms first-peak time. The nominal root bending proxies for the 4×2, 6×3 and 8×4 sections are respectively 714.6, 211.7 and 89.3 MPa.

## Large-compression flags

The lowest stiffness axis can produce large calculated angular compression. Across 256 cases for each variant:

| Review flag (not an acceptance limit) | Cases per variant above threshold |
|---|---:|
| > 1° | 219 / 256 |
| > 5° | 91 / 256 |
| > 10° | 39 / 256 |
| > 20° | 16 / 256 |

The maximum result is 25.204°. These values are not predictions of actual robot deformation. They indicate that low assumed equivalent stiffness can produce very large first-peak deflection for the selected hypothetical inertia, contact speed and continued drive torque. The real stiffness and load path must be established before judging whether the physical mechanism can contain the motion.

## Interpretation

Increasing dog width and thickness reduces nominal root stress under the same assumed peak torque, but it does not reduce the underlying kinetic energy, peak yaw torque or tangential stop force. Those require system-level changes such as lower contact speed, lower rotating inertia, earlier drive cut-off/braking or an engineered energy-absorbing stop.

Increasing the assumed equivalent stop stiffness reduces compression but raises the first-peak spring torque. A soft stop can reduce force while allowing excessive deflection; a stiff stop can limit deflection while increasing peak force. Stiffness cannot be selected independently of the geometry, material, joints and controller response.

## Downstream load-path demand follow-on

The 768 first-peak cases are now mapped into an interface demand ledger covering the integral dog root, dog/stop contact, fixed boss, support bridge, lift yoke, spindle/rotor and bearing pair. The bridge/yoke and spindle/rotor physical joints remain undefined in the saved CAD tree. See `compact-v2-mecanum-yaw-stop-load-path-demands-v1.md`.

## Limitations and authorization

- Every inertia, speed, stiffness and drive-torque value in the grid is illustrative; none is a measured or specified robot input.
- The one-degree-of-freedom linear undamped model is not transient contact FEA, a validated impact simulation or a guaranteed upper bound on real peak loads.
- Damping, friction, backlash, nonlinear contact, local compliance, yielding, rebound, brake timing, control latency and structural wave propagation are excluded.
- Equivalent stiffness must represent the dog, boss, bridge, spindle, bearings and attachments in series. It is unknown and is not a material property.
- Nominal dog bending, shear and projected-area pressures are not local contact stresses; no material allowable, stress concentration factor, safety factor or fatigue assessment is provided.
- The 0–90° travel remains inherited from the packaging animation and is not an operating requirement.
- No CAD candidate is selected; no impact capacity, structural release, loaded yaw motion, vehicle lifting or manufacturing release is authorized.

## Reproduction

```bash
python3 simulation/experiments/mechanical-design/screen_compact_v2_mecanum_yaw_stop_impact_energy_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_stop_impact_energy_v1.py
```

## Evidence

- Input register: `cad/reports/robot/compact_v2_mecanum_yaw_stop_load_input_register_v1.json`
- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_yaw_stop_impact_energy_v1.py`
- JSON: `simulation/results/compact_v2_mecanum_yaw_stop_impact_energy_v1.json`
- CSV: `simulation/results/compact_v2_mecanum_yaw_stop_impact_energy_v1.csv`
- Tests: `tests/test_compact_v2_mecanum_yaw_stop_impact_energy_v1.py`
- CAD variant comparison: `docs/mechanical/compact-v2-mecanum-yaw-stop-cad-variants-v1.md`
