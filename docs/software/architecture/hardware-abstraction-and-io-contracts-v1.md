# Hardware abstraction and I/O contracts V1

## Purpose and release boundary

This package defines the software boundary between the existing simulation-first control stack and future device-specific adapters. It deliberately specifies **interfaces and data contracts only**. It does not select a motor controller, actuator, sensor, fieldbus, connector, pinout, network protocol, safety PLC or embedded computer. No physical hardware implementation is included, and this work is not permission to connect the current mission controller to a vehicle.

The new package is `src/hardware/`:

- `contracts.py`: immutable command, acknowledgement and sensor-reading value types;
- `ports.py`: structural Python protocols for actuator, sensor, clock and paired-platform transport interfaces;
- `gateway.py`: paired-wheel and four-cassette command gateways, plus a reusable telemetry freshness gate;
- `telemetry.py`: complete sensor collection and conversion into the existing `MissionFeedback` / `LiftSensors` input models.

The package does not import optional simulation, CAD, perception or physics dependencies. It also does not own trajectory planning, localization, lift sequencing or mission decisions.

## Units and coordinate conventions

| Signal | Contract representation | Unit / convention |
| --- | --- | --- |
| Wheel speed | Existing `WheelSpeeds` | rad/s, FL/FR/RL/RR order |
| IMU yaw rate | `ImuSample.gyro_z_rad_s` | rad/s, positive counter-clockwise by the mobility convention |
| IMU planar acceleration | `accel_x_m_s2`, `accel_y_m_s2` | m/s², platform body axes |
| External planar pose | `ExternalPoseSample` | x/y in metres, yaw in radians |
| Cassette travel command / measurement | `set_height_mm`, `read_heights_mm` | mm, matching the existing lift supervisor |
| Cassette load measurement | `read_loads_n` | N |
| Boolean states | deployment, lock, brake, E-stop, ground support | `bool`, with source validity and timestamp carried separately |
| All timestamps | `*_at_s` | monotonic seconds from one agreed clock domain |

Any device adapter that uses encoder counts, degrees, millivolts, raw ADC values or another native representation must perform calibration and conversion at the adapter boundary. It must document scale, sign, offset, resolution, calibration identity and uncertainty. No motor polarity or physical axis sign is inferred by these interfaces.

## Command identity and acknowledgements

Every actuator request is wrapped in `ActuatorCommand[T]` with a `CommandHeader`:

- `sequence`: strictly increasing within an armed command epoch;
- `epoch`: separates one command session from older or delayed traffic;
- `issued_at_s`: monotonic issue time;
- `expires_at_s`: deadline after which the command must be rejected.

`CommandAcknowledgement` echoes sequence and epoch and reports whether the adapter accepted the request. An acknowledgement confirms receipt/acceptance only. It is not proof that a motor moved, a brake applied, a lock engaged, a cassette reached a height or the mechanism is mechanically safe. Those conditions require independent feedback channels.

The paired wheel gateway checks the caller's explicit `drive_permit`, front/rear body-twist agreement, epoch, sequence, issue age and expiry before it writes either wheel command. It then checks both acknowledgements for acceptance, matching identity and a valid acknowledgement time. An adapter exception or missing/rejected/mismatched acknowledgement latches that gateway instance in a fault state; subsequent writes are refused. A failed dispatch consumes its sequence so an ambiguous command cannot be replayed.

The two platform writes are **not atomic**. One platform may accept a command while the other rejects it or loses communication. The gateway reports this as a fault but cannot roll back a command already accepted by the other platform. Device-specific local command expiry, motor-driver watchdogs, paired-motion supervision and a separately engineered stop strategy remain mandatory. The gateway does not synthesize an emergency stop.

## Sensor validity and freshness

Every sensor sample is represented by `TimedReading[T]`:

- `value`: typed measurement or state;
- `sequence`: nonnegative source sequence;
- `captured_at_s`: timestamp from the agreed monotonic clock domain;
- `valid`: adapter's validity flag (for example, CRC, self-diagnostic, range or calibration checks passed).

The `FeedbackFreshnessGate` is configured with the complete set of required channel names and a default maximum age; individual channels may override that age when sensor rates differ. It returns unhealthy when a required channel is missing, invalid, future-dated, stale, has a sequence rollback or has a timestamp rollback. Re-reading the same sample is permitted while it remains fresh; a lower sequence or earlier source timestamp is not. The gate is a reusable freshness check, not a complete sensor plausibility, redundancy, voting or safety function. Integrators must define the required channel set and suitable age limits from verified sensor rates and system timing.

