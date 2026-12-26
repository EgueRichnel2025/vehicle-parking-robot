# Dual-platform pose tracking v1

## Scope

This layer closes the software feedback loop from a shared planar pose target to the two Mecanum platform wheel commands. `MecanumPoseController` computes world-frame proportional position correction, rotates it into the current body frame, and applies a Euclidean translational speed cap plus an independent yaw-rate cap. Position and heading tolerances jointly define waypoint completion. Heading error is wrapped to the shortest signed rotation.

`DualPlatformTrajectoryController` evaluates the pair's odometry, averages their poses for the common target controller, and sends the same desired body twist through the existing per-platform acceleration and wheel-speed limiters. Pair odometry is monitored against configurable position, heading, translational-twist and yaw-rate disagreement thresholds. Missing encoder feedback or an exceeded threshold latches a fault. Subsequent commands request zero twist from both platforms, allowing their existing rate limiters to decelerate both sides. The fault cannot be cleared without an explicit `feedback_verified=True` acknowledgement.

## Validation

The tests cover body/world coordinate conversion, linear and angular saturation, wrapped heading error, deadband completion, waypoint convergence with synthetic encoder feedback, pair command matching, excessive drift, missing feedback, coordinated ramp-down and latched-fault reset gating.

## Important limitations

- Encoder feedback in the convergence test is ideal synthetic feedback derived from issued wheel commands. It does not model motor lag, quantization, noise, wheel slip, backlash, missed counts or load-dependent effects.
- Both platforms are treated as sharing body axes and a common local pose origin. Real installation offsets and calibration must be measured and represented before physical use.
- This is waypoint pose regulation, not time-parameterized trajectory generation, obstacle avoidance, localization fusion or a certified safety controller.
- Fault handling commands a bounded deceleration through the software limiter; it is not an independent hardware emergency-stop circuit and does not prove stopping distance.
- Gains, speed caps, tolerances and pair-disagreement thresholds are illustrative software parameters, not validated vehicle or actuator limits.
- The mechanical, traction, braking, motor-polarity and encoder installation assumptions remain unverified on hardware. Do not connect this reference controller to a vehicle or lift a vehicle on the basis of these simulations.
