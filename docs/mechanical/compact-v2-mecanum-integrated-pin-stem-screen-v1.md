# Compact V2 Mecanum — integrated pin-end stem screening V1

**Date:** 30 December 2026  
**Status:** `STEM_ONLY_RETROFIT_REJECTED_BY_STRUCTURAL_INTERSECTION_AND_DISCONNECTED_SUPPORT`  
**Decision:** The tested Ø7.95 mm stem-only geometry is rejected as a retrofit. It does not connect to the existing standoff, intersects the side plate and wheel ring, and has no validated assembly or retention method.

## 1. Purpose and source preservation

After the 14 × 14 mm local keeper cap in the preceding study was rejected, this screen removes the plate and four-fastener pattern. It asks whether a simple cylindrical end-stop, placed in the existing support tunnel, can capture the pin end without an external cap.

The study is geometry-only. It reads the original V3 scene and the PR #34 pin-end/site measurements, then saves a separate candidate scene. The original source scene SHA-256 is unchanged.

**Source scene**  
`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`

**Separate candidate scene**  
`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_integrated_pin_stem_screen_v1.blend`

## 2. Candidate geometry

A cylindrical stem is placed coaxially in each existing support tunnel:

| Parameter | Study value |
|---|---:|
| Stem diameter | 7.95 mm |
| Stem length over 144 ends | 10.719296–10.723710 mm |
| Nominal gap to pin end | 0.10 mm |
| Cylinder segments | 128 |
| Candidate count | 144 stems for 72 pins |

The length is derived from the measured tunnel-to-pin-end recess, less the nominal 0.10 mm stop gap. The stem itself is a closed, one-component mesh with zero non-manifold edges.

The previous discrete tunnel screen remains the only clearance basis: 19,904 ray hits, minimum sampled bore radius 4.035442 mm, stem radius 3.975 mm, and minimum sampled radial clearance 0.060442 mm. This is not a continuous bore proof, press fit, interference fit, tolerance or retention-force qualification.

## 3. Connection to the existing support

A Blender EXACT union of the representative stem with its matching integrated standoff produces a closed manifold mesh but leaves **two connected components**. The existing sampled clearance means the stem does not contact or mechanically join to the standoff in this geometry.

| Union result | Value |
|---|---:|
| Connected components | 2 |
| Non-manifold edges | 0 |
| Union volume | 785.329622 mm³ |

A two-component union is not a connected carrier or a positive retention path. The stem would remain an unrestrained insert unless a separate attachment or a different fit were designed and qualified.

## 4. Interference against existing structure

The 144-stem BVH mesh screen reports 52,998 triangle-pair overlaps. All 144 candidate stems overlap the surface meshes of their corresponding side plates and external spider reinforcement monoblocks. This is a surface-intersection screen, not a volumetric calculation for all 144 sites.

For one representative end (`Front / front_left / 00 / NEG`), Blender EXACT intersection probes give:

| Existing part | Intersection volume | Interpretation |
|---|---:|---|
| Side plate | 129.310313 mm³ | Positive closed-volume intersection |
| Drive-wheel ring | 532.101832 mm³ | Positive closed-volume intersection; equal to the candidate stem volume at reported precision |
| External spider reinforcement monoblock | 45.666447 mm³ with object rotation retained; 0 mm³ after baking the candidate rotation | Boolean classification is transform-sensitive; not accepted as a confirmed volume |
| Matching axle pin | 0 mm³ | No positive intersection in this representative probe |
| Matching support cartridge | 0 mm³ | No positive intersection in this representative probe |

The side-plate and drive-wheel-ring classifications persist with and without applying the candidate object's rotation before the Boolean operation. The monoblock result changes when the rotation is baked into the candidate mesh, so that result is explicitly treated as method-sensitive and is not used as a confirmed solid intersection. The all-site BVH surface-overlap screen still records contact with the monoblock at all 144 ends.

## 5. Decision

The stem-only geometry is rejected as a drop-in retrofit for two independent reasons:

1. It does not connect to its intended standoff at the screened 7.95 mm diameter; the Boolean union remains two separate components.
2. It intersects existing side-plate and drive-wheel-ring geometry, with all 144 sites showing surface overlaps against side plates and reinforcement monoblocks.

Increasing stem diameter to seek contact would change the fit basis and cannot be assumed to resolve the structural conflicts. Adding a flange or screw head would also require a new tool-access and support design. No press fit, thread, fastener, material, pin-end load capacity or assembly sequence is selected. A solid stop could require a split/removable carrier to be installed after the pins, but that assembly approach has not been modelled or validated.

Pin retention and roller/bushing thrust remain separate open interfaces. The bushing/thrust arrangement is not changed by this screen.

`ROB-02` and `MOB-01` remain `BLOCKED`. No measured axial load, material allowable, structural FEA, fatigue assessment, physical test, manufacturing release or loaded operation is authorized.

## 6. Reproduction and evidence

From the repository root:

```bash
blender -b -t 2 cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_integrated_pin_stem_screen_v1.py
python3 -m pytest -q tests/test_mecanum_integrated_pin_stem_screen_v1.py
```

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_integrated_pin_stem_screen_v1.py`
- Report: `simulation/results/compact_v2_mecanum_integrated_pin_stem_screen_v1.json`
- Candidate scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_integrated_pin_stem_screen_v1.blend`
- Tests: `tests/test_mecanum_integrated_pin_stem_screen_v1.py`
- Previous site/tunnel source: `simulation/results/compact_v2_mecanum_pin_keeper_cap_packaging_v1.json`
