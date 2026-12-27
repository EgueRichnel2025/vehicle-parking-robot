# Compact V2 Mecanum outboard fastener-head axial budget V1

## Purpose

Quantify how much axial package remains for the external bolt-head envelopes after the existing clamp-cap, monoblock and side-plate geometry is included. The screen compares head thicknesses with counterbore depths and residual cap-floor scenarios.

No fastener standard or structural floor thickness is selected.

## Inputs and artefacts

- Source scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_nut_envelope_candidate_v1.blend
- Audit: simulation/experiments/mechanical-design/audit_compact_v2_mecanum_outboard_fastener_head_axial_budget_v1.py
- Report: simulation/results/compact_v2_mecanum_outboard_fastener_head_axial_budget_v1.json
- Tests: tests/test_mecanum_outboard_fastener_head_axial_budget_v1.py

Reproduce from the repository root:

    blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_outboard_fastener_head_axial_budget_v1.py
    pytest -q tests/test_mecanum_outboard_fastener_head_axial_budget_v1.py

## Existing package

The measured cap / monoblock / side-plate assembly width is43.241877 mm against a44.0 mm package limit. This leaves0.758123 mm total, or0.379061 mm maximum proud projection per side if there is no counterbore.

The8 mm external head envelope fits at all144 candidate positions in the earlier cap-lobe seat screen. An8.4 mm counterbore envelope leaves0.2 mm radial clearance around an8 mm head and0.8 mm nominal radial material to the5 mm lobe edge.

## Counterbore / head sweep

| Head thickness | Minimum cap floor | Maximum pocket depth | Head projection per side | Resulting package width | Remaining margin |
|---:|---:|---:|---:|---:|---:|
| 0.75 mm | 0.50 mm | 0.75 mm | 0.00 mm | 43.242 mm | 0.758 mm |
| 1.00 mm | 0.50 mm | 0.75 mm | 0.25 mm | 43.742 mm | 0.258 mm |
| 1.25 mm | 0.50 mm | 0.75 mm | 0.50 mm | 44.242 mm | -0.242 mm |
| 1.00 mm | 0.75 mm | 0.50 mm | 0.50 mm | 44.242 mm | -0.242 mm |
| 0.50 mm | 1.00 mm | 0.25 mm | 0.25 mm | 43.742 mm | 0.258 mm |

For a1.0 mm thick /8.0 mm diameter illustrative head and a0.75 mm pocket, the remaining cap floor is0.5 mm. The head protrudes0.25 mm per side and the total package becomes43.742 mm, leaving0.258 mm nominal margin.

With a0.75 mm minimum floor, the allowed pocket depth falls to0.5 mm and the same1.0 mm head exceeds the package by0.242 mm. A1.25 mm head also exceeds the package even with the deeper0.75 mm pocket.

The maximum illustrative head thickness under the0.5 mm floor assumption is about1.129 mm. This value is derived from the package limit, not from strength or a fastener standard.

## Interpretation and next gate

The axial package may accommodate a shallow8 mm head only if most of its height is recessed into the1.25 mm cap. The illustrative1.0 mm /0.75 mm pocket case leaves only0.5 mm cap floor and0.258 mm package margin. The thin floor is a substantial structural concern and cannot be approved from geometry alone.

The next CAD candidate can test a head envelope with these dimensions, an8.4 mm pocket and a3.0 mm shank passing through the existing3.2 mm openings and the inboard3.6 mm nut-envelope bore. It must remain an unselected hardware proxy and be checked for bore alignment, residual cap floor, collisions, tool envelopes and axial package.

No screw head, thread, preload, material, tightening torque, counterbore release, joint capacity or structural approval is established.
