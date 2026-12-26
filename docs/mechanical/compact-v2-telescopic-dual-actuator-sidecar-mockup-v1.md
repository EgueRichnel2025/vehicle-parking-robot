# Compact V2 — dual independent telescope actuator sidecar mock-up (V1)

**Status:** one-arm packaging mock-up; not a selected drivetrain.  
**Scene:** `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.blend`

## 1. Purpose

This mock-up tests the next packaging option after the nested shared-spline screws and the 3:1 compound rack cascade were rejected. The root-fixed actuator moves Stage 1; a second actuator is carried by Stage 1 and moves Stage 2 relative to Stage 1. It is deliberately limited to one representative arm so that the added packaging can be inspected before multiplying it across all eight arms.

## 2. Kinematic layout

| Item | Stage 1 drive | Stage 2 drive |
|---|---|---|
| Motor | Fixed to root | Carried by Stage 1 |
| Screw shaft | Fixed to root | Carried by Stage 1 |
| Translating nut | Attached to Stage 1 | Attached to Stage 2 |
| Target relative travel | 96 mm | 192 mm |
| Candidate lead (arithmetic only) | 4 mm/rev | 8 mm/rev |
| Candidate screw turns | 24 | 24 |

The motion sequence is Stage 1 extension, then Stage 2 extension. Retraction is reversed. The Stage-2 actuator travels with Stage 1, so its motor requires a flexible electrical service loop able to accommodate 96 mm of translation. The harness, bend radius, strain relief and pinch protection are not yet modelled.

## 3. Packaging envelope

The mock-up carries forward the V2 telescopic members:

- Root beam: 54 × 16 mm outside, 40 × 12 mm guide channel, 149 mm axial length.
- Stage 1: 38 × 10 mm outside, 28 × 5.5 mm channel, 261 mm axial length.
- Stage 2: 26 × 4.5 mm solid member, 261 mm axial length.

Both screw shafts are represented by smooth Ø8 mm cylinders. Motor envelopes are 32 × 18 × 18 mm; bearing blocks 12 × 18 × 16 mm; nut blocks 14 × 18 × 12 mm. These are visual envelope assumptions, not real supplier parts or selected dimensions.

The two sidecars increase the nominal width from 54 mm at the root beam to 90 mm overall, an additional 36 mm. The reported package height is 28 mm. This is a significant packaging penalty and has not been checked against the full vehicle, suspension, yaw cartridge, Mecanum wheels, rails or underbody envelopes.

## 4. Reopened geometric validation

The validator reopens the saved Blender scene and checks:

- All 17 required drive/support objects are present.
- All 18 mesh objects are closed, connected and positive-volume.
- Stage-1 and Stage-2 carriers reach their five prescribed states.
- Root-to-Stage-1 retained overlap is at least 50 mm.
- Stage-1-to-Stage-2 retained overlap is at least 69 mm.
- Both moving nuts remain axially over their corresponding screw envelopes and aligned to the screw axis at each key pose.
- The Stage-2 motor, shaft and bearing blocks are parented to Stage 1; its nut is parented to Stage 2.
- The five key poses use linear keyframe interpolation.

Validation report: `cad/reports/robot/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1_validation.json`.

These are local geometry, transform and centreline checks. They do not prove threaded engagement, bearing fit, contact, load capacity or clearance in the complete car.

## 5. Open engineering gates

1. Determine whether the 90 mm sidecar width can fit beside the real chassis and suspension throughout the 288 mm tip travel.
2. Design actual shaft supports, nut bodies, thrust/radial bearings, end retention and mounting brackets.
3. Model a flexible electrical service loop and check bend radius, moving cable management and snag/pinch risk.
4. Build deployment-force, screw-buckling, shaft-torsion, bearing-reaction and motor/gearbox/brake sizing models.
5. Establish how 16 candidate motors (two per arm) would be powered, synchronized, homed, fault-detected and safely stopped across eight arm modules.
6. Only after those checks should the geometry be integrated into the full vehicle scene and subjected to complete swept collision analysis.

## 6. Release status

No motor, screw form, nut, bearing, brake, material, harness or fastener is selected. There is no loaded motion, structural approval, FEA, vehicle lifting or manufacturing release. The scene is a packaging mock-up only.

## 7. Files

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.py`
- Validator: `simulation/experiments/mechanical-design/validate_compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.py`
- Build report: `cad/reports/robot/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.json`
- Validation report: `cad/reports/robot/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1_validation.json`
- Renders: `assets/renders/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1/`
- Tests: `tests/test_compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.py`
