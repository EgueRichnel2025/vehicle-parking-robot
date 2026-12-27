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

The planar force demand and optional yaw-moment demand are allocated over all
eight wheels using the minimum-norm solution dual to the ideal 45-degree
Mecanum kinematic matrix. The front/rear platform origins are placed at the
front/rear support-axle x coordinates from the vehicle load case. For each
wheel, using its roller hand h_i and global contact coordinates (x_i, y_i),
the row is:

A_i = [1, -h_i, -(y_i + h_i x_i)]
A-transpose times f = [F_x,total, F_y,total, M_z,total]
f = A times solve(A-transpose times A, [F_x,total, F_y,total, M_z,total])

The resulting wheel effort f_i contributes generalized longitudinal and
lateral projections F_x,i = f_i and F_y,i = -h_i f_i. These projections
reproduce the requested body wrench through the kinematic dual; they are not
resolved roller-contact force vectors. The audit sets M_z = 0 because vehicle
yaw inertia and a validated yaw-acceleration load case are not available. The
allocator API accepts an explicit yaw moment for later validated cases.

For each wheel, the effective longitudinal and lateral capacities are
mu_x times N and mu_y times N. The utilization is:

utilization = sqrt((F_x,i / (mu_x N_i))^2 + (F_y,i / (mu_y N_i))^2)
traction_margin = 1 - utilization
wheel_output_torque = abs(f_i) times wheel_radius

The optional output-torque ceiling is applied only when a verified wheel-side
torque limit is supplied. No such limit is configured in the current audit.

## Motor-side drive envelope sensitivity

The audit now converts the eight wheel operating points into hypothetical
motor-shaft requirements for an explicit reduction ratio \(i\) and gearbox
efficiency \(\eta\):

