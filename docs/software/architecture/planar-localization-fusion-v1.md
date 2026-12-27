# Planar localization fusion v1

## State and measurements

`PlanarLocalizationFilter` implements a compact four-state EKF-style estimator:

- world position `x`, `y`;
- wrapped planar heading `yaw`;
- IMU z-gyro bias.

The prediction step combines the average front/rear Mecanum wheel-derived body translation with the IMU yaw rate after subtracting the current gyro-bias estimate. When IMU data is absent, wheel-derived yaw rate is used as a fallback. The state covariance is propagated with a first-order Jacobian and configurable process-noise terms; accepted pose updates use the Joseph covariance form for improved numerical stability.

The initial pose and external reference must use the same calibrated world frame and units. An optional external planar pose provides absolute x/y/heading corrections. The filter wraps heading innovations across the ±π boundary and computes a normalized innovation squared (NIS). Measurements above the configured gate are rejected to avoid allowing an implausible position jump to corrupt the estimate. Accepted measurements also make the gyro bias observable over repeated heading corrections.

`DualPlatformTrajectoryController` accepts an optional localization filter. Without it, the controller retains its prior wheel-odometry midpoint fallback. With it, the fused pose is used as the feedback pose for waypoint tracking; average wheel twist remains the short-horizon motion input and the existing pair-disagreement monitor remains active.

## Simulation sensors

`DualMecanumPlant` now also supplies a shared body IMU yaw-rate sample and an external planar pose sample at the midpoint of the two platform ground-truth poses. Both sensor models support bias, Gaussian noise and stochastic dropout. The fixed random seed makes tests and scenario output reproducible.

The experiment `generate_compact_v2_localized_multiwaypoint_route_v2.py` executes the four waypoint route with:

- first-order wheel actuator lag and delayed commands;
- wheel encoder noise and unequal front/rear slip;
- IMU gyro bias/noise/dropout;
- external pose noise/dropout;
- online gyro-bias estimation and external-pose innovation gating.

## Current scenario result

With the deterministic seed in the JSON result, all four waypoints were completed in 7.98 simulated seconds. The estimator recovered the configured 0.018 rad/s gyro bias as approximately 0.01783 rad/s. The final fused position error to the midpoint ground truth was approximately 1.95 mm, compared with approximately 9.94 mm for the averaged wheel odometry. The fused heading error was approximately 0.00112 rad. In this run, all 394 available external pose samples were accepted; the IMU was available for 424 samples.

These are results for the stated synthetic plant and sensor noise, not expected real-world accuracy guarantees.

## Limitations and safety

- The external pose is synthesized from simulator ground truth. It represents the role of a camera/marker/localization reference; it is not a real camera, GNSS, UWB or motion-capture driver.
- Sensor samples are treated as time-aligned at the same simulation interval. Real timestamp synchronization, latency compensation, coordinate-frame calibration and covariance identification are not implemented.
- The EKF model is planar and omits roll, pitch, vertical motion, wheel-radius calibration, full inertial acceleration, gravity compensation and IMU lever-arm effects.
- The filter assumes a configured process-noise model. Incorrect covariance tuning can lead to overconfidence or excessive external measurement rejection.
- The external reference is required to constrain common-mode slip and long-term position drift. The wheel/IMU pair alone cannot recover absolute planar position under unknown slip.
- No hardware estimator, real sensor driver, collision avoidance or certified safety functionality is implied. The model is not approved for controlling a real vehicle or lifting a vehicle.
