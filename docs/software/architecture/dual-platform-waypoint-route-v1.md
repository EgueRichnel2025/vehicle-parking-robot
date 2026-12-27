# Dual-platform waypoint route and noisy plant v1

## Waypoint sequencing

`PoseWaypoint` names a planar target pose. `WaypointPathController` runs the targets in order and advances only after both position and heading tolerances are satisfied. It exposes `READY`, `RUNNING`, `COMPLETE` and latched `FAULT` states and retains the names of completed waypoints. A completed route keeps requesting a rate-limited zero command instead of re-acquiring the final target. A feedback fault is propagated to the route state and both platforms are commanded toward a coordinated stop.

Waypoint completion includes a settle condition. When the pose lies inside its deadband but the encoder-derived body speed or yaw rate remains above the configured thresholds, the tracker continues to request zero and waits for the platforms to settle. This avoids declaring arrival while residual movement remains.

## Simulation plant

`DualMecanumPlant` models two independent wheel assemblies. Each wheel rate follows a first-order response with a configurable actuator time constant; commands may be delayed by a number of sample periods; encoder readings receive seeded Gaussian noise; per-wheel slip ratios reduce ground-effective rolling speed without reducing motor-shaft encoder readings. The plant returns noisy encoder feedback, actual shaft rates and ground-truth planar poses.

The experiment `generate_compact_v2_noisy_multiwaypoint_route_v1.py` exercises four stages: forward approach, lateral alignment, heading alignment and final centering. It writes a per-platform trace to `simulation/results/compact_v2_noisy_multiwaypoint_route_v1.csv` and a scenario/results record to the matching JSON file.

## Current scenario outcome

With 20 ms sampling, 90 ms actuator time constant, 40 ms command delay, 0.002 rad/s encoder-noise standard deviation, and 1.5% front / 3.0% rear uniform wheel slip, the four-waypoint scenario completed in 7.82 simulated seconds. The final 30 samples exercise the post-route stop. The deterministic seed is recorded in the JSON report.

In that run the maximum front/rear wheel-odometry displacement disagreement remained approximately 0.000032 m, while the estimated-vs-ground-truth position errors reached approximately 0.0064 m (front) and 0.0129 m (rear). This is intentional evidence of an odometry limitation: motor-shaft encoders observe wheel rotation, not the ground-relative distance when a tire slips. Common-mode slip can affect both platforms without tripping a disagreement monitor. Independent localization (for example external visual/marker localization or an appropriately fused inertial/ground-motion source) is needed to detect and correct it.

## Limitations

- The plant is a software integration model, not a calibrated tire model, vehicle dynamics simulation, collision model or proof of physical stopping distance.
- First-order actuator lag and sample-quantized command delay are simplified. Torque/current saturation, motor voltage, gearbox compliance, thermal effects, load transfer, contact patch dynamics and friction transients are absent.
- Encoder noise is independent Gaussian noise. Quantization, dropped pulses, timestamp jitter, wheel diameter error and calibration drift are not modeled.
- Slip is a prescribed multiplicative wheel-speed loss; it is not solved from friction, normal load, steering geometry or vehicle dynamics.
- Differential wheel odometry disagreement can be monitored, but equal/common-mode slip cannot be identified from shaft encoders alone.
- Scenario gains, rate limits, slip ratios and thresholds are illustrative and are not validated physical operating limits.
- No hardware deployment, vehicle lifting or parking safety claim follows from these tests.
