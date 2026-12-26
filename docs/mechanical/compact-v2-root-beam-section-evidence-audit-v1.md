# Compact V2 — root guide-channel section evidence audit (V1)

**Status:** Blender proxy geometry audited; physical beam section, material and manufacturing gauges remain unverified.

## Provenance of the cavity

The feature should not be interpreted as a standard RHS tube. The upstream reach-integration scene starts from a solid 146 × 54 × 16 mm beam proxy. The two-stage telescope builder then subtracts a longitudinal **40 × 12 mm guide channel** using a Boolean cutter centred 1 mm below the beam mid-height. The channel creates the sliding passage for Stage 1. The later stop-ring unions extend the measured axial envelope to approximately 149 mm.

The source and operation are:

- Upstream scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend`
- Channel builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.py`
- Boolean operation: `ROOT_GUIDE_CHANNEL_40x12`, removed from the root-beam proxy along its length.

This is a **channelled solid-beam proxy**. It is neither a physical section measurement nor a qualified hollow structural section. The observed faces and thicknesses below describe only the current Blender mesh.

## Geometry sampled in the saved scene

All eight `CONSTANT_SECTION_ARM_OUTER_BEAM_PROXY` meshes were audited. Each has an external envelope near 149 × 54 × 16 mm. Cross-section ray samples were taken at the four M5 attachment rows, 3 mm axially clear of each bore:

| Proxy feature | Sampled mesh thickness |
|---|---:|
| Side webs at representative midspan | 6.804–6.912 mm |
| Bottom residual web | 0.960 mm |
| Top residual web | 2.976 mm |
| Internal channel height | 12.064 mm |
| Internal channel width | nominal 40 mm |

The M5 rows are at root-local Y = ±15 mm, inside the 40 mm wide sliding channel, not through the side webs. The M5 fastener axis is beam-local Z, so each fastener crosses the two residual skins and the open Stage-1 guide passage.

## Load-path implications

The 16 mm outside depth is not one continuous bearing thickness. The two thin channel skins have unequal geometry, and the bolt spans a 12 mm internal void. A sleeve between the skins could address compression under preload, but it does not establish skin tear-out capacity or remove the bolt from the moving-stage envelope.

A separate exact Boolean audit confirmed that the original vertical M5 bolt shafts intersect the moving Stage 1 member and, for the inner row, Stage 2 in both stowed end states. The M5 layout is therefore **not compatible with the current telescopic travel**, regardless of crush-sleeve bore diameter. The V1/V2 crush sleeves also intersect the moving members and are blocked in their current positions.

## Limitations

- This report measures Blender proxy geometry, not a manufactured arm, drawing, supplier section or material gauge.
- The approximately 0.96 mm and 2.976 mm residual skins must not be used as actual physical gauges without traceable evidence.
- No material, local bearing, tear-out, beam buckling, panel distortion, bolt bending, fatigue or nonlinear contact capacity is calculated.
- The root M5 through-bolt concept requires a different attachment path outside the 40 × 12 mm sliding channel before it can be reconsidered.

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_root_beam_section_evidence_v1.py`
- JSON: `cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json`
- Tests: `tests/test_compact_v2_root_beam_section_evidence_audit_v1.py`
- Fastener collision audit: `cad/reports/robot/compact_v2_root_m5_fastener_telescope_interference_v1.json`
- Sleeve collision audits: `cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_telescope_interference_v1.json` and `_v2.json`

The audit covers all eight proxy arms. It does not establish a physical section or authorize loaded movement, vehicle lifting or manufacturing.
