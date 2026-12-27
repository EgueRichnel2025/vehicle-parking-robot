# Compact V2 Mecanum roller support architecture sensitivity

## Objective

The current packaging candidate uses 3 mm axle pins supported by the two outer side-plate planes. The support span along each 45-degree roller axis is 47.718 mm, while the roller itself is only 25.993 mm long. The first-order beam screen flags that long unsupported span: the provisional front wheel load of 1,865.96 N gives approximately 6,111 MPa bending stress and 4.631 mm elastic midspan deflection for the 3 mm pin.

This study compares a shorter support span using two local bearing cartridges located just outside each roller end. The intended arrangement is analogous to bearings carried in a separate wheel spider or local angled lugs, rather than moving the existing full side plates into the roller volume.

## Support architectures compared

| Architecture | Pin support span | Ø3 mm pin bending stress, uniform load | Ø3 mm pin midspan deflection |
|---|---:|---:|---:|
| Existing outer side-plate support | 47.718 mm | 6,111 MPa | 4.631 mm |
| Inboard end cartridges, 0.25 mm end gap | 28.493 mm | 2,727 MPa | 0.768 mm |
| Ideal support exactly at roller end planes | 25.993 mm | 2,287 MPa | 0.537 mm |

The inboard arrangement shortens the support span by about 40.3%. It substantially improves the elementary beam demand, but the existing 3 mm pin remains far outside the illustrative bending-stress screen. A one-sided cantilever stub axle is worse in the same load scenario: its 3 mm pin stress is approximately 4,574 MPa for a uniform half-roller overhang load and 9,149 MPa for the point-load bound.

## Inboard cartridge scenario

The candidate places two 2.0 mm-wide support cartridges per roller, with their inner faces 0.25 mm beyond the roller ends. Their support centres are at ±14.2466 mm along the roller axis, giving a 28.4932 mm span. Across eight wheels and nine rollers per wheel, this implies 144 cartridge positions; this is a count estimate, not a selected bearing system.

For a 150 MPa illustrative bending-stress threshold and uniform load over the roller length, the simple beam model gives a 7.889 mm pin and an 8.089 mm roller bore with a 0.2 mm diametral clearance scenario. At the current roller centreline and a 12 mm cartridge outer-diameter assumption, the model gives:

- Approximately 3.043 mm equivalent radial carrier ligament if the cartridge support locus can be backed by material out to the 43.7 mm radial envelope.
- Approximately 1.956 mm radial wall in a 12 mm outer-diameter cartridge around the 8.089 mm bore.
- Approximately 1.587 mm clearance from the assumed cartridge outer envelope to the 44.2 mm tread envelope.
- Approximately 13.045 mm spacing clearance between adjacent 12 mm cartridge envelopes.

A concentrated midspan point-load bound is more demanding: the illustrative 150 MPa pin diameter rises to 9.664 mm, and the equivalent radial carrier ligament falls below 3 mm unless the roller-axis centres move inward. This sensitivity demonstrates why contact-load distribution needs to be established before choosing the shaft.

## Critical unresolved carrier architecture

The inboard cartridges cannot be treated as free-floating bearings. Their reactions must enter a structural spider, hub carrier or equivalent wheel frame. A single flat annular plate placed at the cartridges' Y coordinate would intersect the current skewed roller barrel envelopes. The carrier therefore likely needs individual angled lugs, a scalloped support ring, or a different topology that reaches each cartridge without occupying the roller volumes.

No carrier or spider CAD has been built yet. No attachment, material, weld/fastener group, local bending, bearing rating, bearing life, lubrication, pin retention, fatigue or nonlinear contact analysis has been completed. The 150 MPa stress threshold, 12 mm cartridge outer diameter and 2 mm cartridge width are scenario inputs only. No bearing, pin or support architecture is selected, and no loaded movement, vehicle lifting or manufacturing is authorized.

Detailed scenarios are stored in `simulation/results/compact_v2_mecanum_roller_support_architectures_v1.json`.
