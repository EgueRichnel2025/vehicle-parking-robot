# Compact V2 — dual-actuator sidecar vehicle integration screen (V1)

**Decision:** reject the current external sidecar package for the existing vehicle envelope.  
**Scope:** one representative front-left arm in the complete Compact V2 proxy scene.

## Why this screen exists

The standalone one-arm mock-up demonstrated the ideal kinematic sequence for two independent drives: a root-fixed Stage-1 screw and a second screw/motor carried by Stage 1. Before developing detailed components, the sidecar envelopes were inserted into the complete robot scene using the actual front-left arm beam datum and yaw-root transform.

This is a packaging rejection screen, not a final mechanical design review. The scene keeps the original root beam and V2 telescope geometry; only the dual-actuator envelope components are added.

## Full-scene placement

The actual front-left beam datum places the root of the sidecar at approximately:

- X = −1156 mm
- Y = −133 mm
- Z = 147.5 mm

The sidecar's local longitudinal axis maps to the real arm-beam axis. Two moving carriers reproduce the V2 schedule: Stage 1 moves 96 mm, then Stage 2 moves 192 mm relative to Stage 1. The key positions are frames 1, 61, 121, 181 and 241.

## Clearance result at nominal placement

The independent validator sampled 21 frames and screened 14 sidecar mesh components against 176 Mecanum drive proxies, the side rails/access covers and 25 underbody proxy models.

| Screen | Result |
|---|---:|
| Mecanum drive AABB overlaps | 0 |
| Rail/access-cover AABB overlaps | 0 |
| Underbody collision pairs | 98 |
| Minimum underbody sampled/proxy gap | −12.888 mm |

The worst measured pair is the Stage-2 moving nut block against the front exhaust pipe. Other repeated conflicts involve the Stage-1 root motor and the lower control-arm envelopes, as well as the exhaust pipe and centre subframe brace.

The AABB drive and rail screens are conservative broadphase checks; the underbody tube screen samples mesh vertices, edges and face centres against the proxy centrelines, and uses the documented proxy methods for other shapes. These results do not substitute for a scan of the actual vehicle.

## Repositioning attempts

Three independent sweeps were completed at 21 frames each:

| Variable tested | Range | Best result | Outcome |
|---|---:|---|---|
| Vertical offset | 0 to +60 mm | 98 underbody pairs at 0 mm | No collision-free position |
| Symmetric outward lateral spread | 0 to +60 mm per side | 29 underbody pairs at +50 mm per side; total width 190 mm | No collision-free position |
| Axial offset | −100 to +100 mm | 28 underbody pairs at −50 mm | No collision-free position |

The lateral sweep lowers the pair count only by expanding the sidecar to 190 mm overall, and its worst underbody surface margin remains negative (−14.622 mm). The axial shift with the lowest pair count has a minimum sampled/proxy gap of −15.293 mm. A larger offset is not accepted as a solution when it preserves or worsens contact with the underbody envelope.

## Decision and consequence

Do not continue tuning the current external two-sidecar arrangement. It is not viable within the current V2 underbody/suspension package as screened. The standalone mock-up remains useful evidence of the two-stage kinematics, but it is not a feasible installation.

The next design exploration should change the actuation topology or the host structure, rather than move the same blocks further. Candidate paths to investigate are:

1. Re-design the arm cross-section and guide arrangement specifically to reserve a protected internal drive channel, then rerun the full vehicle envelope screen.
2. Develop a root-mounted cable/chain/belt reeving concept with an explicit constant-length derivation that produces 96 mm Stage-1 and 192 mm Stage-2 relative travel.
3. Investigate a chassis-centred actuator/transmission arrangement only after mapping a continuous, supportable torque or tension path to every arm.

None of these alternatives is selected. Any future concept must keep the positive hard stops and independent mechanical locks; motor torque or transmission tension is not to be treated as the vehicle-lift safety load path.

## Evidence files

- Integration builder: `simulation/experiments/mechanical-design/build_compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.py`
- Integration validator: `simulation/experiments/mechanical-design/validate_compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.py`
- Integration scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.blend`
- Integration build report: `cad/reports/robot/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.json`
- Integration validation: `cad/reports/robot/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1_validation.json`
- Vertical sweep: `simulation/experiments/mechanical-design/sweep_compact_v2_dual_actuator_sidecar_vertical_offset_v1.py` and matching JSON/CSV in `simulation/results/`
- Lateral sweep: `simulation/experiments/mechanical-design/sweep_compact_v2_dual_actuator_sidecar_lateral_spread_v1.py` and matching JSON/CSV in `simulation/results/`
- Axial sweep: `simulation/experiments/mechanical-design/sweep_compact_v2_dual_actuator_sidecar_axial_offset_v1.py` and matching JSON/CSV in `simulation/results/`
- Regression tests: `tests/test_compact_v2_dual_actuator_sidecar_vehicle_integration_v1.py`

## Release limits

No screw form, motor, nut, bearing, bracket, flexible service loop, fastener or material is selected. No loads, torque, buckling, shaft torsion, fatigue, motor thermal duty, full OEM fitment or manufacturing tolerance has been verified. No FEA, loaded motion, vehicle lifting or manufacturing release is authorized.