Per-cassette maps use `CassetteId` (`FL`, `FR`, `RL`, `RR`). The physical integration must preserve the distinction between tyre/cassette contact, ground support beneath the vehicle and load transfer; one boolean must not be reused to imply another condition.

## Port inventory

| Protocol | Responsibility |
| --- | --- |
| `WheelActuatorPort` | Write one platform's four signed wheel angular speeds |
| `LiftActuatorPort` | Command one cassette height in mm |
| `CassetteDeploymentPort` | Deploy or retract one cassette |
| `CassetteMotionStopPort` | Request a controlled software stop for one cassette axis |
| `MechanicalLockActuatorPort` | Request mechanical lock engagement/release |
| `HoldingBrakeActuatorPort` | Request holding-brake application/release |
| `WheelEncoderPort` | Read four wheel angular speeds per platform |
| `ImuPort` | Read gyro-z and planar acceleration |
| `ExternalPosePort` | Read an externally referenced planar pose |
| `LoadSensorPort` / `HeightSensorPort` | Read per-cassette force and height |
| `CassetteDeploymentFeedbackPort` / `CassetteContactSensorPort` | Independently report deployment and tyre-contact states |
| `MechanicalLockFeedbackPort` / `BrakeFeedbackPort` | Independently report lock and brake states |
| `EmergencyStopInputPort` | Read the emergency-stop chain state |
| `GroundSupportSensorPort` | Report independent ground-support confirmation |
| `PlatformLinkTransportPort` | Send and receive typed paired-platform heartbeat packets |
| `MonotonicClockPort` | Provide the clock used for command and sensor timing |

These are structural protocols: an adapter implements the required methods without inheriting from project classes. The protocols define the minimum software shape; device-specific diagnostics, configuration, calibration, reconnect behavior, watchdog semantics and fault codes still need adapter-level specifications.


## Four-cassette output gateway

`FourCassetteActuatorGateway` accepts the per-wheel output mapping already produced by `LiftSupervisor.commands`. It validates all four cassette keys and the complete output set (`deploy`, `lift_mm`, `lock`, `hold_brake`, `stop`) before issuing any write. It then routes five independently acknowledged outputs to each cassette, for 20 actuator writes per accepted update, all carrying the same command sequence, epoch and expiry. The millimetre height setpoint is preserved without hidden unit conversion.

A missing/extra cassette, missing output field, wrong boolean type, negative/non-finite height, stale command, sequence rollback or epoch mismatch is rejected before I/O. A driver exception or invalid/rejected acknowledgement latches the gateway and blocks later updates. On a failure after I/O begins, it attempts a compensating `stop=True` request to all four cassette axes using a fresh sequence, then latches. Those four stop writes are best-effort only; they cannot undo a previously accepted output or guarantee a physical stop. The `stop` port is a software motion-stop interface, not a hardware emergency-stop function. The five output streams are not atomic, and local device-side expiry/watchdogs remain necessary.

The gateway intentionally preserves the lift supervisor's lock and deployment requests on faults; it does not invent a retract command, unlock a mechanism, release a brake or lower a load as a generic recovery action.

## Mission telemetry collector

`MissionTelemetryCollector` composes a `MissionTelemetryPorts` bundle and samples:

- front and rear four-wheel encoder speeds;
- IMU yaw rate and planar acceleration;
- externally referenced x/y/yaw pose;
- per-cassette load, height, deployment, tyre contact, mechanical lock, brake and ground-support signals;
- emergency-stop-chain state and front/rear link packets.

The current collector requires 33 fresh sensor channels: five platform-level channels (two encoder streams, IMU, external pose and E-stop) and seven signals for each of the four cassettes. Link packet tuples are passed to the existing paired-link supervisor; an empty tuple is not treated as a fresh heartbeat. All required sensor channels must have a valid `TimedReading`, finite/type-correct data, monotonic sequence/timestamp metadata and an age within their configured limit.

