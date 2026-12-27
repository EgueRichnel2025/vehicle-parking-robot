# Robot presentation scene — platforms only (v1)

Date: 2026-12-13

## Decision

The vehicle's suspension and underbody keep-out proxies are not part of the parking robot. They must not appear as additional metalwork in the robot presentation view.

## Deliverables

- Presentation copy: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_platforms_only_v1.blend`
- Builder: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_robot_presentation_scene_v1.py`
- Render: `assets/renders/elantra_se_2025_robot_presentation_platforms_only_v1/elantra_se_2025_robot_presentation_platforms_only_v1.png`
- Machine-readable check: `cad/reports/robot/robot_presentation_platforms_only_v1.json`

## What changed

A separate copy was created from `elantra_se_2025_front_suspension_robot_clearance_v2.blend`. In that copy only, these collections are hidden in viewport and render:

- `Front_Lower_Control_Arms_One_Piece_Visual_Proxies`
- `Front_Suspension_OEM_Topology_Visual_Proxies`
- `Underbody_AABB_Keepout_Proxies`

The explanatory suspension labels are also hidden. Robot geometry and placement were not deleted or modified.

## Validation

- Four front platform-pad objects remain present.
- Four rear platform-pad objects remain present.
- The robot base and arm collections are retained.
- The original v2 technical scene is preserved and continues to contain the suspension/underbody proxy collections for clearance analysis.

## Scope and limitations

This is a presentation-only visibility change. It does not change the parking robot's mechanical design, collision results, clearances, or physical validation. The hidden proxies remain available in the original technical scene; the presentation copy should not be used as a collision-validation scene.


## Sensor layout derivative

A separate derivative now adds a presentation-only sensor, enclosure, guard and cable-curve layer: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_sensor_layout_v1.blend`. The original platforms-only scene remains unchanged. See `docs/mechanical/compact-v2-sensor-wiring-visual-layer-v1.md` for its inventory, sampled proxy checks and limitations.
