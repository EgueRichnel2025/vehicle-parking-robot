# Compact V2 Mecanum axle/base interference geometry — v1

## Result

The read-only exact-solid audit found **32 positive intersections / 72 shafts**. Their total geometric overlap is **5835.303 mm³**.

This report localizes the intersections; it does not approve a structural change.

## Distribution

| Base member | Positive shaft intersections |
|---|---:|
| `Front_Compact_v2_Base_00` | 8 |
| `Front_Compact_v2_Base_03` | 8 |
| `Rear_Compact_v2_Base_00` | 8 |
| `Rear_Compact_v2_Base_03` | 8 |

| Platform / wheel | Pin indices with positive intersection |
|---|---|
| Front | front_left | 0, 1, 5, 6 |
| Front | front_right | 0, 1, 5, 6 |
| Front | rear_left | 4, 5, 7, 8 |
| Front | rear_right | 4, 5, 7, 8 |
| Rear | front_left | 0, 1, 5, 6 |
| Rear | front_right | 0, 1, 5, 6 |
| Rear | rear_left | 4, 5, 7, 8 |
| Rear | rear_right | 4, 5, 7, 8 |

## Interpretation and next gate

The collisions are concentrated in base members `_00` and `_03`, not distributed across all sixteen welded base members. The per-shaft records include the world-space Boolean intersection bounding box and volume centroid, plus the intersection's axial station range along the measured pin axis. These measurements support comparing reversible axle/wheel-module placement concepts before considering any change to chassis members.

No chassis holes or reliefs were cut; no shaft/retainer hardware was selected. ROB-02 and MOB-01 remain blocked until the wheel/base interface, retention and load paths are separately demonstrated.

## Method and limitations

Read-only Blender EXACT Boolean INTERSECT against the sixteen welded proxy base members; intersection mesh world-space vertices, closed-mesh volume centroid and shaft-axis stations are recorded.

- Intersection geometry is measured on the current static Blender proxy assembly and welded rectangular base solids; it is not a physical survey or OEM-certified CAD model.
- The Boolean volume centroid is geometric only and does not identify load-bearing contact pressure or a true bearing reaction center.
- AABB translation values are conservative screening bounds, not a solved minimum rigid-body movement or a validated packaging change.
- No base holes, slots, reliefs, shaft grooves, threads, retainers, bearings or thrust features are designed or modified.
- No tolerance stack, deflection, stress, fatigue, FEA, motion sweep, manufacturing or physical validation is performed.

## Machine-readable evidence

`simulation/results/compact_v2_mecanum_axle_base_interference_geometry_v1.json`
