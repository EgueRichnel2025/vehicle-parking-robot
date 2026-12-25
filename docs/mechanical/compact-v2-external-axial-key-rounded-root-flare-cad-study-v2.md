# Compact V2 — rounded-corner tongue-root flare CAD study V2

**Status:** separate V3-derived CAD concept with independent reopen validation. This scene does not replace either the V3 baseline or the sharp-sided tapered-root concept V1. No structural, loaded-operation or manufacturing release is authorized.


> **Profile integrity gate:** `ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED`. The earlier arc generator omitted quarter-arc endpoints; prior rounded-geometry evidence is not accepted as evidence of a true rounded-rectangle profile unless the current source/scene/independent-validation hashes all pass. See `compact-v2-external-axial-key-rounded-root-flare-profile-integrity-v1.md`.

## Geometry

The V2 concept retains a nominal 0.5 mm flare height and the same plan dimensions as the sharp-sided study, while radiusing the plan corners of both flares and mortise-entry reliefs:

- root footprint: **5.0 × 3.0 mm**;
- root-side plan corner radius: **0.4 mm**;
- original tongue body: **4.0 × 2.0 × 2.55 mm**;
- tongue-body plan corner radius: **0.2 mm**;
- matching lower mortise-entry relief: **5.4 × 3.4 mm**;
- entry-relief plan corner radius: **0.6 mm**.

There are eight flares total (four per cheek, upper and lower) and eight matching reliefs (four each in the upper and lower caps). The upper mortise/headwell land remains the V3 nominal value of **0.5215 mm**.

The corners in plan are rounded; the flare is still a lofted rounded-rectangle frustum, not a true circular root fillet or a controlled structural blend radius. Its local transition stress is unknown.

## Boolean and topology method

An initial sequential-Boolean build created non-manifold edges on the negative-side cheek when the four flares were added one at a time. Individual flare tools were manifold, but one particular order of sequential unions generated T-junctions. The builder was changed to join the four disconnected flare shells into one multi-component operand and perform one exact UNION per cheek. The saved solids now pass the manifold checks on both sides.

The matching mortise-entry reliefs are still applied as exact separate DIFFERENCE operations to the upper and lower caps.

## Verified geometry results

| Check | Result |
|---|---:|
| Root flares | 8 |
| Matching rounded entry reliefs | 8 |
| Web between the two X-station reliefs | 0.60 mm |
| Vertical separation from entry-relief top to M6 headwell start | 0.70 mm |
| Four cheek/cap exact Boolean intersections | 0 mm³ |
| Twelve M6 shaft/head/nut proxy intersections with upper cap | 0 mm³ |
| Modified structural solids | 4 closed, single-component, positive-volume solids |
| Discrete telescope moving-stage checks | 160 exact pairs, 0 collisions across 5 frames |
| Independent saved-scene reopen validation | passed all checks |

The reopen validator checks the saved-scene hash, corner radii, topology, exact cheek/cap intersections, all twelve fastener proxy envelopes and the same five discrete telescope frames.

A follow-on all-telescope envelope audit extends this to every saved front/rear stage at all four corners. It screens 1,280 clamp/stage pairs across the same five frames, using AABB separation for all pairs and exact Boolean intersections for the nine candidates; all nine are collision-free. See `compact-v2-external-axial-key-rounded-root-flare-all-telescope-envelope-v1.md`.

A separate vehicle proxy audit checks all four modified clamp solids against fourteen selected front chassis/underbody/rail/body proxies at frame 121. All 56 AABB pairs are disjoint; the nearest selected proxy remains the front yaw-bearing housing at 108 mm. See `compact-v2-external-axial-key-rounded-root-flare-vehicle-envelope-v1.md`.

## Interpretation and limitations

The rounded plan corners improve the geometric detail of the concept but do not demonstrate a safer or stronger root. The 0.60 mm cap web between entry reliefs is narrow and has not been strength-qualified. The 0.90 mm Z separation to the headwell start is a geometric dimension, not an allowable wall thickness.

The scene remains a Blender proxy. There is no local FEA solver available on the target PC; no root stress, notch stress, cap flexibility, contact pressure, fatigue or material allowable has been validated. The added flare changes joint stiffness, and the earlier fixed-load section-sizing result does not recalculate load redistribution. M6 head and tool fit remain unresolved. Five discrete frames do not establish continuous collision freedom or a complete yaw/vehicle envelope.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend`
- Render: `assets/renders/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2/rounded_root_flare.png`
- Builder report: `cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.py`
- Independent validation: `cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2_validation.json`
- Tests: `tests/test_compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.py`
- Related sharp-sided concept: `compact-v2-external-axial-key-tapered-root-flare-cad-study-v1.md`
- V3 sizing sensitivity: `compact-v2-external-axial-key-v3-tapered-root-flare-sizing-screen-v1.md`
