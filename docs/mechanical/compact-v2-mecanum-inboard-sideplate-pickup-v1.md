# Compact V2 Mecanum inboard support: existing side-plate pickup screen

## Question

Can the existing outboard Mecanum side plate directly accept the enlarged 8.0885 mm roller-pin bore required by the inboard cartridge sizing scenario while preserving the 3 mm geometric outer-ligament screen used in the earlier packaging work?

## Geometry result

| Quantity | Existing 3.2 mm hole | Enlarged 8.0885 mm bore |
| --- | ---: | ---: |
| Side-plate hole-centre radius | 39.034 mm | 39.034 mm |
| Outer-edge ligament | 3.066 mm | 0.622 mm |
| 3 mm geometric screen | Pass | Fail |

The largest hole that preserves a 3 mm outer ligament at the current hole centre is approximately 3.332 mm. To retain a 3 mm ligament around the 8.0885 mm bore without moving the hole, the plate outer radius would need to increase to approximately 46.079 mm. That is about 1.879 mm beyond the nominal 44.2 mm tread envelope. Alternatively, moving the hole centre inward by about 2.379 mm would recover the simple ligament screen, but would break alignment with the existing straight roller axle.

## Interpretation

The existing side plate is not a suitable direct pickup for the enlarged inboard support bore under this geometric screen. Simply enlarging its axle holes or its circular outside diameter is not a viable packaging change. The 144 inboard cartridge envelopes therefore need a different reaction path: for example, a separate carrier, offset pickup lugs or a revised wheel-frame topology.

## Limitations

The 3 mm ligament threshold is a geometric screening value, not a material strength criterion. This audit does not calculate stress concentration, plate bending, fatigue, bearing loads, attachment forces, fastener or weld capacity, or nonlinear contact. No alternative carrier is selected, no roller axis is moved, and no structural or manufacturing release is granted.

Detailed values: `simulation/results/compact_v2_mecanum_inboard_sideplate_pickup_v1.json`.
