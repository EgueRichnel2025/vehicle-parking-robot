# Compact V2 Mecanum inboard retention-seat support screen V1

## Purpose

Check whether the inboard planar face of each drilled side plate provides a complete annular bearing footprint around the candidate through-bolt openings.

This is separate from internal volume clearance: an empty space behind the plate is not useful unless a washer or nut can also bear on the plate face.

## Inputs and artefacts

- Source scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend
- Reference centres: simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv
- Audit: simulation/experiments/mechanical-design/audit_compact_v2_mecanum_inboard_retention_seat_support_screen_v1.py
- Report: simulation/results/compact_v2_mecanum_inboard_retention_seat_support_screen_v1.json
- Tests: tests/test_mecanum_inboard_retention_seat_support_screen_v1.py

Reproduce from the repository root:

    blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_inboard_retention_seat_support_screen_v1.py
    pytest -q tests/test_mecanum_inboard_retention_seat_support_screen_v1.py
## Method

The actual inboard planar face of each of the16 drilled side plates is rasterized in wheel-local XZ coordinates on a0.5 mm grid.

The tested annular seat has an illustrative3.6 mm inner diameter around the existing3.2 mm passage. Outer diameters are4,5,5.5,6,7,8 and10 mm. A conservative half-cell-diagonal buffer (approximately0.354 mm) is removed from both annular boundaries. A site is fully supported only when every remaining annulus grid cell falls on the side-plate face.

## Results

| Outer diameter | Sites with full sampled support | Interfaces with all nine supported | Minimum sampled support area per site |
|---:|---:|---:|---:|
| 5.5 mm | 144 / 144 | 16 / 16 | 2.0 mm² |
| 6.0 mm | 144 / 144 | 16 / 16 | 7.0 mm² |
| 7.0 mm | 144 / 144 | 16 / 16 | 15.0 mm² |
| 8.0 mm | 144 / 144 | 16 / 16 | 29.0 mm² |
| 10.0 mm | 144 / 144 | 16 / 16 | 54.0 mm² |

The4 and5 mm envelopes did not retain any cells after the conservative inward/outward grid buffer. This indicates that they are too narrow to assess reliably at this grid resolution; it should not be interpreted as proof that no physical seat exists.

The7 mm envelope is the reference case for the next nut-proxy build: all144 candidate seats are fully covered in the sampled annular face map, with a minimum sampled supported area of15 mm².
## Interpretation and limitations

This is a plan-view mesh-face coverage screen. It does not determine surface flatness, roughness, washer compression, local bearing pressure or plate bending. It uses an annular circular footprint, so it is more demanding than checking only the six separated bearing sectors of a hex nut, but it remains raster-based.

The candidate nut envelope is not a real hardware selection. No material, thread, torque, preload, joint capacity, fatigue or structural release is established. The side plate remains a3 mm geometric proxy and blind-thread feasibility is not evaluated.

## Next gate

Use the7 mm outer /3.6 mm inner /2.5 mm thick envelope as a geometric placeholder only. Build144 separate inboard hexagonal retention envelopes against the plate faces, then independently verify contact-plane alignment, through-hole coaxiality, watertight topology and collisions with the 55 internal obstacle meshes per wheel.
