# Compact V2 Mecanum nine-lobe clamp cap with raised-pivot arm integration V1

## Purpose

Integrate a separate nine-lobe clamp-cap geometry onto the 16 fused external-spider monoblocks, then check the cap assembly against the later raised-pivot arm-path candidate.

The cap is a separate part per wheel-side face. It is not fused to the monoblock and does not modify the side plates, roller pins or standoffs.

## Candidate geometry

| Parameter | Scenario value |
|---|---:|
| Caps | 16 |
| Caps per wheel assembly | 2 |
| Cap thickness per side | 1.25 mm |
| Central web inner radius | 19.6 mm |
| Central web outer radius | 22.5 mm |
| Integral lobe pads | 9 per cap |
| Lobe pad radius | 5.0 mm |
| Clearance holes | 9 per cap |
| Illustrative clearance-hole diameter | 3.2 mm |
| Total clearance openings | 144 |
| Source reference | 3.2 mm shaft-clearance / 0.5 mm face-edge-margin map |

The nine lobe centres are inherited from the conservative full-depth attachment-zone map. They are candidate coordinates, not a selected drilling or fastener pattern.

## Why the arm path was changed

The first cap candidate was built on the earlier static low-pivot arm-proxy scene. Its independent collision screen found 16 cap-to-beam surface-intersection object pairs. Investigation also found that the source monoblocks themselves already intersected those same low-pivot beam proxies; the issue therefore pre-dated the cap.

The later pivot-lift arm study defines a separate 181-frame raised-pivot path with a 47 mm abstract vertical lift. Its output preserves the original low-pivot arms as hidden comparison references and adds a new collection of 32 animated arm meshes plus eight pivot datums.

This integration candidate imports that later raised-pivot collection into the cap scene. The low-pivot references remain in the file, hidden and explicitly excluded from the active-path collision screen. They are not deleted or represented as a clear design.

## Source and generated artefacts

- Cap source scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_candidate_v1.blend
- Raised-pivot source scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_lift_arm_path_study_v1.blend
- Integrated scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.blend
- Cap builder: simulation/experiments/mechanical-design/build_compact_v2_mecanum_nine_lobe_clamp_cap_candidate_v1.py
- Integration builder: simulation/experiments/mechanical-design/build_compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.py
- Independent integration validator: simulation/experiments/mechanical-design/validate_compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.py
- Build report: simulation/results/compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.json
- Independent validation report: simulation/results/compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1_validation.json
- Tests: tests/test_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.py

## Independent reopen validation

The validator reopens the saved merged Blender scene in a fresh process. It verifies cap topology, clearance openings, contact planes, package dimensions, static cap intersections and the active raised-pivot animation.

| Check | Result |
|---|---:|
| Caps / monoblocks | 16 / 16 |
| Watertight, single-component caps | 16 / 16 |
| Positive signed volumes | 16 / 16 |
| Hole-centre rays clear | 144 / 144 |
| Wall samples at 1.75 mm hit | 144 / 144 |
| Maximum cap-to-monoblock contact-plane deviation | 0 mm |
| Cap thickness | 1.250001 mm |
| Static cap surface-intersection object pairs | 0 |
| Active raised arm meshes | 32 |
| Animated raised path objects with actions | 40 |
| Hidden legacy low-pivot mesh references | 24 |
| Visible Mecanum obstacle meshes in dynamic screen | 488 |
| Frames checked | 181 |
| Raised-arm / Mecanum AABB candidate pairs | 0 |
| Minimum raised-arm-to-Mecanum AABB clearance | 6.799974 mm |

The minimum swept clearance occurred at frame 33 between a raised-path sidewall pad and a Mecanum roller. This is an AABB separation measure, not a tolerance or loaded-deflection result.

## Packaging

| Metric | Result |
|---|---:|
| Maximum cap radial extent | 30.298 mm |
| Tread reference radius | 44.2 mm |
| Radial clearance to tread reference | 13.902 mm |
| Resulting maximum axial package width | 43.242 mm |
| Axial package limit | 44.0 mm |
| Remaining nominal axial margin | 0.758 mm |

The cap and monoblock stack remains inside the nominal radial and axial envelopes used in this study. Manufacturing tolerances, wheel runout, cap deflection and dynamic movement are not included.

## Reproduction

From the repository root, run these commands:

    blender -b --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_nine_lobe_clamp_cap_candidate_v1.py
    blender -b --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.py
    blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.py
    pytest -q tests/test_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.py

The original low-pivot cap candidate and its failing collision report are retained as comparison evidence. The integrated candidate uses the later raised-pivot proxy collection instead.

## Interpretation and remaining design work

This result demonstrates that the cap geometry can be placed in the current Mecanum package and that the later raised-pivot arm proxy path has no detected AABB conflicts with the visible Mecanum components across its stored 181-frame sequence. It does not turn the abstract pivot elevator into a physical mechanism.

The current cap remains a Boolean proxy. The nine 3.2 mm openings still inherit sensitivity-study centres. No screw family, head form, washer, thread, clamp preload, torque, material or tightening access is selected. The cap's stiffness, bending, local bearing pressure, fatigue and load transfer into the monoblock and side plate have not been calculated.

The pivot-lift study remains an animated geometric path only: guide hardware, actuator, positive lock, pin retention, rated stop and loaded movement remain unresolved. The dynamic arm check is an AABB sweep; it does not include tolerance stack, elastic deflection, contact, impact or a loaded dynamic simulation.

## Release status

- Clamp-cap geometry and raised-pivot packaging screen: passed for this proxy candidate.
- Fastener family and attachment pattern: not selected.
- Cap and carrier structural capacity: not validated.
- Pivot-lift hardware and arm strength: not validated.
- Bearings and axle-pin axial retention: unresolved.
- Loaded motion, lifting, structural release and manufacturing release: not authorized.

## Legacy overlap evidence

The separate low-pivot baseline audit confirms all 16 caps and all 16 original monoblocks intersect their corresponding legacy beam proxies. For the representative Front / front_left / LEFT group, the Exact Boolean intersection volumes are 170.018 mm³ for cap-to-beam and 415.129 mm³ for monoblock-to-beam. The overlap is therefore not merely a coincident AABB or a new feature introduced by the cap; the source wheel carrier already penetrates the legacy beam proxy. The low-pivot configuration remains explicitly blocked.