\`\`\`
omega_motor = i × omega_wheel
n_motor_rpm = abs(omega_motor) × 60 / (2 pi)
T_motor_required = T_wheel / (i × eta)
P_motor_mechanical = P_wheel_mechanical / eta
\`\`\`

The calculation is implemented by `calculate_mecanum_drive_envelope`. It uses
the simulated front/rear body twists from the Mecanum plant and
the same wheel geometry as the traction screen. Magnitudes are reported; motor
rotation direction and regenerative operation are not inferred. The power
value is mechanical shaft power after the modeled gearbox loss, not electrical
input power or a battery-current estimate.

The six-scenario audit sweeps eight illustrative ratios (6:1, 8:1, 10:1,
12:1, 15:1, 20:1, 25:1 and 30:1) and three illustrative efficiencies (0.75,
0.85 and 0.92). These values form a sensitivity grid only; they are not
supplier candidates or selected drivetrain specifications. No motor torque,
speed or power rating is configured, so the result is intentionally
`feasible = null` rather than a pass/fail selection.

For the nominal simulated mission, the grid's highest required motor torque is
about 0.857 N.m at its low-ratio/low-efficiency end, its highest motor speed is
about 1,215 rpm at the high-ratio end, and its highest mechanical shaft power
is about 17.5 W at the low-efficiency end. These independent extrema do not
necessarily occur at the same reduction ratio. They are conditional on the
provisional 44.2 mm radius, ideal minimum-norm force allocation, zero yaw
moment demand, modeled mission trajectory and configured friction assumptions;
they are not motor-sizing approvals.

The audit also accumulates per-wheel duty statistics over the simulated loaded
phases (`TRANSPORT` and `WAIT_FOR_PARKING_SURFACE`): peak motor torque, RMS
motor torque, mean absolute torque, peak/mean absolute speed, peak mechanical
power and integrated mechanical energy. The accumulator is time-weighted at
the simulation interval and stores only running sums and extrema. For the
nominal case it records 126 samples (2.52 s at 20 ms/sample); this is the
loaded transport window, not the 18.60 s end-to-end mission duration.

For the illustrative 10:1, 0.85-efficiency case, the largest per-wheel peak
motor torque is about 0.454 N.m and the largest per-wheel RMS torque is about
0.151 N.m. At 20:1 with the same efficiency, both torque metrics are halved
while speed doubles; the summed eight-drive mechanical energy remains about
38.2 J over the same simulated window. At 10:1 and 0.75 efficiency, the
largest per-wheel peak/RMS torques rise to about 0.514/0.172 N.m and summed
mechanical energy rises to about 43.3 J.

RMS torque is a load-profile statistic only. It is **not** a winding-temperature
or continuous-duty rating: no motor torque constant, winding resistance,
thermal capacity, thermal resistance, cooling airflow, ambient temperature,
current controller or manufacturer duty curve is available. The short 2.52 s
loaded window also cannot establish repeated-cycle thermal equilibrium or
startup/stall capability.

The traction model uses a 44.2 mm **conditional roller-tread envelope radius**
from the Mecanum packaging formula. The 47.0 mm value is the outer radius of
the complete annular side plates (94 mm diameter), not a second measured tread
radius. A separate contact-geometry audit found that the side-plate rims exceed
the roller tread envelope by 2.8 mm radially. Because the current flanges are
full circular rims, they may contact a flat floor before the rollers do. The
current wheel candidate is therefore blocked for physical rolling-contact
interpretation, and the 44.2 mm value remains a kinematic scenario parameter,
not a confirmed effective rolling radius. Do not substitute 47 mm in the
kinematics: that would treat the flange as the rolling surface rather than
resolve the interference. Wheel torque, speed and duty estimates remain
conditional until the flange/tread geometry is corrected and revalidated.

The screen is recorded only in \`TRANSPORT\` and
\`WAIT_FOR_PARKING_SURFACE\`, when the vehicle is modeled as carried by the
platforms. Approach and egress drive phases are deliberately excluded.

## Current closed-loop audit result

In the deterministic six-scenario runtime audit:

- all six nominal/fault scenarios pass;
- the nominal mission completes in approximately 18.60 simulated seconds;
- the peak supported-phase wheel utilization is approximately 0.231;
- the minimum supported-phase friction margin is approximately 0.769;
- the largest equivalent wheel output torque is approximately 3.855 N.m for
  the 44.2 mm scenario wheel radius; this is not a rated torque comparison;
- no support-equilibrium loss or friction-ellipse violation is recorded.

The rear platform is the limiting axle in the current candidate case because
its modeled axle reaction is lower. The kinematic-dual allocation also produces
different effort magnitudes among wheel positions to satisfy the requested
zero-yaw-moment wrench. These figures only describe this particular model
configuration and trajectory.

## Explicit omissions

The present screen does not include:
- a geometrically compatible floor-contact surface for the current Mecanum CAD candidate (the 47 mm side-plate rim exceeds the 44.2 mm roller tread envelope);

- robot platform self-mass or the distribution of that mass among its wheels;
- resolved Mecanum roller contact forces and contact-patch friction;
- nonzero vehicle yaw-moment demand in the closed-loop audit (the API can accept
  a specified moment, but validated vehicle yaw inertia is not yet available);
- measured motor/reducer torque-speed curves, motor current/thermal limits,
  gearbox ratings and a validated drivetrain efficiency (the new motor-side
  conversion uses illustrative fixed-efficiency sensitivity values only);
- slip emerging from force saturation (the plant still uses a configured fixed
  slip ratio);
- transient vertical normal-load dynamics, chassis/suspension compliance or
  dynamic lift behavior;
- measured floor friction, roller wear, contamination, slope or environmental
  effects.

Consequently, a passing result is not a physical traction guarantee. The next
credible engineering step is to establish measured platform mass and wheel
loads, motor/gearbox torque envelopes, roller contact geometry and friction
data, resolve the side-plate/roller radial overhang, then build a coupled roller-contact model with measured friction, slip and torque saturation.
Only after those inputs are validated should this screen be considered for a
runtime traction limiter or mission interlock.

## Reproduction

From the repository root:

\`\`\`bash
python3 simulation/experiments/mobility/audit_hardware_runtime_closed_loop_v1.py
python3 -m pytest tests/test_vehicle_support_load_model.py tests/test_mecanum_plant.py tests/test_mecanum_traction.py tests/test_mecanum_drive.py tests/test_hardware_runtime_closed_loop_audit.py -q
\`\`\`

Results are recorded in
\`simulation/results/hardware_runtime_closed_loop_v1.csv\` and
\`simulation/results/hardware_runtime_closed_loop_v1.json\`.
