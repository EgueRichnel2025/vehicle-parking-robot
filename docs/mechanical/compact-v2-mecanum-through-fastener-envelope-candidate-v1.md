# Compact V2 Mecanum complete through-fastener envelope candidate V1

## Purpose

Integrate a complete geometric fastener-envelope stack at each of the144 coordinated clearance positions: an outboard recessed head and shank, the existing drilled cap/monoblock/sideplate layers, and an inboard hexagonal retention envelope.

This is a CAD envelope candidate, not selected commercial hardware. The screw shank is smooth and unthreaded. No thread, material, preload, tightening torque or joint capacity is defined.

## Candidate stack dimensions

| Layer / feature | Illustrative geometry |
|---|---:|
| Counterbore in cap | Ø8.4 ×0.75 mm deep |
| Residual cap floor | 0.50 mm |
| Outboard head envelope | Ø8.0 ×1.0 mm |
| Head protrusion beyond cap | 0.25 mm per side |
| Shank envelope | Ø3.0 mm, smooth |
| Existing aligned layer bores | Ø3.2 mm |
| Inboard retainer envelope | 7.0 mm circumscribed hexagon |
| Inboard retainer across flats | 6.062 mm |
| Inboard central opening | Ø3.6 mm |
| Inboard retainer thickness | 2.5 mm |
| Number of complete stacks | 144 |

## Source and artefacts

- Source scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_nut_envelope_candidate_v1.blend
- Complete-stack scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_through_fastener_envelope_candidate_v1.blend
- Builder: simulation/experiments/mechanical-design/build_compact_v2_mecanum_through_fastener_envelope_candidate_v1.py
- Build report: simulation/results/compact_v2_mecanum_through_fastener_envelope_candidate_v1.json
- Independent validator: simulation/experiments/mechanical-design/validate_compact_v2_mecanum_through_fastener_envelope_candidate_v1.py
- Validation report: simulation/results/compact_v2_mecanum_through_fastener_envelope_candidate_v1_validation.json
- Tests: tests/test_mecanum_through_fastener_envelope_candidate_v1.py

Reproduce from the repository root:

    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_through_fastener_envelope_candidate_v1.py
    blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_through_fastener_envelope_candidate_v1.py
    pytest -q tests/test_mecanum_through_fastener_envelope_candidate_v1.py

## Geometric method

For each of the16 interfaces, the builder applies one exact Boolean Difference to the nine lobe pads of the clamp cap, creating nine Ø8.4 mm counterbores0.75 mm deep. The existing Ø3.2 mm through-opening continues below each pocket.

A separate watertight solid is generated for each head and shank. The head is8 mm diameter and1 mm thick; the3 mm smooth shank extends through the three drilled outer layers and0.2 mm beyond the far face of the matching inboard retention envelope.

The inboard7 mm hexagonal retention-envelope proxies are reused from the preceding scene. They are not fused to the plate, cap or bolt.

## Independent reopen validation

The validator reopens the saved scene. It checks counterbore floor/rim ray samples, head and shank mesh topology, measured head seating planes, shank/bore radial budgets, solid intersections, the full axial package and the active raised-pivot arm path.

| Check | Result |
|---|---:|
| Caps / monoblocks / side plates | 16 / 16 / 16 |
| Inboard retainer envelopes | 144 |
| Head and shank envelopes | 144 |
| Counterbore sample failures | 0 |
| Counterbored caps watertight and single-component | 16 / 16 |
| Head/shank envelopes watertight and single-component | 144 / 144 |
| Head underside deviation from pocket floor | 0 mm |
| Bolt/retainer surface intersections | 0 |
| Bolt/internal-component intersections | 0 |
| Bolt/monoblock intersections | 0 |
| Bolt/sideplate intersections | 0 |
| Bolt/bolt intersections | 0 |
| Raised-arm AABB candidates over181 frames | 0 |
| Minimum raised-arm-to-fastener AABB clearance | 7.129 mm |

## Clearance budgets

| Interface | Radial clearance |
|---|---:|
| Ø8.0 head inside Ø8.4 counterbore | 0.20 mm |
| Ø8.4 counterbore to Ø10 lobe boundary | 0.80 mm |
| Ø3.0 shank inside Ø3.2 through-hole | 0.10 mm |
| Ø3.0 shank inside Ø3.6 retainer opening | 0.30 mm |

The clearances are nominal geometric envelopes only. Tolerance, coating, runout, threads and installation misalignment are not included.

## Axial package

The complete stack measures43.741878 mm in maximum axial width against the44.0 mm nominal limit, leaving0.258122 mm total margin. The counterbore leaves a0.5 mm residual cap floor. The head projects0.25 mm beyond each cap face.

This fits the nominal CAD package, but the margins are tight. The0.5 mm cap floor is not a structurally justified wall thickness. No pull-through, local bending, contact pressure, fatigue or preload analysis has been performed.

## Interpretation and release limits

The candidate demonstrates that the geometric through-fastener stack can be placed at all144 sites, that the smooth shank envelope aligns with the existing bores and inboard retainer openings, and that the active raised-pivot proxy path remains clear in the stored181-frame AABB sweep.

It does not establish a real bolt or nut selection. No thread, bolt grade, nut standard, material, locking feature, washer form, drive recess, wrench/socket envelope, installation sequence, torque, preload or service method is modelled. The cylindrical head is a simple envelope. The dynamic arm check is AABB-based and excludes deflection, tolerance and loaded movement.

The0.5 mm residual cap floor and only0.258 mm overall axial margin are the key unresolved design risks. The next engineering step must establish a manufacturable cap material and thickness, head-bearing strength, pull-through resistance, fastener-group load sharing and actual tool access. Consider a redesigned thicker lobe or a separate external clamp bridge if the0.5 mm floor cannot be justified.

Bearings and axle-pin axial retention remain unresolved. Loaded motion, structural release and manufacturing release remain unauthorized.
