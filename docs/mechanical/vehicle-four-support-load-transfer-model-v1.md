# Vehicle four-support load-transfer model V1

- Status: preliminary quasi-static screening model
- Implementation: `src/simulation/vehicle_support.py`
- Audit: `simulation/experiments/dynamics/audit_vehicle_support_reactions_v1.py`
- Outputs: `simulation/results/vehicle_support_reactions_v1.csv` and `.json`

## Purpose

This model estimates how a rigid vehicle body redistributes vertical support
reactions across four wheel-centre support locations as the effective load
projection moves under longitudinal, lateral and vertical acceleration. It
also removes an explicitly failed support and checks whether a compressive
static equilibrium remains possible.

It is not a suspension model, tire model, robot structural model, transient
tipping simulation or rated-load analysis.

## Coordinate and load convention

- `+X`: toward the front axle.
- `+Y`: toward the vehicle's left side.
- `+Z`: upward.
- Positive longitudinal/lateral acceleration follows `+X` / `+Y`.
- Positive vertical acceleration is upward and reduces effective normal load.
- Braking is represented by negative longitudinal acceleration.

For vehicle mass `m`, CG `(x_cg, y_cg, h_cg)`, gravity `g` and acceleration
`(a_x, a_y, a_z)`, the effective vertical demand and load-projection point are:

```text
W_eff = m (g + a_z)
x_eff = x_cg - h_cg a_x / (g + a_z)
y_eff = y_cg - h_cg a_y / (g + a_z)
```

The four support reactions `R_i` must satisfy:

```text
sum(R_i)       = W_eff
sum(y_i R_i)   = W_eff y_eff
sum(-x_i R_i)  = -W_eff x_eff
```

The rigid body has heave, roll and pitch coordinates. Each support uses a
linear vertical spring with its own stiffness `k_i`. Its compression is
`delta_i = z + roll*y_i - pitch*x_i`, and it may push upward only:

```text
R_i = k_i * delta_i  when delta_i > 0
R_i = 0              when the support is released or has no contact
```

The solver enumerates the available four- and three-support active sets and
accepts only compressive solutions that do not require a released support to
pull downward. The signed support-polygon margin is positive when the effective
CG projection is inside the convex hull of the active supports.

## Input basis and provenance

| Input | Audit value | Status |
|---|---:|---|
| Wheelbase | 2.720 m | Provisional Elantra SE 2025 US geometry in the project vehicle-parameter register |
| Front track | 1.593 m | Provisional geometry value in the same register |
| Rear track | 1.603 m | Provisional geometry value in the same register |
| Candidate curb-mass range | 1,236–1,301 kg | Published range recorded in project documents; exact SE curb mass remains unconfirmed |
| Historical comparison mass | 1,600 kg | Separate legacy assumption used by the earlier MuJoCo four-wheel-lift integration; not the Elantra candidate mass |
| Front static share | 60% | Historical sizing assumption, not a measured axle weight |
| Derived CG X | +0.272 m | Derived from 60% front share and 2.720 m wheelbase; not measured |
| CG height | 0.55 m | Illustrative value for sensitivity only; no confirmed vehicle CG height |
| Vertical support stiffness | 1.0 MN/m per corner | Illustrative equal spring value; not suspension or robot calibration |
| Support screening capacity | 9.0 kN per corner | Placeholder for sensitivity only; not an actuator, bearing, frame or tyre rating |
| Acceleration inputs | 0.8–1.0 m/s² | Illustrative cases, not operational limits or measured performance |

The 1,236–1,301 kg candidate range and historical 1,600 kg modelling assumption
are kept separate. The audit never substitutes the legacy 1,600 kg assumption
for the provisional Elantra candidate mass range.

## Audit results

The deterministic audit evaluates 18 cases and ten consistency checks:

- lower and upper published candidate mass bounds;
- the separate legacy 1,600 kg comparison;
- braking, forward acceleration, lateral acceleration and combined acceleration;
- upward and downward vertical acceleration;
- three CG-height sensitivities;
- loss of each of the four support points individually;
- lateral CG offset and an asymmetric support-stiffness case.

The current illustrative case recovers 60% front static load by construction.
The same four static reactions are also supplied to the fake load-sensor channels
in `audit_hardware_runtime_closed_loop_v1.py` at a 1,268.5 kg midpoint sensitivity
case. Runtime acceleration is not yet coupled back into those load channels.
Braking transfers vertical reaction toward the front, forward acceleration moves
it rearward, and positive lateral acceleration transfers it toward the right
side under the declared axes. With the assumed forward CG offset, losing either
front support leaves no compressive three-point equilibrium, while losing one
rear support can leave a mathematical three-point equilibrium. That latter
result is not a safe degraded operating mode.

Run the audit from the repository root:

```bash
python3 simulation/experiments/dynamics/audit_vehicle_support_reactions_v1.py
```

## Decision limits

- The exact vehicle, trim, market and mass are not yet locked to an inspected
  vehicle or its VIN-specific documentation.
- Axle weights and CG location/height must be measured or obtained from a
  verified source before using the reaction estimates for sizing.
- The support stiffnesses and capacities must come from validated mechanical
  models, supplier data or calibrated tests; the current values are placeholders.
- Suspension kinematics, tire deformation, chassis torsion, robot frame
  compliance, actuator compliance, contact-patch pressure and moving loads are
  not modelled.
- The active-set solution is quasi-static. It does not model transient tipping,
  impact, oscillation, uneven floor, support engagement sequence, or stability
  after a support failure while moving.
- No Mecanum traction limit, wheel slip, brake torque, stopping distance,
  structural stress, fatigue, FEA or physical validation is established.

Do not treat this audit as a load rating, structural approval, fabrication
release or permission to lift or move a real vehicle.
