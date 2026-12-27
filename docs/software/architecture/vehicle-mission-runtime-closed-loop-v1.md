# Vehicle mission runtime closed-loop audit V1

## Purpose

This audit exercises the full software chain in one deterministic closed loop:

\`fake sensor ports -> MissionTelemetryCollector -> VehicleMissionRuntime -> VehicleMissionSupervisor -> actuator gateways -> fake actuator ports\`,

with acknowledged wheel commands applied to the dual-Mecanum simulation plant and
subsequent plant measurements fed back through the telemetry ports.

The plant now estimates each platform's planar body acceleration from its
ground-effective wheel speeds after the configured actuator lag and fixed wheel
slip. The front and rear estimates are averaged and passed to the four-point
vehicle support model. During \`LIFTING\`, \`TRANSPORT\` and
\`WAIT_FOR_PARKING_SURFACE\`, its quasi-static corner reactions update the four
cassette load channels.

A separate eight-wheel friction-ellipse screen is evaluated only while the
vehicle is carried in \`TRANSPORT\` or \`WAIT_FOR_PARKING_SURFACE\`. This avoids
counting approach and egress movement as traction demand for a vehicle that is
not on the platforms.

The candidate load point remains illustrative: 1,268.5 kg, 60% front static
share and 0.55 m CG height. It is not a confirmed vehicle specification.

## Reproduction

From the repository root:

\`\`\`bash
python3 simulation/experiments/mobility/audit_hardware_runtime_closed_loop_v1.py
python3 -m pytest tests/test_hardware_runtime_closed_loop_audit.py -q
\`\`\`

The audit writes:

- \`simulation/results/hardware_runtime_closed_loop_v1.csv\` — per-cycle runtime,
  mission, telemetry, command acknowledgement, pose, four cassette loads,
  estimated acceleration and the eight individual wheel assessments;
- \`simulation/results/hardware_runtime_closed_loop_v1.json\` — scenario
  summaries, phase transitions, model assumptions and limitations.

Traction columns are empty outside the two phases where the vehicle is carried.

## Dynamic load and traction coupling

For each Mecanum platform, the plant estimates planar acceleration from the
change in the ground-effective body twist. In body coordinates, with forward
speed \(u\), lateral speed \(v\) and yaw rate \(r\):

\`\`\`
a_x = du/dt - r v
a_y = dv/dt + r u
\`\`\`

The two platform estimates are averaged for the vehicle support calculation.
The quasi-static four-point model recalculates FL, FR, RL and RR reactions from
the candidate vehicle load case and the current planar acceleration. During
the supported mission phases these values are published through the fake
cassette load channels.

For traction screening, the front axle reaction is divided equally over the
four floor wheels of the front platform and the rear axle reaction over the
four floor wheels of the rear platform. The planar wrench is allocated over all
eight wheels using the minimum-norm solution dual to the existing 45-degree
Mecanum kinematic matrix. The front and rear platform origins use the candidate
support axle coordinates, so their longitudinal separation contributes to
yaw-moment lever arms.

For wheel i, the generalized wrench row is
A_i = (1, -h_i, -(y_i + h_i x_i)). The allocator solves
A-transpose times f = (m a_x, m a_y, M_z), with the minimum-norm wheel effort
vector. The audit currently sets M_z = 0 because a confirmed vehicle yaw
inertia and a validated yaw-acceleration load case are not available. Each
wheel's longitudinal/lateral generalized-force projections are checked against
an elliptical capacity using illustrative coefficients mu_x = 0.55 and
mu_y = 0.35. Equivalent wheel output torque is recorded as absolute f_i times
r, using the 44.2 mm scenario wheel radius.

The audit does not configure a maximum wheel-output torque because no verified
drive motor/reducer torque envelope exists. The torque estimate is therefore
evidence for later drivetrain sizing, not a torque-limit pass. This screen does
not yet limit motor commands, change the mission state, or feed a resolved
roller-contact force solution back into the plant.

## Scenarios

| Scenario | Expected result |
| --- | --- |
| Nominal complete mission | Runtime stays \`RUNNING\`; mission reaches \`COMPLETE\`; lift ends \`RETRACTED\` |
| Cassette lock feedback loss during transport | Mission and runtime latch \`FAULT\`; lock-hold commands remain asserted |
| Rear communication loss during transport | Synchronisation monitor faults; mission/runtime latch \`FAULT\` |
| Stale rear-right height sample | Runtime rejects telemetry and requests stops; mission phase does not advance on the invalid snapshot |
| Rear wheel actuator rejects motion command | Runtime latches \`FAULT\`, records the failed move acknowledgement separately from the best-effort zero-speed acknowledgement, and does not advance the mission |
| Emergency-stop input becomes active | Mission/runtime latch \`FAULT\`; software stop and cassette hold requests are dispatched |

\`RuntimeStep.drive_stop_dispatch\` records the separate result for an explicit
best-effort zero-speed attempt after a runtime fault. A successful acknowledgement
means only that the adapter accepted the request; it does not prove the motors
stopped or the vehicle is mechanically safe.

## Current deterministic result

The nominal mission reaches \`COMPLETE\` after approximately **18.60 s of simulated
time**, using 931 runtime cycles at 20 ms. The audit checks all 33 telemetry
channels, 20 cassette output fields per complete cycle, and two wheel-actuator
outputs. All six nominal/fault scenarios pass.

For the nominal case, the supported-phase traction screen reports a peak
friction-ellipse utilization of approximately **0.231** (rear platform wheels)
and a minimum margin of approximately **0.769**. The maximum equivalent wheel
output torque is approximately **3.855 N.m** at the scenario wheel radius; no
output-torque ceiling is configured, so this is not a motor or gearbox margin.
No friction-ellipse violation or four-point support-equilibrium loss is
observed in these deterministic scenarios. The CSV retains each wheel's
normal load, generalized drive effort, utilization, margin and equivalent
output torque for every screened cycle, along with wrench reconstruction
residuals.

These are repeatable software-model results, not real-time performance claims,
measured friction values, or evidence of physical traction.

## Limitations and physical work still required

- No physical motor driver, encoder, IMU, load cell, height sensor, lock, brake,
  emergency-stop circuit, communication bus or vehicle is connected.
- The simulated Mecanum plant applies configured actuator lag and fixed wheel
  slip. It does not solve wheel-floor contact forces from the friction-ellipse
  results, enforce torque limits or model motor current.
- The support calculation is quasi-static. It does not model chassis flex,
  suspension dynamics, transient vertical load transfer, progressive load
  transfer through the lifting stroke or measured cassette compliance.
- The full candidate vehicle load is applied during the \`LIFTING\` phase as an
  idealized support assumption; actual contact and lifting progression are not
  represented.
- The allocator solves the minimum-norm dual of the ideal 45-degree Mecanum
  kinematic matrix. Its generalized force projections are not a resolved
  roller-contact force model. The audit's requested yaw moment is zero because
  vehicle yaw inertia is not established. Robot self-mass, measured drivetrain
  torque-speed curves, roller anisotropy, local floor conditions and transient
  normal-load dynamics remain omitted. The effective friction coefficients are
  placeholders, not measured floor/roller/tire data.
- Cassette deployment, height, contact and ground-support progression remain
  synthetic. Underbody clearance and parking-surface suitability are supplied
  as simulated flags rather than independently measured production inputs.
- Software stop requests and adapter acknowledgements are not safety-rated
  functions. Independent hardware E-stop, local motor watchdogs, safe power-loss
  behavior, measured brake/lock proof, hazard analysis and supervised low-energy
  physical validation remain mandatory before any real-vehicle test.
