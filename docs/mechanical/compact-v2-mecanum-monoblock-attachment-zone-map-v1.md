# Compact V2 Mecanum monoblock attachment-zone map V1

## Purpose

Map locations where a small axial fastener clearance could geometrically fit through the common planar face of each fused external-spider monoblock and its side plate. The map distinguishes a face-only hole candidate from a candidate whose normal-to-plate path also avoids projected internal wheel components.

This is an exploratory geometric screen. It does not select a screw, thread, joint type or bolt pattern, and does not establish structural adequacy.

## Inputs and artefacts

- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend`
- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_attachment_zone_map_v1.py`
- JSON report: `simulation/results/compact_v2_mecanum_monoblock_attachment_zone_map_v1.json`
- Reference candidate coordinates: `simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv`
- Tests: `tests/test_mecanum_monoblock_attachment_zone_map_v1.py`

Reproduce from the repository root:

```bash
blender -b --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_attachment_zone_map_v1.py
pytest -q tests/test_mecanum_monoblock_attachment_zone_map_v1.py
```

## Geometric method

Each of the 16 monoblock/side-plate pairs is evaluated in local XZ coordinates on its coincident local-Y contact plane.

1. Rasterize the actual common planar face area of the monoblock and matching side plate. Existing axle openings are absent from the plate face mesh and therefore excluded.
2. Screen circular fastener-clearance envelopes over five illustrative diameters (2.5, 3.0, 3.2, 4.0 and 5.0 mm) and three independent planar edge margins (0.5, 1.0 and 1.5 mm).
3. Apply a conservative circular erosion on a 0.5 mm grid, including a half-cell-diagonal buffer of approximately 0.354 mm.
4. Run a standoff-only projection screen, then a stricter full internal-component projection screen.

The strict projection screen checks the normal-to-side-plate corridor against the projected silhouettes of, per wheel, 18 axial standoffs, 18 cartridges, nine rollers, nine axle pins and one hub sleeve. It is deliberately more restrictive than a blind or short screw that terminates inside the side plate. The projection does not resolve actual screw geometry or thread engagement.

## Results

### Sweep of complete internal projection corridors

| Illustrative clearance diameter | Planar edge margin | Interfaces with at least one corridor | Candidate-centre regions | Valid centre-grid cells |
|---:|---:|---:|---:|---:|
| 2.5 mm | 0.5 mm | 16 / 16 | 160 | 1792 |
| 2.5 mm | 1.0 mm | 16 / 16 | 128 | 192 |
| 2.5 mm | 1.5 mm | 0 / 16 | 0 | 0 |
| 3.0 mm | 0.5 mm | 16 / 16 | 160 | 896 |
| 3.0 mm | 1.0 mm | 0 / 16 | 0 | 0 |
| 3.2 mm | 0.5 mm | 16 / 16 | 144 | 512 |
| 3.2 mm | 1.0 mm | 0 / 16 | 0 | 0 |
| 3.2 mm | 1.5 mm | 0 / 16 | 0 | 0 |
| 4.0 mm | 0.5 mm | 0 / 16 | 0 | 0 |
| 4.0 mm | 1.0 mm | 0 / 16 | 0 | 0 |
| 4.0 mm | 1.5 mm | 0 / 16 | 0 | 0 |
| 5.0 mm | all tested margins | 0 / 16 | 0 | 0 |

The table shows how quickly the apparent corridors disappear as either clearance diameter or edge margin increases. In particular, no 3.2 mm candidate remains when the planar edge margin is increased from 0.5 to 1.0 mm.

### Nine-site reference map

For the illustrative 3.2 mm clearance diameter and 0.5 mm planar edge-margin case, the strict projection screen finds nine disconnected candidate-centre regions on every one of the 16 interfaces. The CSV contains 144 representative coordinates in wheel-local XZ coordinates.

The nine representative points have:

- radial positions approximately 24.42–25.30 mm from wheel centre;
- angular gaps approximately 38.2–41.4 degrees;
- minimum centre-to-centre spacing approximately 16.12 mm;
- candidate-centre region areas of only 0.5–1.5 mm² on the 0.5 mm raster.

The regular nine-position distribution is a useful starting geometry for a more detailed attachment concept. However, the small centre-region areas show that the clearance is highly constrained. A valid grid point is not a tolerance-robust hole location.

## Interpretation and design gate

There are candidate corridors on all faces only in the smaller-diameter, small-edge-margin part of the sweep. The 3.2 mm / 0.5 mm case is a useful reference layout for further study, not a recommended or selected fastener size. The edge-margin value is an input to the sensitivity study, not a material-dependent design criterion.

The stricter projection screen is not a 3D fastener simulation. It does not include countersinks, heads, washers, nuts, drill runout, tool access, thread forms, clamping load or a tolerance stack. The side plates are still 3 mm geometric proxies; blind-thread engagement in that thickness has not been checked. A through-fastener corridor is likewise not accepted by this screen alone.

No fastener pattern, attachment method, material, preload, joint stiffness, local plate bending, bearing pressure, tear-out, fatigue or load-transfer capacity has been evaluated. The existing monoblock radial overhang, tight tread margin, thin clipped standoff wall and sideplate-edge warnings remain open.

## Release status

- Fastener pattern selected: no.
- Blind-thread feasibility validated: no.
- Through-fastener path validated: no.
- Joint capacity or carrier load path validated: no.
- Structural and manufacturing release: not authorized.

The next step is to refine the 9-site reference candidates at higher geometric resolution, overlay the actual drill/head/tool envelopes, and determine whether a blind attachment, a separate clamp plate or a redesigned carrier is even geometrically practical before any strength calculation.
