# Localization health supervision v1

## Decision model

`LocalizationHealthMonitor` evaluates every localization update and reports one of three levels:

- `HEALTHY`: the configured freshness, covariance and consistency checks are within limits; full requested speed is allowed.
- `DEGRADED`: a noncritical source is stale, external pose updates are being rejected, the gyro bias is unusually high, or pose uncertainty is elevated. The trajectory controller scales the commanded translational and angular twist by the configured factor (default 0.5) while wheel odometry remains available.
- `FAULT`: the absolute pose reference is lost beyond its timeout, repeated external measurements exceed the rejection streak, or position/heading uncertainty exceeds a hard limit. The trajectory controller latches the fault and requests a coordinated rate-limited stop for both platforms.

A single IMU outage does not immediately stop the route: wheel-derived yaw rate is the fallback while an external absolute reference remains healthy. A sustained loss of the absolute reference is more serious because wheel odometry cannot observe common-mode wheel slip or bound long-term world-position drift.

## Default illustrative thresholds

| Supervision rule | Threshold | Response |
| --- | ---: | --- |
| IMU age | 0.20 s | Degraded |
| External pose age | 0.75 s | Degraded |
| External pose age | 1.80 s | Fault |
| Consecutive rejected external poses | 3 | Degraded |
| Consecutive rejected external poses | 8 | Fault |
| Position standard deviation | 0.05 m | Degraded |
| Position standard deviation | 0.15 m | Fault |
| Heading standard deviation | 0.10 rad | Degraded |
| Heading standard deviation | 0.30 rad | Fault |
| Absolute estimated gyro bias | 0.08 rad/s | Degraded |
| Degraded speed scale | 0.50 | Half commanded twist |

These values are software defaults for exercising the decision logic. They are not validated safety limits and must be replaced using sensor characterization, stopping-distance measurements and a system-level hazard analysis.

## Fault injection experiment

`audit_compact_v2_localization_fault_response_v1.py` injects repeatable sensor availability windows into the dual-platform Mecanum plant:

1. IMU-only outage from 1.0 to 2.0 simulated seconds: the route enters degraded mode after the configured freshness timeout, continues at half commanded twist, returns to healthy when the IMU resumes, and completes all four waypoints.
2. External absolute-pose outage from 1.0 seconds onward: the controller enters degraded mode after the grace period and reaches a latched fault at approximately 1.78 simulated seconds; the waypoint route enters `FAULT` and both platforms receive a coordinated zero-twist request through their rate limiters.

The test suite verifies these transitions, persistent sensor outage/recovery, repeated external-pose rejection, uncertainty escalation, fault latching, verified fault reset and resumption of the unfinished waypoint route.

## Reset behavior

A fault cannot be reset without explicit `feedback_verified=True`. Reset preserves the current world pose estimate while resetting covariance and gyro-bias state. The health monitor restarts in `DEGRADED` while it waits for fresh sensor samples; it returns to `HEALTHY` only after valid sensor data and covariance checks are observed. The waypoint path retains its completed waypoints and resumes at the unfinished waypoint after verified reset.

## Limitations and safety

- Freshness is measured using update intervals; real sensor timestamps, message transport delays, clock synchronization and stale-message queues are not yet modeled.
- The external pose remains a synthetic simulator reference, not an actual camera, UWB, GNSS or motion-capture driver.
- The plant's outage switch injects clean data unavailability. It does not emulate sensor brownout, corrupted packets, frozen timestamps, stuck-at values, vibration, thermal faults or internal IMU saturation. Outlier rejection is tested separately.
- Covariance thresholds and timeout settings are illustrative and require calibration and safety validation.
- A software stop request is not a certified emergency stop. A real vehicle requires independent hardware safety circuits, verified braking, measured stopping distance, fault containment and a validated mechanism preventing unsafe lift or travel.
- No physical deployment, vehicle lifting, parking safety or certified functional-safety claim follows from these simulations.
