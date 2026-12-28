# Compact V2 Mecanum monoblock / side-plate interface area census V1

## Purpose

Measure the planar mesh-face area available at the 16 geometric interfaces between the fused external-spider monoblocks and their matching Mecanum side plates. This is a geometry census to prepare the attachment-architecture study. It does not choose fasteners or prove a load path.

## Inputs and reproduction

- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend`
- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_sideplate_interface_area_v1.py`
- Report: `simulation/results/compact_v2_mecanum_monoblock_sideplate_interface_area_v1.json`
- Tests: `tests/test_mecanum_monoblock_sideplate_interface_area_v1.py`

Run from the repository root:

```bash
blender -b --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_sideplate_interface_area_v1.py
pytest -q tests/test_mecanum_monoblock_sideplate_interface_area_v1.py
```

The audit pairs monoblocks and side plates by robot end, wheel position and face side. It reads each mesh's local-Y contact boundary and sums polygon areas whose vertices lie within 0.0001 mm of the paired plane.

## Results

| Metric | Result |
|---|---:|
| Monoblocks | 16 |
| Side plates | 16 |
| Matched interfaces | 16 |
| Maximum contact-plane deviation | 0 mm |
| Monoblock planar face area per interface | 2071.3674–2071.3677 mm² |
| Side-plate planar face area per interface | 4772.2461–4772.2463 mm² |
| Monoblock face-area / plate face-area ratio | approximately 43.4045% |

The very small variation between interfaces is numerical mesh precision. The paired contact planes are coincident in the saved geometry.

## Interpretation — important limitation

The measured values are sums of planar polygon areas on each separate mesh. They are **not** the Boolean intersection of the two projected face regions and must not be described as the true effective contact area. In particular, the side-plate mesh contains axle openings and other proxy features; this audit does not subtract their projected footprints from the monoblock area.

The ratio is a scale comparison only. It is not a contact-pressure estimate, a friction capacity, a bolt-group capacity or evidence that the monoblock can transfer wheel loads into the plate.

## Decisions not made

- No fastener type, diameter, count, coordinates, edge distance or tool-access envelope has been selected.
- No weld geometry, clamp preload, friction coefficient or joint stiffness is defined.
- No local side-plate bending, bearing pressure, tear-out, fatigue or carrier stress is evaluated.
- No pin axial retention or bearing arrangement is defined.
- Structural release, loaded motion and manufacturing release remain false.

## Next design gate

The next study must calculate actual projected face overlap (including plate openings), identify usable attachment zones that avoid roller bores and standoff envelopes, and screen candidate fastener/tool-access geometry against the tread and side-plate radial envelopes. Only after that geometric gate should load inputs and joint-strength calculations be attempted.
