# Compact V2 Mecanum inboard hexagonal retention-envelope candidate V1

## Purpose

Add one separate inboard retainer-envelope proxy at each of the144 coordinated through-bore positions. The shapes are deliberately abstract hexagonal rings: they test the inboard bearing and clearance envelope without selecting a commercial nut, thread, material or tightening method.

The source drilled-interface scene remains unchanged. All144 envelopes are contained in a new candidate scene.

## Candidate dimensions

| Parameter | Value |
|---|---:|
| Independent envelopes | 144 |
| Envelopes per wheel-side interface | 9 |
| Outer circumdiameter | 7.0 mm |
| Across flats (ideal hexagon) | 6.062 mm |
| Central unthreaded opening | 3.6 mm |
| Axial thickness | 2.5 mm |
| Outer mesh angular samples | 48 |
| Contact location | Inboard face of the side plate |

The7 mm circumdiameter and2.5 mm thickness are inherited geometry-envelope values from the internal clearance and seat-support studies. The central3.6 mm opening leaves0.2 mm radial clearance around the illustrative3.2 mm through passage.
## Source and artefacts

- Source scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend
- Candidate scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_nut_envelope_candidate_v1.blend
- Builder: simulation/experiments/mechanical-design/build_compact_v2_mecanum_inboard_nut_envelope_candidate_v1.py
- Build report: simulation/results/compact_v2_mecanum_inboard_nut_envelope_candidate_v1.json
- Independent validator: simulation/experiments/mechanical-design/validate_compact_v2_mecanum_inboard_nut_envelope_candidate_v1.py
- Validation report: simulation/results/compact_v2_mecanum_inboard_nut_envelope_candidate_v1_validation.json
- Tests: tests/test_mecanum_inboard_nut_envelope_candidate_v1.py

Reproduce from the repository root:

    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_inboard_nut_envelope_candidate_v1.py
    blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_inboard_nut_envelope_candidate_v1.py
    pytest -q tests/test_mecanum_inboard_nut_envelope_candidate_v1.py

## Geometry implementation

Each proxy is a single closed hexagonal-prism ring mesh with a circular3.6 mm opening. Its inboard face is positioned exactly on the matching side-plate inner face. The opposite face extends2.5 mm into the available internal wheel space.

Each envelope is an independent mesh object with metadata recording its reference centre, wheel-side group, dimensions and non-hardware status.
## Independent reopen validation

The validator reopens the saved scene and checks every proxy, its matching side plate and all internal wheel components.

| Check | Result |
|---|---:|
| Envelopes / side plates | 144 / 16 |
| Closed, single-component envelopes | 144 / 144 |
| Positive signed volumes | 144 / 144 |
| Central bore rays clear | 144 / 144 |
| Bore-wall rays hit material | 144 / 144 |
| Maximum contact-plane deviation | 0 mm |
| Maximum circumradius | 3.500001 mm |
| Nut-to-internal-component surface intersections | 0 |
| Nut-to-nut intersections | 0 |
| Raised arm / nut AABB candidates | 0 |
| Active raised-arm frames checked | 181 |
| Minimum raised-arm-to-nut AABB clearance | 13.629 mm |

The separate inboard seat audit confirms the full sampled7 mm annular footprint on all144 positions, with at least15 mm² sampled area and 100% coverage. The internal clearance audit confirms at least5 mm first-obstacle distance for the7 mm by2.5 mm envelope, against2.7 mm required depth including its0.2 mm safety gap.
## Interpretation and limitations

This candidate demonstrates that the chosen abstract inboard nut envelope fits the sampled seat and internal wheel geometry. It also remains clear of the active raised-pivot arm path in the stored181-frame sequence.

It does not define a thread, bolt, nut standard, material, wrench size, tool-access path, torque, preload, plating, locking feature or installation process. The3.6 mm hole is unthreaded. The circular-envelope and planar-seat audits are discrete geometric screens; they do not prove continuous tolerance clearance or contact pressure.

The outer clamp-cap head seat and available axial package still need to be reconciled with the actual screw-head envelope. The cap floor is only1.25 mm thick before any head recess, and the remaining package margin is0.758 mm before external head protrusion. The next study must account for the complete outer head and counterbore, not only the inboard retainer.

No material strength, local bearing pressure, plate bending, cap stiffness, fatigue, joint capacity or load path is validated. Bearing selection and axle-pin axial retention remain unresolved. Loaded motion, structural release and manufacturing release are not authorized.

## Next design gate

Compare a complete fastener envelope stack: outer head and cap seat,3.2 mm shank, drilled cap/monoblock/plate layers, and the inboard7 mm by2.5 mm retainer. Check axial package and tool access before selecting any hardware.
