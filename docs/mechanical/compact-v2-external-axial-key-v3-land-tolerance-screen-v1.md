# Compact V2 — V3 mortise/headwell land and cheek-ligament tolerance screen

**Status:** worst-case dimensional sensitivity only. No tolerances, manufacturing process or structural capacities are released.

## Nominal V3 margins

The V3 geometry has:

- nominal planar land between the upper mortise and the Ø12 mm M6 headwell: 0.5215 mm;
- nominal inboard cheek ligament at the shifted tongue: 0.500 mm;
- nominal radial head clearance to the stored 11.54 mm across-corners envelope: 0.230 mm.

These are small geometric margins. They must be protected by the dimensional scheme and then checked against actual material/geometry.

## Worst-case model

The screen varies independent position tolerance `±p` for the mortise and headwell centres, mortise linear size tolerance `±s`, and headwell diameter tolerance `±h`.

For independent XY location errors, the mortise and headwell relative centre can shift up to `2p` in both orthogonal directions. The worst-case loss of Euclidean land is therefore:

`Δland_position = 2√2 · p`

Growth of the mortise footprint and headwell radius reduces the projected land by:

`Δland_size = s/2 + h/2`

The worst-case residual land is:

`land_min = 0.5215 − 2√2·p − s/2 − h/2`

The inboard cheek ligament is reduced by the tongue-centre and cheek-edge position stack plus tongue-width growth:

`ligament_min = 0.500 − 2p − s/2`

The radial head clearance to the stored head envelope is reduced by the headwell and head-envelope size tolerances:

`head_clear_min = 0.230 − s/2 − h/2`

These are independent worst-case envelopes. They intentionally do not use RSS/statistical combination or assume common-datum cancellation.

## Example sensitivity

For illustrative `p = 0.01 mm`, `s = 0.01 mm`, `h = 0.01 mm`:

| Margin | Nominal | Worst-case residual |
|---|---:|---:|
| Mortise/headwell planar land | 0.5215 mm | 0.4832 mm |
| Inboard cheek ligament | 0.5000 mm | 0.4750 mm |
| Radial head clearance | 0.2300 mm | 0.2200 mm |

All three remain positive in this example. However, the inboard cheek ligament falls below the nominal 0.5 mm figure; that value is not a guaranteed minimum once independent feature-location tolerances are introduced.

The screen evaluates 175 combinations of position, mortise-size and headwell-size tolerance bands. It is a planning aid for datum and metrology discussion, not a machining specification.

## Engineering implications

- The mortise/headwell land should be dimensioned from shared, traceable datums if the actual process can support it; otherwise, the independent worst-case margins must be preserved.
- The 0.5 mm cheek ligament is a geometric edge distance only. It still needs a strength check against the actual material and process.
- The Ø12 headwell fit is conditional on the source 11.54 mm across-corners metadata being the correct physical head envelope. A selected fastener drawing is still required.
- The nominal V3 cutter volumes are disjoint, but tolerance growth can reduce the wall between them. A positive nominal Boolean land is not a capacity proof.

## Limitations

The screen excludes profile/flatness/angularity, burrs, coatings, cutter-radius compensation, temperature, datum correlations, actual inspection capability, cap bending, tear-out, bearing, fatigue and physical head/socket access. No material allowable, manufacturing process, structural release or loaded operation is authorized.

## Evidence

- Script: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_land_tolerance_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_v3_land_tolerance_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_v3_land_tolerance_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_v3_land_tolerance_v1.py`
- Exact nominal Boolean audit: `cad/reports/robot/compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.json`
