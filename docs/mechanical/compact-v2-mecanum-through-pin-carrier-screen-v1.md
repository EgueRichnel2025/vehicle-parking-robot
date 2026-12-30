# Compact V2 Mecanum — through-pin shared-carrier packaging screen V1

**Date:** 30 December 2026  
**Status:** `THROUGH_PIN_SHARED_CARRIER_GEOMETRY_SCREEN_COMPLETE_RETENTION_AND_STRUCTURAL_RELEASE_BLOCKED`  
**Decision:** A geometry-only through-pin/shared-carrier candidate has been built for all eight Mecanum wheel assemblies. It is a more coherent packaging path than the rejected local cap and stem retrofits, but it is not a selected or released mechanical design.

## 1. Purpose and preserved references

PR #34 rejected a local keeper cap; PR #35 rejected a simple coaxial stem retrofit. This study tests a different architecture: extend each pin continuously through both support tunnels, create a coaxial passage through each root-integrated side plate and its external spider monoblock, then combine the perforated plate and monoblock into one shared side carrier.

The original V3 scene remains read-only. The build starts from the separate root-integrated candidate scene and creates another independent candidate scene:

- V3 source: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`
- Base root-integrated scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_standoff_root_integrated_candidate_v1.blend`
- Through-pin candidate: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend`

The V3 source SHA-256 before and after the build matches. The base scene and site-measurement report are also recorded by SHA-256 in the JSON.

## 2. Candidate geometry

| Parameter | Study value |
|---|---:|
| Wheel assemblies | 8 |
| Side carriers | 16 |
| Roller pins / continuous shafts | 72 / 72 |
| Pin-end sites | 144 |
| Through-bores | 144 (nine per side carrier) |
| Through-bore diameter | 8.088530 mm |
| Existing pin diameter range | 7.888637–7.889192 mm |
| Extended shaft length range | 71.131908–71.140678 mm |
| Extension beyond original support outer face | 9.5 mm per end (geometry parameter) |
| Resulting shaft projection beyond combined carrier face | 0.730017–1.703954 mm |
| Boolean method for carrier drilling/assembly | Blender `MANIFOLD` |

Each carrier is created by drilling nine coaxial passages through a copy of the root-integrated side plate and a copy of the matching external spider monoblock. The monoblock is perforated separately and then unioned to the perforated side plate. In the final carrier object, the union result is a single connected closed mesh.

## 3. Topology and Boolean cleanup

All 16 final side carriers are verified as:

- one connected component each;
- zero non-manifold edges;
- zero boundary edges;
- closed manifold meshes.

Four carrier unions initially contained an isolated coplanar Boolean remnant: five vertices, six edges and three faces, with approximately 0.00403 mm² surface area, effectively zero volume (maximum observed about 1.1 × 10⁻¹⁵ mm³), and maximum extent below 0.31 mm. These four numerical slivers were removed by an explicit, logged cleanup rule. The rule accepts removal only for isolated components meeting **all** of these limits: at most eight vertices, at most five faces, volume ≤ 10⁻⁸ mm³, area ≤ 0.01 mm² and maximum extent ≤ 0.4 mm.

The JSON report preserves the per-carrier details of every removed island and the pre-/post-cleanup topology. Four slivers were removed in total; the aggregate removed surface area is 0.016119 mm². No larger component was removed.

## 4. Continuous shaft packaging

The 72 original short pin proxies are hidden in the candidate scene and replaced by 72 continuous cylindrical shaft proxies. Each proxy spans the two outer support faces and extends outward beyond them. At the outer face of the combined carrier, all 144 shaft ends have positive nominal geometric projection:

| Measure | Result |
|---|---:|
| Minimum projection beyond carrier | 0.730017 mm |
| Maximum projection beyond carrier | 1.703954 mm |
| Ends with positive projection | 144 / 144 |

This proves only that the cylindrical shaft proxy emerges beyond the current carrier mesh in the nominal candidate. It does **not** establish adequate length for a real retainer, a groove, thread, washer, nut, head, bearing seat, tool or installation/removal motion. The minimum available projection is particularly limited and must be compared against a real retention standard and service envelope before the shaft length is frozen.

## 5. Interference screens

Sixteen representative Exact Boolean probes were run: the two pin ends for the central pin (`00`) at each of the eight wheel assemblies. All 16 probes returned zero positive intersection volume at the reported precision.

A per-wheel BVH surface screen compared all 72 extended shafts with the remaining visible mesh obstacles within each `DRIVE_CORNER_ROOT`: rollers, cartridges, drive-wheel rings, hubs and other retained same-wheel components. It returned **zero shaft surface overlaps**, across zero triangle-pair hits.

These are not continuous tolerance proofs. The BVH check is scoped to same-wheel root children; it does not establish vehicle-global chassis clearance, service-tool access, installation/removal motion, suspension motion, or clearances under tolerance and deflection. The Exact Boolean probes cover representative pins, not all 72 shafts as a volume-intersection sweep.

## 6. Decision and outstanding work

The shared-carrier through-pin concept is the first of the recent pin-end studies to produce all 16 closed, single-component carrier meshes with a continuous shaft proxy through both ends and no detected same-wheel surface overlap. It is therefore retained as a candidate architecture for further study, not approved as a design.

The following items remain open:

1. Select and model a positive retention feature at the protruding pin ends (for example, a standard-specific groove/retainer or threaded end), including minimum edge distances, bearing seats and installation/removal sequence.
2. Check actual retainer geometry, local support thickness, tool approach, and vehicle-global service access. The current 0.730–1.704 mm projection is only a geometric envelope and may be insufficient for a real retainer stack.
3. Reassess the pin section and fatigue/stress concentration if a groove or thread is introduced; the present continuous shaft is an unmodified cylinder proxy.
4. Define the independent roller/bushing thrust path. The through-pin arrangement does not close the roller axial-thrust interface or retain the bushing in the roller.
5. Obtain actual material specifications, measured axial/radial loads, qualified fits/tolerances, structural analysis and physical validation.

`ROB-02` and `MOB-01` remain `BLOCKED`. No bearing, bushing, fastener, retainer, material, fit, preload, allowable stress, FEA, fatigue life, manufacturing release or loaded operation is selected or authorized.

## 7. Reproduction and evidence

From the repository root:

```bash
blender -b -t 2 cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_standoff_root_integrated_candidate_v1.blend --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_through_pin_carrier_screen_v1.py
python3 -m pytest -q tests/test_mecanum_through_pin_carrier_screen_v1.py
```

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_through_pin_carrier_screen_v1.py`
- Report: `simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json`
- Candidate scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend`
- Tests: `tests/test_mecanum_through_pin_carrier_screen_v1.py`
- Pin-end site input: `simulation/results/compact_v2_mecanum_pin_keeper_cap_packaging_v1.json`
