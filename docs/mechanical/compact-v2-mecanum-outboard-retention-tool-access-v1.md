# Compact V2 Mecanum outboard retention tool-access audit V1

## Purpose

After the internal-hex drive study showed that half of the head-drive faces point toward the vehicle centreline and are blocked by base CAD, this audit checks the opposite end of the existing through-fastener stack. It asks whether a socket-like thin-wall sleeve can approach the 144 existing hexagonal retention-nut envelopes from the vehicle-outboard direction.

This is a read-only geometry audit. It does not alter the CAD scene or select a socket, nut, bolt or installation method.

## Socket envelope proxy

| Parameter | Geometry-only value |
|---|---:|
| Retention nut circumscribed diameter | 7.0 mm |
| Retention nut across flats | 6.062 mm |
| Retention nut axial thickness | 2.5 mm |
| Hypothetical socket bore diameter | 7.2 mm |
| Hypothetical socket outer diameter | 9.2 mm |
| Hypothetical radial wall | 1.0 mm |
| Sampled radial shell locations | 3.65 / 4.10 / 4.55 mm |
| Axial approach corridor | 15 mm |
| Start stand-off beyond nut face | 0.1 mm |

The cylindrical annular shell is only a clearance envelope. It does not model the internal hex socket form, lead-in chamfer, manufacturing tolerance or wrench/ratchet head.

## Source and artefacts

- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_internal_hex_drive_candidate_v1.blend`
- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_outboard_retention_tool_access_v1.py`
- Report: `simulation/results/compact_v2_mecanum_outboard_retention_tool_access_v1.json`
- Tests: `tests/test_mecanum_outboard_retention_tool_access_v1.py`

Reproduce from the repository root:

    blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_outboard_retention_tool_access_v1.py
    pytest -q tests/test_mecanum_outboard_retention_tool_access_v1.py

## Geometric method

The lateral outboard direction is derived from the physical `face_side` label (LEFT = positive world Y, RIGHT = negative world Y). The wheel-position token identifies the wheel along the chassis and is not used to infer the lateral side. The audit reopens the internal-hex candidate scene and finds all144 retention nut proxies. For each site, it determines the exposed nut face using the world-space wheel outboard direction. A global BVH is built from all906 visible mesh obstacles; the129 hidden comparison meshes are skipped.

The 1.0 mm radial wall of the hypothetical sleeve is sampled using three circumferential rings at radii3.65,4.10 and4.55 mm, with24 angular samples per ring. Each ray begins0.1 mm beyond the nut face and travels15 mm outward. This produces72 ray samples per nut and10,368 samples overall. Other nuts, shanks, rollers, plates and monoblocks remain in the obstacle scene, so neighbouring fastener and mechanism geometry can block the sleeve.

## Results

| Check | Result |
|---|---:|
| Retention envelopes | 144 |
| Interfaces | 16 |
| Retention sites per interface | 9 |
| Visible obstacle meshes | 906 |
| Sleeve-wall ray samples | 10,368 |
| Sleeve-wall ray hits | 1,736 |
| Interfaces with all samples clear | 0 / 16 |
| Interfaces with one or more blocked samples | 16 / 16 |
| Closest sampled obstruction from nut face | 2.099 mm |

After correcting the lateral outboard direction, the dominant and only identified blockers are Mecanum roller meshes near several nut locations. The earlier report that side plates and fused external spider monoblocks dominated was caused by casting the RIGHT-side samples in the wrong direction; those blockers are not present in the corrected report.

The existing inboard nut proxies therefore do not admit the tested straight axial Ø9.2 mm socket-shell envelope from vehicle-outboard, at any of the16 interfaces. The result is not fixed simply by reversing the internal-hex drive direction: the reaction side is also crowded by the side plate, reinforcement and rollers.

## Interpretation and limits

This audit rejects only the tested 7.2 mm bore / 9.2 mm outside-diameter straight socket-sleeve envelope along the 15 mm axial path. It is not proof that every open-end wrench, crowfoot, thin-wall socket, angled approach or lateral service method is impossible. Those would need their own geometry and motion envelopes.

The follow-on candidate avoids requiring a socket on this exposed nut envelope: it relocates the head to the vehicle-outboard side and captures a smaller hex insert inside a pocket cut into the existing monoblock and cap. See `compact-v2-mecanum-outboard-drive-captive-nut-candidate-v1.md`. The 1,736 blocked rays in this screen remain a partial roller-edge obstruction of the previous exposed-nut layout; they are not evidence of a sideplate/monoblock obstruction in the corrected outboard direction.

No fastener standard, thread, socket standard, material, torque, preload, locking feature, contact strength, pull-through resistance, fatigue capacity, joint capacity, structural release or manufacturing release is selected or authorized.
