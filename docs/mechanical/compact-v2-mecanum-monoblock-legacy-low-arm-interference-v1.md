# Compact V2 Mecanum monoblock interference with legacy low-pivot arms V1

## Purpose

Preserve the collision baseline discovered while integrating the nine-lobe external clamp-cap candidate. The original monoblock and cap scene uses the static low-pivot arm-proxy collection inherited from the earlier Mecanum rail-support study. This audit checks whether the collision was introduced by the new cap or was already present in the original monoblock arrangement.

## Inputs and artefacts

- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_candidate_v1.blend
- Audit: simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_legacy_low_arm_interference_v1.py
- Report: simulation/results/compact_v2_mecanum_monoblock_legacy_low_arm_interference_v1.json
- Tests: tests/test_mecanum_monoblock_legacy_low_arm_interference_v1.py

Reproduce from the repository root:

    blender -b --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_legacy_low_arm_interference_v1.py
    pytest -q tests/test_mecanum_monoblock_legacy_low_arm_interference_v1.py

## Method

Each wheel-side cap and its source monoblock are paired with the corresponding legacy low-pivot arm beam by robot end and wheel signs. The audit uses a world-space AABB broad phase followed by a BVHTree built from each mesh transformed into world coordinates. This avoids comparing object-local coordinates for parts with different world transforms.

A single representative interface is also measured with an Exact Boolean intersection to quantify solid overlap volume, not only the number of overlapping surface-triangle pairs.

## Results

| Check | Result |
|---|---:|
| Caps checked | 16 |
| Source monoblocks checked | 16 |
| Legacy beam objects screened | 16 |
| Cap-to-beam intersections | 16 / 16 |
| Original monoblock-to-beam intersections | 16 / 16 |

Representative Front / front_left / LEFT exact overlap volumes:

| Pair | Exact Boolean intersection volume |
|---|---:|
| New clamp cap vs legacy beam | 170.018 mm³ |
| Original source monoblock vs same legacy beam | 415.129 mm³ |

The monoblock-to-beam overlap demonstrates that the low-pivot conflict predates the cap. The cap adds its own overlap with the same beam. This is a blocked assembly layout, not an approved contact or an inferred load-transfer joint.

## Interpretation

The low-pivot proxy path is not compatible with the current Mecanum monoblock/cap geometry. The source monoblock already intersects the beam, so deleting or shrinking only the new cap would not resolve the wheel-to-arm integration issue.

A later pivot-lift arm-path study uses a separate raised-pivot motion sequence and retains the low-pivot proxies as hidden comparison references. The cap integration candidate imports that raised-pivot collection and independently checks the active arm proxies over 181 frames. That separate result must not be confused with a correction to this legacy scene: the low-pivot layout remains blocked and is kept here as a regression baseline.

## Release status

- Legacy low-pivot arm layout accepted: no.
- Arm-to-Mecanum joint defined: no.
- Intentional load-bearing contact established: no.
- Structural or manufacturing release: not authorized.
