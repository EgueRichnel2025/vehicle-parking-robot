# Vehicle mission supervision V1

## Purpose and boundary

`VehicleMissionSupervisor` coordinates the existing paired-platform trajectory controller, dual-link synchronisation supervisor, fused-localization health monitor, waypoint paths and four-cassette `LiftSupervisor`. It owns only the high-level sequence and permissions; it does not replace the subsystem controllers.

This is a simulation/reference architecture. It is not an autonomous vehicle-lifting release, safety-rated controller, physical validation or permission to test under a real vehicle.

## Mission phases

| Phase | Owned action | Transition condition |
| --- | --- | --- |
| `STANDBY` | Hold both drives; wait for explicit mission start | `start(preflight_verified=True)` and lift `IDLE` or `RETRACTED` |
| `APPROACH` | Run the approach waypoint path | Path complete; all four lift cassettes verified retracted |
| `INSERT` | Run the underbody insertion path | Path complete; cassettes remain retracted |
| `VERIFY_INSERTION` | Hold both drives | Independent `insertion_clearance_verified` flag is true |
| `LIFTING` | Run cassette deployment, contact, lift, verify and mechanical lock sequence | All four cassettes in `READY`, locks and load checks valid, navigation and link health healthy |
| `TRANSPORT` | Run the loaded-vehicle path | Lift remains continuously `READY`; height, contact, load, brake and lock checks stay valid; path complete |
| `WAIT_FOR_PARKING_SURFACE` | Hold the vehicle and retain locks | Independent `parking_surface_verified` flag is true |
| `LOWERING` | Unlock, lower, confirm ground support and load transfer, then retract cassettes | All four cassettes report `RETRACTED` and vehicle ground support remains confirmed |
| `EGRESS` | Move the now-unloaded platforms clear of the vehicle | Egress path complete and cassette retraction remains verified |
| `COMPLETE` | Hold both drives | Terminal state |
| `FAULT` | Latch mission, revoke drive permit, request coordinated software stop and preserve lift lock/deployment commands | No automatic mission-level reset; physical inspection and subsystem recovery are required |

Each movement phase uses a distinct `WaypointPathController`, and all four paths must share the same `DualPlatformTrajectoryController`. The mission requires fused localization with health monitoring and paired-platform communication supervision. Motion is inhibited unless both monitors are `HEALTHY`.

## Lift cycle completion and protections

The lift supervisor now implements the full lifecycle:

`IDLE -> DEPLOY -> CONTACT -> LIFT -> VERIFY -> LOCK -> READY -> LOWER -> RETRACT -> RETRACTED`.

Before permitting loaded transport, `READY` continuously rechecks height validity and spread, load range, all four tyre contacts, mechanical locks and the holding brake. During lowering, the lower target is not issued until all mechanical locks report released. A per-cassette progress watchdog detects a stalled axis; deployment (3 s), contact acquisition (3 s), lock engagement (1 s), total lowering (15 s), lock release (0.5 s), per-cassette lowering stall (0.8 s) and retraction (3 s) timeouts prevent indefinite waiting under the default configuration. Retraction requires all four ground-support flags and low cassette loads to remain valid. A fault stops motion and applies hold brakes without issuing a generic retract command; deployment state, lift targets and mechanical-lock hold commands are preserved.

The `Sensors` model includes `ground_support_confirmed` as a distinct signal from cassette-to-tyre `contact`. The two signals must not be conflated in a physical integration.

## Interlocks and evidence ownership

The approach and egress permission checks also require all lift height/load sensors valid, all modules retracted, all cassette loads below the release threshold, all mechanical locks reported disengaged, and holding brakes applied. The mission does not infer underbody clearance from odometry. The caller must provide `insertion_clearance_verified` only after an independent clearance method has passed. Likewise, `parking_surface_verified` is a separate confirmation that the destination surface is suitable for lowering. `preflight_verified` is an explicit external authorization flag, not a generated safety decision.

Motion health requires both the localization health monitor and paired communication synchronisation supervisor to be healthy. A localization/communication degradation holds both requested commands at zero at the mission layer; a subsystem fault latches the mission. A lift lock, contact, load, brake or height fault during loaded transport also latches the mission. The mission-level reset method intentionally does not re-arm automatically: a new mission object may only be created after physical inspection and separate subsystem recovery.

## Deterministic audit

Run:

```bash
python3 simulation/experiments/mobility/audit_compact_v2_vehicle_mission_v1.py
```

Outputs:

- `simulation/results/compact_v2_vehicle_mission_v1.csv`
- `simulation/results/compact_v2_vehicle_mission_v1.json`

Scenarios:

- `nominal_full_mission`: approach, insert, clearance gate, four-cassette lift and lock, transport, parking-surface gate, lower, ground support, retraction and egress;
- `lift_lock_loss_during_transport`: one mechanical-lock feedback is removed during loaded transport; `READY` is lost, the mission latches `FAULT`, drive permission is revoked and all other reported lock commands are preserved;
- `rear_link_loss_during_transport`: rear communication is removed while loaded; command-sequence divergence faults the pair and mission.

The audit supplies idealized synthetic lift sensor motion, insertion clearance and parking-surface flags, simulated link packets, a planar Mecanum plant, synthetic IMU and external pose references. Its cycle duration and fault times are simulation results only.

## Physical integration still required

Before any hardware use, the design needs validated mechanical load paths, actual cassette/actuator sizing, measured load cells and height sensors, independent lock-state feedback, brake proof, ground-contact detection, vehicle support and clearance sensing, local motor-driver watchdogs, hardware emergency stop, safe power-loss behavior, measured stopping distance, verified communications and controller timing, fault injection on the actual hardware, a hazard analysis, and supervised low-energy tests. The CAD and software studies to date do not demonstrate safe vehicle lifting or transport.
