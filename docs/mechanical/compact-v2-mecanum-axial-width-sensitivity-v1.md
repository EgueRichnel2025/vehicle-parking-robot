# Compact V2 Mecanum axial-width sensitivity

## Purpose

The previous flange study showed that preserving the current roller tread envelope while reducing the side-plate radius requires the roller axle holes to move inward. Moving only the roller centreline reduces the tread radius unless the roller midspan radius is increased; moving only the side plates inward causes them to intersect the existing roller core.

This study tests a different geometric route: keep the nominal 44.2 mm tread envelope and 35.2 mm roller centreline radius, shorten the roller axial half-span, and move the side plates inward so a specified axial gap remains between each plate and the roller-core envelope. The same 3 mm hole-edge ligament screening target is applied.

## Best geometric candidates in the sweep

The sweep evaluates 49 roller half-span values from 17.94 mm down to 5.94 mm, four radial tread clearances, and two plate-to-core axial clearances (392 combinations).

| Radial tread clearance | Axial plate/core gap | Largest passing roller Y half-span | Roller axis length | Complete wheel axial width | Hole-edge ligament |
|---:|---:|---:|---:|---:|---:|
| 0.5 mm | 0.5 mm | 9.19 mm | 25.99 mm | 36.74 mm | 3.066 mm |
| 0.5 mm | 1.0 mm | 8.69 mm | 24.58 mm | 36.89 mm | 3.034 mm |
| 1.0 mm | 0.5 mm | 7.94 mm | 22.46 mm | 34.59 mm | 3.018 mm |
| 1.0 mm | 1.0 mm | 7.19 mm | 20.34 mm | 34.28 mm | 3.083 mm |
| 1.5 mm | 0.5 mm | 6.44 mm | 18.22 mm | 31.94 mm | 3.042 mm |
| 1.5 mm | 1.0 mm | 5.94 mm | 16.80 mm | 32.04 mm | 3.023 mm |
| 2.0 mm | 0.5 mm | No passing candidate in the evaluated span | — | — | — |
| 2.0 mm | 1.0 mm | No passing candidate in the evaluated span | — | — | — |

For the least restrictive 0.5 mm / 0.5 mm case, the roller axis length falls from approximately 50.74 mm in the current geometry to 25.99 mm, while the overall wheel axial width falls from approximately 49.23 mm to 36.74 mm. The nominal tread envelope is held constant in this calculation; the shorter roller does not gain additional contact capacity by doing so.

## Interpretation and limits

This is a parametric packaging screen, not a selected wheel design. It indicates that the hole-edge ligament can be recovered geometrically by making the roller assembly substantially narrower. The trade-off is material: shorter rollers may reduce contact area, increase local contact pressure, raise pin and bearing loads, and change roller deflection and durability. None of those effects is calculated here.

The next CAD validation must build at least the leading 0.5 mm radial / 0.5 mm axial candidate and independently reopen the model to check the roller barrel surfaces, pin engagement, side-plate clearance, hub interfaces, mesh topology, full eight-wheel packaging, and interference throughout rotation. Contact mechanics, materials, bearing selection, pin strength, fatigue, traction, thermal duty and physical tests remain open. The 44.2 mm value remains a conditional tread-envelope scenario, not a confirmed effective rolling radius, and no manufacturing release or vehicle-lifting authorization is implied.

The detailed 392-case data set is `simulation/results/compact_v2_mecanum_axial_width_sweep_v1.json`.
