# Vehicle mission runtime closed-loop audit V1

## Purpose

This audit exercises the full software chain in one deterministic closed loop:

`fake sensor ports -> MissionTelemetryCollector -> VehicleMissionRuntime -> VehicleMissionSupervisor -> actuator gateways -> fake actuator ports`,

with acknowledged wheel commands applied to the planar dual-Mecanum simulation
plant and subsequent plant measurements fed back through the telemetry ports.
The fake cassette load channels now use the separate four-point quasi-static
support model at a 1,268.5 kg illustrative mass point, with the historical 60%
front-load and 0.55 m CG-height assumptions. Deployment, height, contact and
ground-support progression remain explicit synthetic fixtures. The closed-loop
audit does not yet feed its runtime acceleration back into the support model.

## Reproduction

From the repository root:

```bash
python3 simulation/experiments/mobility/audit_hardware_runtime_closed_loop_v1.py
python3 -m pytest tests/test_hardware_runtime_closed_loop_audit.py -q
```

The audit writes:

- `simulation/results/hardware_runtime_closed_loop_v1.csv` — per-cycle runtime,
  mission, telemetry, command acknowledgement and pose evidence;
- `simulation/results/hardware_runtime_closed_loop_v1.json` — scenario summaries,
  phase transitions and limitations.

## Scenarios

| Scenario | Expected result |
| --- | --- |
| Nominal complete mission | Runtime stays `RUNNING`; mission reaches `COMPLETE`; lift ends `RETRACTED` |
| Cassette lock feedback loss during transport | Mission and runtime latch `FAULT`; lock-hold commands remain asserted |
| Rear communication loss during transport | Synchronisation monitor faults; mission/runtime latch `FAULT` |
| Stale rear-right height sample | Runtime rejects telemetry and requests stops; mission phase does not advance on the invalid snapshot |
| Rear wheel actuator rejects motion command | Runtime latches `FAULT`, records the failed move acknowledgement separately from the best-effort zero-speed acknowledgement, and does not advance the mission |
| Emergency-stop input becomes active | Mission/runtime latch `FAULT`; software stop and cassette hold requests are dispatched |

`RuntimeStep.drive_stop_dispatch` records the separate result for an explicit
best-effort zero-speed attempt after a runtime fault. A successful acknowledgement
means only that the adapter accepted the request; it does not prove the motors
stopped or the vehicle is mechanically safe.

## Current deterministic result

The nominal mission reaches `COMPLETE` after approximately **18.60 s of simulated
time**, using 931 runtime cycles at 20 ms. The audit checks all 33 telemetry
channels, 20 cassette output fields per complete cycle, and two wheel-actuator
outputs. The five injected-fault cases all produce their expected latched runtime
or mission state and acknowledged paired zero-speed requests in the fake adapter.

These are repeatable software-model results, not real-time performance claims.

## Limitations and physical work still required

- No physical motor driver, encoder, IMU, load cell, height sensor, lock, brake,
  emergency-stop circuit, communication bus or vehicle is connected.
- The simulated Mecanum plant is unloaded. It does not establish traction,
  stopping distance, current limits, structural deflection or behavior while
  supporting a vehicle.
- Cassette deployment, contact, height, ground support and brake feedback are
  synthetic. Load values come from the separate static four-support sensitivity
  model but are not dynamically coupled to simulated acceleration.
- Underbody clearance and parking-surface suitability are supplied as explicit
  simulated flags rather than independently measured production inputs.
- Software stop requests and adapter acknowledgements are not safety-rated
  functions. Independent hardware E-stop, local motor watchdogs, safe power-loss
  behavior, measured brake/lock proof, hazard analysis and supervised low-energy
  physical validation remain mandatory before any real-vehicle test.
