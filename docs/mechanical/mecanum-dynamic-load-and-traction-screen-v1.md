# Dynamic vehicle support reactions and Mecanum traction screen V1

## Purpose and boundary

This note documents the first software connection between the dual-Mecanum
plant, the four-point vehicle support model and a per-wheel traction screen.
It is a deterministic simulation sensitivity model. It is not a validated
vehicle/robot dynamics model and cannot establish safe lifting, stopping,
traction, structural strength or physical operating limits.

## Signal path

\`DualMecanumPlant -> front/rear ground-effective body twists -> planar acceleration -> four-point support reactions -> cassette load channels\`

During the \`TRANSPORT\` and \`WAIT_FOR_PARKING_SURFACE\` phases, the support
reactions also feed:

\`VehicleLoadCase + VehicleSupportResult + VehicleAcceleration -> eight-wheel friction-ellipse screen\`

The plant's ground-effective wheel rates include the configured wheel slip
ratio, unlike the shaft-rate encoder feedback. Acceleration is estimated from
successive body twists. For body-frame forward speed \(u\), lateral speed \(v\)
and yaw rate \(r\), the rotating-frame terms are included:

\`\`\`
a_x = du/dt - r v
a_y = dv/dt + r u
alpha_z = dr/dt
\`\`\`

The closed-loop audit averages the front and rear platform acceleration
estimates before evaluating the vehicle load model.

## Four-point support reactions

The support calculation uses the existing quasi-static rigid-body model with
four unilateral vertical supports. The current integration uses these
provisional candidate inputs:

| Input | Value | Status |
| --- | ---: | --- |
| Vehicle mass | 1,268.5 kg | Midpoint of provisional 1,236–1,301 kg range; not confirmed for the selected trim |
| Front static share | 60% | Assumption; not a measured axle weight |
| CG height | 0.55 m | Illustrative assumption |
| Wheelbase | 2.720 m | Candidate vehicle dimension; confirm exact trim |
| Front/rear track | 1.593 m / 1.603 m | Candidate vehicle dimensions; confirm exact trim |

At this static reference point, the model gives approximately:

| Support | Static reaction |
| --- | ---: |
| FL | 3,731.9 N |
| FR | 3,731.9 N |
| RL | 2,487.9 N |
| RR | 2,487.9 N |
| Total | 12,439.7 N |

The actual integration recalculates the four reactions from the estimated
longitudinal and lateral acceleration. Those values are used as the synthetic
cassette load-channel inputs during \`LIFTING\`, \`TRANSPORT\` and
\`WAIT_FOR_PARKING_SURFACE\`.

The current lift fixture applies the full vehicle load throughout the entire
\`LIFTING\` phase. It does not represent first contact, partial load transfer,
lift stroke, load-cell dynamics or compliance. This is a declared idealization,
not a measured lifting sequence.

## Eight-wheel friction-ellipse screen

There are four floor-contact Mecanum wheels on each platform. The front axle
reaction is split equally across the four front-platform floor wheels, and the
rear axle reaction is split equally across the four rear-platform floor wheels.

The demanded planar forces are currently allocated equally across the eight
wheels:

\`\`\`
F_x,total = m a_x
F_y,total = m a_y
F_x,wheel = F_x,total / 8
F_y,wheel = F_y,total / 8
\`\`\`

For each wheel, the effective longitudinal and lateral capacities are
\(\mu_x N\) and \(\mu_y N\). The utilization is:

\`\`\`
utilization = sqrt((F_x,wheel / (mu_x N))^2
                 + (F_y,wheel / (mu_y N))^2)
traction_margin = 1 - utilization
\`\`\`

A wheel passes the screen when utilization is at most 1. The current effective
coefficients are \(\mu_x=0.55\) and \(\mu_y=0.35\). They are illustrative
sensitivity inputs only; they must be replaced by measured/design-supported
values for the actual roller, floor, load and operating condition.

The screen is recorded only in \`TRANSPORT\` and
\`WAIT_FOR_PARKING_SURFACE\`, when the vehicle is modeled as carried by the
platforms. Approach and egress drive phases are deliberately excluded.

## Current closed-loop audit result

In the deterministic six-scenario runtime audit:

- all six nominal/fault scenarios pass;
- the nominal mission completes in approximately 18.60 simulated seconds;
- the peak supported-phase wheel utilization is approximately 0.118;
- the minimum supported-phase friction margin is approximately 0.882;
- no support-equilibrium loss or friction-ellipse violation is recorded.

The rear platform is the limiting axle in the current candidate case because
its modeled axle reaction is lower while the simplified force allocation is
equal across all eight wheels. These figures only describe this particular
model configuration and trajectory.

## Explicit omissions

The present screen does not include:

- robot platform self-mass or the distribution of that mass among its wheels;
- detailed Mecanum roller contact geometry and force projection;
- yaw-moment demand or wheel-by-wheel torque allocation;
- motor torque/current/thermal limits or drivetrain efficiency;
- slip emerging from force saturation (the plant still uses a configured fixed
  slip ratio);
- transient vertical normal-load dynamics, chassis/suspension compliance or
  dynamic lift behavior;
- measured floor friction, roller wear, contamination, slope or environmental
  effects.

Consequently, a passing result is not a physical traction guarantee. The next
credible engineering step is to establish measured platform mass and wheel
loads, motor/gearbox torque envelopes, roller contact geometry and friction
data, then build a coupled wheel-force model with slip and torque saturation.
Only after those inputs are validated should this screen be considered for a
runtime traction limiter or mission interlock.

## Reproduction

From the repository root:

\`\`\`bash
python3 simulation/experiments/mobility/audit_hardware_runtime_closed_loop_v1.py
python3 -m pytest tests/test_vehicle_support_load_model.py tests/test_mecanum_plant.py tests/test_mecanum_traction.py tests/test_hardware_runtime_closed_loop_audit.py -q
\`\`\`

Results are recorded in
\`simulation/results/hardware_runtime_closed_loop_v1.csv\` and
\`simulation/results/hardware_runtime_closed_loop_v1.json\`.
