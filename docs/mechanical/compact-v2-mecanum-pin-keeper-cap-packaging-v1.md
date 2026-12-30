# Compact V2 Mecanum — packaging screen for flush-end pin keeper caps V1

**Date:** 30 December 2026  
**Status:** `KEEPER_CAP_LAYOUT_BLOCKED_BY_EXISTING_ASSEMBLY_COLLISIONS`  
**Decision:** The tested local keeper-cap envelope is rejected for the current V3 packaging. It is a negative packaging study only; no retention architecture, carrier, fastener, thrust interface or design is selected.

## 1. Purpose and source preservation

PR #33 completed a first screen of pin axial retention and roller thrust. This follow-up tested a local cap with an axial boss that enters the integrated standoff tunnel and approaches the end of the pin, while the original V3 scene remains read-only.

Source scene:

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`

Separate candidate scene:

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_pin_keeper_cap_packaging_v1.blend`

The before/after source SHA-256 values are included in the JSON report and match.

## 2. Reconciled source geometry

The builder inspects all 72 pin meshes and 144 corresponding integrated standoff ends. The pin diameter range is 7.888637–7.889192 mm. The pin-end-to-standoff-outer-face recess ranges from 10.819296 to 10.823710 mm over the 144 ends.

A common boss length of 10.719296 mm was used to leave an illustrative nominal 0.10 mm gap to the pin end. The reported gap range is 0.100000–0.104414 mm. With a 2 mm plate, the cap outer face projects approximately 12.819–12.824 mm beyond the pin end.

These are source-mesh measurements and study parameters, not manufacturing dimensions or tolerances.

## 3. Candidate envelope

The same cap geometry is instantiated at both ends of all 72 pins:

| Feature | Illustrative envelope |
|---|---:|
| Cap plate | 14 × 14 × 2 mm |
| Axial boss | Ø7.95 × 10.719296 mm |
| Nominal pin-end gap | 0.10 mm |
| Four hole locations | ±4.20 mm in both cap-plane axes |
| Clearance-hole envelope | Ø2.20 mm |
| Counterbore envelope | Ø4.10 × 1.55 mm |
| Fastener envelope | Ø2 mm shank, 5.5 mm engagement scenario, Ø3.8 × 1.5 mm head |

The cap is built using Blender EXACT booleans. The report contains mesh topology checks for the cap and fastener proxies (closed, one connected component, zero non-manifold edges).

## 4. Boss-to-standoff tunnel screen

The proposed boss is checked against the corresponding support tunnel using five axial stations and 48 angular rays per station. There are 19,904 valid boundary hits over the 144 ends. Minimum sampled tunnel radius is 4.035442 mm. Against the 3.975 mm boss radius this leaves 0.060442 mm minimum sampled radial clearance, with no negative-clearance sample.

This is discrete ray sampling on faceted meshes, not a continuous bore proof, fit qualification, circularity check or tolerance analysis. It does not authorize a Ø7.95 mm manufactured boss.

## 5. Fastener-seat screen

The proposed four symmetric fastener locations were checked by point-in-solid parity inside each integrated support mesh, with a surrounding material ring at three axial stations. The current result is 0 of 576 candidate locations having the complete sampled centre-plus-ring support at all three stations.

A representative support cross-section shows a narrow ribbed/nervured profile around the central tunnel rather than a solid square mounting pad. The symmetric four-hole pattern therefore has no substantiated threaded material envelope in the present support geometry.

This check does not evaluate thread stripping, pull-out, preload, bearing pressure, standard edge-distance criteria or strength.

## 6. Existing-assembly interference

The candidate cap has sampled triangle-surface overlaps on all 144 pin-end locations. The BVH report lists the side plates, external spider reinforcement monoblocks and drive-wheel ring as repeated blockers. The aggregate counts are mesh-surface overlap pairs, not positive intersection volumes; a BVH overlap alone is not a solid-volume measurement.

The cap footprint is consequently not a drop-in addition to the existing V3 assembly. A representative Blender Boolean EXACT intersection was also calculated for the `Front/front_left/00` cap. All three intersection outputs are closed, one-component meshes with zero non-manifold edges and positive volumes:

| Obstacle | Exact intersection volume |
|---|---:|
| Side plate | 177.441735 mm³ |
| External spider reinforcement monoblock | 81.137544 mm³ |
| Drive-wheel ring | 764.669945 mm³ |

This exact-volume confirmation is limited to one representative cap and three corresponding obstacles. The 144-end result remains a BVH triangle-overlap screen; it is not an exact Boolean volume audit of every cap/obstacle pair.

## 7. Conclusion and next gate

The tested local cap is rejected as a retrofit. Its axial boss can pass the sampled support tunnel, but the cap plate collides with existing wheel-side structures and its four proposed attachment points are not backed by adequate support geometry in the current standoffs.

The next study must compare a retention feature integrated into a redesigned sideplate/monoblock/carrier interface, or a different pin-end capture architecture that provides an explicit connected load path, bearing faces, material around the fastener seats and tool access. Do not add a plate or fasteners to V3 based on this concept.

`ROB-02` and `MOB-01` remain `BLOCKED`. No fastener family, pin retention, carrier topology, thrust washer or bushing is selected. No material allowable, FEA, fatigue test, physical validation, structural release, manufacturing release or loaded operation is approved.

## 8. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_pin_keeper_cap_packaging_v1.py
python3 -m pytest -q tests/test_mecanum_pin_keeper_cap_packaging_v1.py
```

Evidence:
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_pin_keeper_cap_packaging_v1.py`
- Report: `simulation/results/compact_v2_mecanum_pin_keeper_cap_packaging_v1.json`
- Candidate scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_pin_keeper_cap_packaging_v1.blend`
- Tests: `tests/test_mecanum_pin_keeper_cap_packaging_v1.py`
