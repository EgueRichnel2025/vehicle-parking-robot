# Compact V2 Mecanum monoblock / side-plate projected overlap V1

## Purpose

Refine the preceding planar face-area census by calculating the actual projected intersection between each monoblock's planar interface mesh and its matching side-plate planar interface mesh. The calculation explicitly excludes areas where the side plate has no face triangles, including its openings.

This remains a geometry-only study. It does not model loaded contact, pressure, friction, flatness, joint preload or attachment capacity.

## Method

- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend`
- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_sideplate_projected_overlap_v1.py`
- Report: `simulation/results/compact_v2_mecanum_monoblock_sideplate_projected_overlap_v1.json`
- Tests: `tests/test_mecanum_monoblock_sideplate_projected_overlap_v1.py`

For each of the 16 paired interfaces, the script:
1. Finds the coincident local-Y plane from the matching monoblock and side plate.
2. Selects mesh polygons whose vertices lie within 0.0001 mm of that plane.
3. Tessellates the polygons into local-XZ triangles.
4. Uses triangle bounding boxes to reject disjoint pairs.
5. Clips each candidate triangle pair and sums positive intersection areas.

The mesh tessellations partition each planar face; the pairwise triangle intersections therefore measure projected common area rather than simply comparing the two face-area totals.

## Results

| Metric | Result |
|---|---:|
| Paired interfaces | 16 / 16 |
| Maximum contact-plane deviation | 0 mm |
| Projected overlap area, minimum | 1990.504477 mm² |
| Projected overlap area, maximum | 1990.504485 mm² |
| Mean projected overlap area | 1990.504481 mm² |
| Overlap as fraction of monoblock planar face | 96.09615% |
| Projected monoblock area without plate-face overlap | approximately 3.90385% |

The overlap is consistent across all 16 interfaces to within approximately 0.000008 mm². The non-overlapping portion is a geometric unsupported projection relative to the side-plate face mesh; it must not be interpreted as a measured structural defect or allowable overhang.

## Engineering interpretation

The first area census measured about 2071.3675 mm² of planar face area on each monoblock. The refined projected overlap is about 1990.5045 mm². The difference matters: using the monoblock face area alone would overstate the area directly backed by the side-plate mesh by about 3.9%.

This does not establish that the remaining overlap is a viable joint. Fastener holes, local plate stiffness, edge distances, contact pressure, clamp load, friction, shear transfer, bending and fatigue remain unanalysed. A planar projected overlap is only a geometric prerequisite.

## Reproduction

```bash
blender -b --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_sideplate_projected_overlap_v1.py
pytest -q tests/test_mecanum_monoblock_sideplate_projected_overlap_v1.py
```

## Next design gate

Map the non-overlapping regions and candidate attachment zones in local XZ coordinates. Screen possible fastener/tool-access envelopes against the roller bores, cartridge/standoff geometry, side-plate outer edge and 44.2 mm tread radius. Do not select hardware or claim a load path until those geometric checks and the load inputs are available.

## Release status

No fastener layout is selected. No joint capacity, carrier load path, material, bearing, pin retention, structural release or manufacturing release is authorized.

## Facet backing classification refinement

The projected-overlap audit also classifies each tessellated monoblock face triangle by its overlap with the side-plate face mesh:

| Metric | Result across 16 interfaces |
|---|---:|
| Fully backed monoblock triangles | reported per interface in JSON |
| Partially backed monoblock triangles | 2376 total |
| Fully unbacked monoblock triangles | 32 total (2 per interface) |
| Unbacked projected area per interface | 80.863077–80.863085 mm² |

The approximately 80.8631 mm² unbacked area per interface equals the monoblock planar face area minus its projected overlap with the side-plate face mesh. It is not assumed to be a single contiguous region. The per-triangle classification is a geometric coverage diagnostic, not a stress or load-sharing model.

The audit does not yet output a continuous boundary of the unsupported region or propose a bolt pattern. That is the next geometric task: map these facets in local XZ and determine whether any attachment zones can be placed with acceptable edge distance and clearance to the roller and standoff envelopes.

## Unbacked-area centroid

The audit now calculates the area-weighted centroid of the monoblock face area that is not covered by the side-plate face mesh, by subtracting the first moments of all clipped triangle intersections from the original monoblock triangles.

For the first interface the centroid is approximately `(X=+0.0008 mm, Z=-0.0005 mm)`; the 16 interfaces remain symmetric within numerical tolerance. This near-origin centroid indicates that the missing projected support is distributed around the wheel centre rather than being one large isolated patch. The fully unbacked triangles occupy only a small local patch, while most of the uncovered area is represented by partially backed facets around the outer face boundary.

This is still a projected-area centroid, not a contact-pressure centroid. The partial-facet bounding envelope is conservative and must not be treated as the exact outline of the unsupported region.
