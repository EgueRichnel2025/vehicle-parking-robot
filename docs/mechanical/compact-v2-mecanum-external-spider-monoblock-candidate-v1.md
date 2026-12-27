# Compact V2 Mecanum External-Spider Monoblock Candidate V1

## Purpose and scope

This study replaces the 304-piece external-spider proxy arrangement with 16 fused geometric monoblocks: one part for each wheel-side face across eight Mecanum wheel assemblies. Each monoblock is assembled from one hub ring, nine radial arms and nine elliptical support pads (19 source meshes).

The result is a Blender Boolean-union geometry candidate. It is not a physical part definition, a selected material, a validated structural carrier, or authorization to manufacture.

## Source and generated artefacts

- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integrated_external_spider_candidate_v1.blend`
- Output scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_external_spider_monoblock_candidate_v1.py`
- Build report: `simulation/results/compact_v2_mecanum_external_spider_monoblock_candidate_v1.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_external_spider_monoblock_candidate_v1.py`
- Independent validation report: `simulation/results/compact_v2_mecanum_external_spider_monoblock_candidate_v1_validation.json`
- Tests: `tests/test_mecanum_external_spider_monoblock_candidate_v1.py`

## Fusion method

A collection-level Boolean was rejected because it produced disconnected shells and open edges. The accepted candidate uses sequential Exact Boolean object unions. Before each union, the operand mesh normals are recalculated with BMesh. The operation grows one connected carrier from the hub ring by alternating each radial arm with its corresponding support pad.

Each output object records the source component count (19), the fusion method, and explicit false values for physical-component, load-path, bearing, retention, structural-release and manufacturing-release claims.

## Independent reopen validation

The independent validator opens the saved `.blend` file in a fresh Blender process; it does not trust the builder's in-memory mesh state. It verifies object counts, absence of leftover proxy meshes, BMesh topology, connected components, signed volume, side-plate contact planes, local radial and axial envelopes, and BVHTree surface intersections against rollers, pins, hubs, cartridges and standoffs.

Validated results:

| Check | Result |
|---|---:|
| Fused monoblocks | 16 |
| Source proxy meshes fused | 304 |
| Rollers / replacement pins | 72 / 72 |
| Hubs | 8 |
| Cartridges / axial standoffs | 144 / 144 |
| Side plates / matched contact interfaces | 16 / 16 |
| Connected components per monoblock | 1 |
| Boundary, wire and overconnected edges | 0 |
| Signed volume per monoblock | approximately 4142.735859 mm³ |
| Maximum side-plate contact-plane deviation | 0.00000373 mm |
| Monoblock intersections with screened obstacles | 0 |
| Maximum outer diameter | 87.760236 mm |
| Tread envelope diameter | 88.4 mm |
| Minimum radial tread clearance | 0.319882 mm |
| Maximum axial width / package limit | 40.741876 / 44.0 mm |
| Remaining axial margin | 3.258124 mm |
| Maximum radial overhang beyond side plate | 0.180117 mm |

The status is `INDEPENDENT_REOPEN_VALIDATION_PASSED_MONOBLOCK_TOPOLOGY_AND_PACKAGING_GEOMETRY_ONLY`. This status applies only to the checked geometry and packaging.

## Engineering warnings and unresolved work

- The monoblock reaches approximately 0.180 mm beyond the side-plate radial envelope. This overhang is small but must be resolved or explicitly accommodated in the interface design.
- Tread radial clearance is approximately 0.320 mm. Manufacturing tolerances, deformation, runout and dynamic deflection have not been included.
- The associated inboard standoff still has a minimum local radial wall of approximately 0.288 mm and a side-plate-edge margin of approximately 0.260 mm. These remain severe geometry/manufacturing review items.
- The contact plane is geometrically coincident; no fasteners, welds, preload, joint capacity, local plate bending or load transfer have been designed.
- Axle-pin axial retention remains undefined.
- No bearing has been selected.
- No material, stress, stiffness, fatigue, buckling, thermal, bearing-life or loaded-kinematics analysis has been performed.
- The current mesh is a Boolean proxy and must not be interpreted as a manufacturing-ready solid.

## Reproduction

From the repository root:

```bash
blender -b --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_external_spider_monoblock_candidate_v1.py
blender -b --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_external_spider_monoblock_candidate_v1.py
pytest -q tests/test_mecanum_external_spider_monoblock_candidate_v1.py
```

The build and validation scripts write their respective JSON reports under `simulation/results/`. The independent validator must pass before treating the saved scene as a topology-and-packaging candidate.
