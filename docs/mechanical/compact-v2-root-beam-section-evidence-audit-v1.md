# Compact V2 — root beam section evidence audit (V1)

**Status:** Blender proxy geometry audited; physical section and material gauges remain unverified.

## Geometry recovered from the saved scene

The audit inspected all eight `CONSTANT_SECTION_ARM_OUTER_BEAM_PROXY` meshes in `compact_v2_distal_reeving_positive_axial_stop_study_v1.blend`. Every proxy has an outer envelope of approximately **149 × 54 × 16 mm** and a hollow central region at the M5 attachment rows.

Cross-section ray samples were taken at the four M5 row positions, 3 mm axially clear of each bore to avoid sampling the bore itself. The resulting proxy skin measurements are:

| Proxy feature | Measured mesh thickness |
|---|---:|
| Side webs, representative midspan | 6.80–6.91 mm |
| Bottom skin | 0.96 mm |
| Top skin | 2.98 mm |
| Central cavity height | approximately 12.0 mm |

The M5 rows are at root-local Y = ±15 mm, inside the central cavity rather than through the side webs. The M5 fastener axis is the beam-local Z direction, so each fastener passes through two separated skins with a nominal internal gap of about 12 mm.

## What this means for the joint

The 16 mm outside depth cannot be used as a single effective bearing thickness. The current geometry has a thin lower skin and a thicker upper skin. The bolt-group demand is transmitted through these skins unless another load-spreading feature is introduced.

There is currently **no internal crush sleeve or compression spacer** between the skins. A through-bolt preload can therefore pull the skins together and distort the hollow section; transverse joint load can also cause local bearing, tear-out, skin bending and bolt bending. These mechanisms are not captured by the existing single-thickness `F/(d·t)` calculation.

A conceptual crush sleeve is the next packaging study. It should bridge the inner-face gap, fit around the M5 shank, clear the cavity side webs and provide controlled end contact. It does not by itself establish tear-out or fatigue capacity.

## Critical limitation

These dimensions describe the **current Blender proxy**, not a measured physical arm, manufacturing drawing or supplier profile. The unusual asymmetry (roughly 1 mm bottom skin versus 3 mm top skin) must not be transferred into a real design as an assumed gauge. The physical section profile, wall thicknesses, material, and any internal reinforcements still need traceable measurement or a released drawing.

## Evidence and tests

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_root_beam_section_evidence_v1.py`
- JSON: `cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json`
- Tests: `tests/test_compact_v2_root_beam_section_evidence_audit_v1.py`

The audit covers all eight arms. It does not calculate structural capacity, authorize loaded motion, or release vehicle lifting/manufacturing.
