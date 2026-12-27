# Dual-platform communication synchronisation V1

## Scope

This software layer supervises two independently driven Mecanum platforms that are expected to execute one shared motion mission. It adds communication freshness, command acknowledgement sequencing, command-epoch handling, relative-motion checks, coordinated software fault handling and an injectable transport model.

It is a simulation/reference implementation. It is not a validated protocol, certified safety function, hardware watchdog, emergency-stop circuit or proof that the physical platforms can stop safely.

## Command and feedback flow

1. `DualPlatformTrajectoryController` generates one paired drive request. Each update is associated with a monotonically increasing command sequence in the transport experiment and a command epoch.
2. `DualPlatformLinkEmulator` maintains an independent queue for the front and rear links. Each queue can have latency, bounded delivery jitter, random packet loss and duplicate delivery. Link availability can also be removed persistently. Jitter can reorder deliveries.
3. A delivered `PlatformLinkPacket` identifies the platform, heartbeat sequence, latest command sequence accepted by that side, command epoch and send time. Fresh heartbeats do not hide a frozen command acknowledgement: command sequence progress has its own age threshold. The simulated actuator plant applies the most recent command packet delivered to each side; it does not apply the controller's newest paired command directly.
4. `DualPlatformSyncSupervisor` compares the two heartbeat ages and accepted command sequences, rejects repeated/reordered packets, checks command epochs and optionally consumes the paired odometry disagreement metrics.
5. `DualPlatformTrajectoryController` reduces both requested commands by the configured degraded factor or latches a coordinated stop on a synchronisation fault. `WaypointPathController` will not mark a waypoint complete while the synchronisation monitor is degraded or faulted.

The communication emulator models sequence acknowledgements, not actuator current, torque, motor-driver state or independently measured execution. The separate wheel plant provides a simplified motion response only.

## Default supervision thresholds

| Signal | DEGRADED | FAULT |
| --- | ---: | ---: |
| Heartbeat age | 0.15 s | 0.45 s |
| Command acknowledgement progress age | 0.15 s | 0.45 s |
| Accepted command sequence skew | > 2 | >= 6 |
| Repeated / reordered packet streak | >= 3 | >= 8 |
| Relative translation disagreement | > 25 mm | >= 80 mm |
| Relative heading disagreement | > 0.04 rad | >= 0.12 rad |
| Relative planar twist disagreement | > 0.05 m/s | >= 0.16 m/s |
| Relative yaw-rate disagreement | > 0.06 rad/s | >= 0.18 rad/s |

The thresholds are illustrative software defaults. The experiment overrides some thresholds to make its deterministic scenarios measurable. They must not be reused as hardware limits without measured timing, geometry, stopping-distance, hazard and sensor evidence.

## State behavior

- **Startup:** the supervisor begins degraded and allows a heartbeat grace period measured from the current command epoch. A delayed first packet therefore does not immediately cause a fault.
- **HEALTHY:** both sides are fresh, command acknowledgements are sufficiently aligned and available relative-motion checks are below degraded thresholds.
- **DEGRADED:** commands to both platforms are uniformly scaled (default 0.5). A waypoint cannot be committed until synchronisation is healthy again. Five consecutive healthy samples are required to clear a degraded state by default.
- **FAULT:** the fault is latched. The trajectory controller requests a bounded coordinated deceleration for both sides and the waypoint path stops. This software request cannot reach a disconnected platform; a local hardware watchdog and independent emergency stop remain necessary.
- **Re-arm:** `reset_fault` requires explicit `feedback_verified=True` and a strictly newer `new_command_epoch`. Packet history is cleared and the supervisor returns to degraded while waiting for both new-epoch heartbeats. Packets still in flight from an older epoch are silently discarded; a packet claiming a future epoch is a fault. Reconnection alone never clears the latched fault.

The controller does not claim physical verification merely because the caller sets `feedback_verified=True`; the caller must implement the real inspection and interlock procedure outside this reference code.

## Deterministic simulation audit

Run:

```bash
python3 simulation/experiments/mobility/audit_compact_v2_dual_platform_link_sync_v1.py
```

The audit writes:

- `simulation/results/compact_v2_dual_platform_link_sync_v1.csv`
- `simulation/results/compact_v2_dual_platform_link_sync_v1.json`

Cases:

- **nominal:** matched links, all three route waypoints completed;
- **rear_link_delayed:** rear command delivery is delayed by 120 ms, producing a persistent six-sequence skew. Both commands are degraded to 50%; even when the first target enters its tracking tolerance, waypoint progression remains blocked until synchronisation is healthy;
- **rear_link_outage_rearm:** the rear link is removed, a fault is latched, and a simulated local 150 ms command-age watchdog zeros that disconnected side. After the rear link and synthetic encoder feedback return, the route remains faulted until the experiment performs an explicit reset into a new command epoch. The route then resumes.

The local 150 ms command-age watchdog is only an assumed simulation behavior; no hardware watchdog has been implemented or verified. The simulation uses an idealized planar Mecanum plant and deterministic pseudo-random transport. It does not model radio interference, a specific CAN/Ethernet stack, clock drift, queue saturation, firmware scheduling, electrical faults, actuator thermal limits or a real vehicle load.

## Hardware work still required

Before physical operation, the design needs a selected and measured communication architecture, monotonic clock/sequence behavior, controller-side stale-command rejection, command watchdogs local to each platform, a hardwired emergency-stop path, defined safe states on power or link loss, verified braking and stopping distances, sensor and encoder plausibility checks, fault-injection tests on the actual controllers, and a hazard analysis. Neither this simulation nor its thresholds release the mechanism for vehicle lifting or movement.
