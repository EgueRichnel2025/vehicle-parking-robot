# Compact V2 Mecanum internal-hex drive access candidate V1

## Purpose

Test a compact internal-hex drive recess in the existing 144 through-fastener head envelopes, then determine whether a slender driver bit can reach the recesses without intersecting the vehicle base or raised-pivot arm geometry.

This study is deliberately separate from the complete through-fastener envelope scene. It preserves the earlier candidate and does not select commercial hardware.

## Candidate geometry

| Feature | Geometry-only value |
|---|---:|
| Fastener head envelope | Ø8.0 × 1.0 mm |
| Internal-hex recess | 3.0 mm across flats |
| Recess depth | 0.50 mm |
| Residual head floor | 0.50 mm |
| Hypothetical driver bit | 2.8 mm across flats |
| Nominal clearance per flat | 0.10 mm |
| Hypothetical bit circumscribed radius | 1.6166 mm |
| Existing cap counterbore | Ø8.4 × 0.75 mm |
| Existing residual cap floor | 0.50 mm |
| Complete axial package | 43.741878 mm |
| Nominal package limit | 44.0 mm |
| Remaining package margin | 0.258122 mm |

The 2.8 mm bit is only a clearance proxy. The recess dimensions do not identify a screw-drive standard. The head floor and cap floor are both only0.5 mm and have no strength justification.

## Source and artefacts

- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_through_fastener_envelope_candidate_v1.blend`
- Internal-hex scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_internal_hex_drive_candidate_v1.blend`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_internal_hex_drive_candidate_v1.py`
- Build report: `simulation/results/compact_v2_mecanum_internal_hex_drive_candidate_v1.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_internal_hex_drive_candidate_v1.py`
- Validation report: `simulation/results/compact_v2_mecanum_internal_hex_drive_candidate_v1_validation.json`
- Tests: `tests/test_mecanum_internal_hex_drive_candidate_v1.py`

Reproduce from the repository root:

    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_internal_hex_drive_candidate_v1.py
    blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_internal_hex_drive_candidate_v1.py
    pytest -q tests/test_mecanum_internal_hex_drive_candidate_v1.py

## Geometry validation

The builder reopens the complete through-fastener scene and applies an exact Boolean Difference to each of the144 separate head meshes. The cutter is a regular hexagonal prism with3.0 mm across flats and0.5 mm recess depth. The prior through-fastener candidate is not overwritten.

Independent reopen validation found:

| Check | Result |
|---|---:|
| Head and shank objects with recesses | 144 |
| Watertight, single-component, positive-volume head meshes | 144 / 144 |
| Recess-depth ray samples | 1,872 |
| Recess-depth ray failures | 0 |
| Measured recess depth | 0.50 mm |
| Hypothetical bit nominal clearance | 0.10 mm per flat |
| Axial package | 43.741878 mm |
| Remaining axial package margin | 0.258122 mm |

The topology and depth screens pass. They do not establish that the recess can transmit a usable installation torque.

## Vehicle-relative drive-face orientation

The vehicle width axis is world Y. The physical lateral side is determined by the interface `face_side`: LEFT roots are on positive Y and RIGHT roots are on negative Y. The `wheel_position` token locates the wheel along the chassis and does not determine the lateral outboard direction. Drive-face normals were compared against this physical face-side direction.

| Drive-face orientation | Fastener heads |
|---|---:|
| Toward vehicle outboard | 0 |
| Toward vehicle inboard / centreline | 144 |

All144 drive faces point toward the vehicle interior. The eight interfaces with blocked sampled approach corridors are:

- Front and rear robot ends: `front_left | LEFT`
- Front and rear robot ends: `front_right | RIGHT`
- Front and rear robot ends: `rear_left | LEFT`
- Front and rear robot ends: `rear_right | RIGHT`

The opposite eight interfaces face vehicle-outboard.

## Sampled axial tool-access screen

For every head, the validator casts13 rays: one on-axis ray and12 around the circumscribed radius of the hypothetical2.8 mm across-flats bit. The rays follow the actual head drive-face normal for15 mm from a0.1 mm stand-off. The obstacle BVH contains visible scene meshes except the fastener heads being tested. Hidden mesh references are excluded.

| Tool-access result | Count |
|---|---:|
| Total rays | 1,872 |
| Rays hitting scene geometry | 798 |
| Vehicle-base hits | 586 |
| Raised-pivot arm hits | 212 |
| Interfaces with all117 rays clear | 8 / 16 |
| Interfaces with at least one blocked ray | 8 / 16 |
| Nearest obstacle from the head drive face | 0.129040 mm |

The closest blockers are `Front/Rear_Compact_v2_Base_00` and `Front/Rear_Compact_v2_Base_03`, which belong to the `Compact_v2_Actual_Base_CAD` collection. They stop the approach almost immediately on the eight inboard-facing interfaces. Raised-pivot beams also intersect some of those approach corridors, with their first sampled hits about7.129 mm from the head face.

The remaining eight interfaces have no hits in this particular15 mm sampled corridor. This does not mean their drive faces point vehicle-outboard: all144 faces point vehicle-inboard. It only means the saved vehicle geometry does not intersect the sampled bit-tip corridor at those eight interfaces. The screen is not a complete installation clearance proof; it excludes a driver handle or powered-tool body, hand clearance, torque reaction, tolerances, installation sequence and continuous swept volume.

## Engineering interpretation

The internal-hex shape itself is geometrically reproducible, but it does not solve access for the complete fastener layout. Half of the drive faces point toward the vehicle centreline and are shadowed by actual base CAD geometry. Merely changing the recess shape cannot remove that obstruction.

The next architecture study reversed the head to the vehicle-outboard side and tested an inboard captive-hex-nut pocket in the existing monoblock/cap stack. The resulting geometry-only candidate is documented in `compact-v2-mecanum-outboard-drive-captive-nut-candidate-v1.md`.

The two0.5 mm residual floors remain unqualified. No drive standard, bit, material, thread, preload, torque, locking feature, head-bearing strength, pull-through resistance, fatigue capacity, joint capacity, structural release or manufacturing release is selected or authorized.