Only a complete valid sample creates `MissionFeedback`. On a missing port result, exception, invalid sample, stale timestamp, sequence/timestamp rollback, wrong per-cassette key or invalid value, the collector returns `feedback=None` with reasons. The caller must not pass an old cached `MissionFeedback` to `VehicleMissionSupervisor` as a substitute; it must hold/stop the system through the separately designed output path until fresh data is restored and the subsystem/mission recovery procedure has been followed.

`TelemetryCollectionResult.healthy` describes telemetry integrity and completeness only. A valid active E-stop is intentionally preserved as `feedback.lift_sensors.emergency_stop=True`; in that case telemetry can be healthy while the machine must stop. A healthy telemetry snapshot is not, by itself, a motion permit or preflight clearance. Independent `insertion_clearance_verified` and `parking_surface_verified` flags remain caller-owned evidence and are passed through unchanged.

The collector maps the validated values into the existing `MissionFeedback` and `LiftSensors` models; it does not alter mission logic. Deployment, contact, lock, brake, load, height and ground-support signals remain distinct. Brake-applied is true only when all four brake feedback channels report true.

## Integration rules

1. Keep device drivers outside the control algorithms. Control code consumes typed contracts, not serial packets, GPIO numbers or vendor SDK objects.
2. Do not mix wall-clock and monotonic timestamps. Establish one clock domain, quantify synchronization error between controllers and reject unsynchronized time sources.
3. Reject missing, invalid, stale, future-dated or sequence-regressing critical feedback. Never replace a missing signal with a nominal value.
4. Keep independent confirmation for wheel motion, brake state, mechanical lock state, ground support, cassette height and load. An actuator acknowledgement is not sensor feedback.
5. Make units and sign conversions explicit and test them against measured hardware. In particular, wheel roller hand, motor polarity and encoder sign remain unverified for the current design.
6. Each motor driver/controller must enforce its own command timeout and safe local behavior on lost host communication or power. The host process is not a substitute for an embedded watchdog.
7. The physical emergency-stop chain must be independent of this Python gateway and mission supervisor. Software E-stop telemetry is observation, not the E-stop safety function.
8. Before any powered test, complete a hazard analysis, validate load paths and ratings, prove brake/lock behavior, verify stopping distance and communication failure response, and perform staged supervised tests without a vehicle before any vehicle-support test.

## Validation

Run the contract and dependency-boundary tests:

```bash
python3 -m pytest -q tests/test_hardware_contracts.py tests/test_hardware_cassette_and_telemetry.py tests/test_cassette_telemetry_io_audit.py tests/test_package_boundaries.py
```

The tests use fake clocks, actuators and sensors. They cover metadata validation, protocol conformance, per-channel freshness, sequence/timestamp rollback, paired wheel routing, four-cassette output routing, best-effort stop requests, telemetry assembly, malformed/missing/stale sensor data, active E-stop propagation, rejected acknowledgements and adapter exceptions. They are software contract tests only; they do not validate timing, current limits, braking, actuator travel or physical safety.

Run the deterministic boundary audit:

```bash
python3 simulation/experiments/mobility/audit_hardware_io_contracts_v1.py
```

It writes `simulation/results/hardware_io_contracts_v1.csv` and `.json` for nominal paired writes, missing permit, stale feedback, rear-actuator rejection/latching and expired commands. The fake-HAL report is not a hardware-in-the-loop result.

Run the cassette/telemetry audit:

```bash
python3 simulation/experiments/mobility/audit_cassette_telemetry_io_v1.py
```

It writes `simulation/results/cassette_telemetry_io_v1.csv` and `.json` for 20-output normal dispatch, failed-output stop requests, complete 33-channel telemetry, stale-height rejection and active E-stop propagation. This is also a deterministic fake-HAL result, not a hardware-in-the-loop result.

## Not yet implemented

- A real motor-controller, encoder, IMU, load-cell, height-sensor, brake or lock driver;
- Real hardware adapters implementing the cassette-output and telemetry ports;
- A mission runtime/bridge that owns collection timing, calls `VehicleMissionSupervisor`, forwards the drive and cassette outputs and reacts to invalid telemetry without replaying old feedback;
- A hardware watchdog, E-stop circuit, redundant sensing strategy or safety-rated controller;
- Measured device rates, time synchronization tolerances, calibration records, fault-code maps or electrical interfaces;
- Hardware-in-the-loop tests or any physical validation.

These remain explicit next integration tasks. No claim of physical readiness or functional safety is made by V1.
