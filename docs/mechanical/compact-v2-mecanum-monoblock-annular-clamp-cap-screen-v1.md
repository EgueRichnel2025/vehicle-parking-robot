# Compact V2 Mecanum external clamp-cap geometry screen V1

## Purpose

Compare two external clamp-cap geometries intended to give the nine candidate attachment sites a more usable head/washer bearing envelope without changing the existing Mecanum monoblock candidate:

1. A continuous annular bridge covering the broad radial region between the hub aperture and the side-plate perimeter.
2. A compact nine-lobe hub cap: a central annular web connected to nine integral circular head-seat lobes located at the inherited shaft-clearance candidate centres.

This is a geometry screen only. Neither cap architecture is selected, modelled as a manufactured part, nor structurally validated.

## Source and artefacts

- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend`
- Reference centres: `simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv`
- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_annular_clamp_cap_screen_v1.py`
- Report: `simulation/results/compact_v2_mecanum_monoblock_annular_clamp_cap_screen_v1.json`
- Tests: `tests/test_mecanum_monoblock_annular_clamp_cap_screen_v1.py`

Reproduce from the repository root:

```bash
blender -b --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_annular_clamp_cap_screen_v1.py
pytest -q tests/test_mecanum_monoblock_annular_clamp_cap_screen_v1.py
```

## Shared interface assumptions

Both cap families use the same 16 monoblock interfaces and nine inherited candidate centres per interface (144 total). The illustrative shaft-clearance diameter is 3.2 mm. Head/washer footprint tests use a 0.5 mm planar edge-margin input and a 0.5 mm raster grid with a half-cell-diagonal conservative buffer.

The cap planform is rasterized after removing the nine shaft-clearance openings. Its underside support area is the intersection of that cap planform with the actual outer planar face of the monoblock. This is a projected contact-area census; it does not establish contact pressure or support stiffness.

## Architecture comparison

| Geometry | Head/washer envelope | Sites supported | Minimum underside area supported | Minimum supported fraction |
|---|---:|---:|---:|---:|
| Full annular bridge, inner radius 19.6 mm, outer radius 43.7 mm | 6 mm | 144 / 144 | 1910 mm² | 41.95% |
| Full annular bridge | 8 mm | 128 / 144 | 1910 mm² | 41.95% |
| Full annular bridge | 10 mm | 0 / 144 | 1910 mm² | 41.95% |
| Nine-lobe hub cap, lobe radius 4.5 mm | 6 mm | 144 / 144 | 585.5 mm² | 93.23% |
| Nine-lobe hub cap, lobe radius 5.0 mm | 8 mm | 144 / 144 | 639.75 mm² | 88.89% |
| Nine-lobe hub cap, lobe radius 6.0 mm | 10 mm | 144 / 144 | 744.25 mm² | 79.05% |

The full annular bridge is a single connected annulus, but only about 42% of its planar underside is directly backed by the monoblock face. Much of the annular planform would bridge the gaps between the monoblock ring and its radial arms. No plate bending or stiffness has been calculated.

The nine-lobe hub cap is a smaller single connected planform: a central annular web (inner radius 19.6 mm, outer radius 22.5 mm) joined to nine circular lobes centred on the reference attachment locations. The 5.0 mm lobe radius case accommodates the illustrative 8 mm head/washer envelope at all 144 sites while retaining approximately 88.9% projected underside support.

The 6.0 mm lobe radius case can accommodate an illustrative 10 mm envelope, but its minimum radial extent reaches about 18.42 mm, intruding approximately 1.18 mm inside the nominal 19.6 mm central aperture radius. This may be incompatible with the hub/shaft/service envelope and must not be accepted without a separate clearance audit.

The 5.0 mm lobe case also intrudes locally by about 0.182 mm inside the nominal central aperture radius. This is small but not ignored; it must be checked against the actual hub sleeve, shaft, dust seals and service access in a full assembly.

## Axial and radial packaging

Two caps are assumed per wheel assembly, one on each outer wheel face. The screen compares these per-side thicknesses:

| Cap thickness per side | Resulting maximum axial width | Remaining margin to 44 mm |
|---:|---:|---:|
| 1.00 mm | 42.742 mm | 1.258 mm |
| 1.25 mm | 43.242 mm | 0.758 mm |
| 1.50 mm | 43.742 mm | 0.258 mm |
| 1.75 mm | 44.242 mm | -0.242 mm (fail) |

The 1.5 mm option technically fits the nominal package but leaves only about 0.258 mm before tolerances, flatness, deflection or manufacturing variation. A 1.25 mm cap leaves about 0.758 mm nominal margin and is the more conservative geometric packaging case, but no strength or stiffness follows from that observation.

The full annular bridge outer radius is 43.7 mm, leaving 0.5 mm nominal radial clearance to the 44.2 mm tread radius. The nine-lobe cap is much smaller radially: even using 6 mm lobes, its maximum radial extent is approximately 31.30 mm. Its inner aperture overlap is the more important unresolved clearance.

## Interpretation and next gate

The nine-lobe hub cap is the stronger geometric direction to investigate: its planform follows the hub ring and nine inner arm roots, has one connected region, and gives a larger head/washer envelope while keeping most of its underside projected onto the monoblock face. The full annular bridge wastes planform in unsupported spans and is not preferred by this screen.

The 5.0 mm lobe radius / 1.25 mm cap thickness case is a useful geometry candidate for the next CAD step. This is not a selected fastener design. Its approximately 0.182 mm central-aperture intrusion, nine 3.2 mm clearance holes, 0.5 mm assumed edge margin, cap support distribution and 0.758 mm axial package margin all require further verification.

The next stage should generate the separate cap solid, independently validate its one-piece topology, hole positions, planform contact, hub clearance and wheel package, then inspect its assembly and service/tool access. No holes are to be cut into the existing monoblock or side plate at this stage.

## Non-authorizations

- No cap architecture or cap material is released.
- No fastener standard, thread, head, washer, preload or tightening method is selected.
- No bearing pressure, cap stiffness, monoblock load transfer, side-plate bending, fatigue or joint capacity is validated.
- Bearing selection and axle-pin axial retention remain open.
- Loaded movement, structural release and manufacturing release remain unauthorized.
