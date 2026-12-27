# Compact V2 Mecanum inboard cartridge envelope screen

## Objective

Translate the inboard dual-end support dimensions from the roller-support architecture study into a separate Blender scene. The scene checks whether two nominal cartridge envelopes can be placed at the end of every roller across the eight wheel assemblies without intersecting the current Mecanum component meshes.

This is an envelope-placement screen only. It is not a completed spider, carrier, bearing design or released wheel.

## Position and size scenario

The geometry follows the uniform-over-roller-length, 150 MPa illustrative pin-sizing scenario from `compact_v2_mecanum_roller_support_architectures_v1`:

| Parameter | Scenario value |
| --- | ---: |
| Roller axis length | 25.9932 mm |
| Roller half-length | 12.9966 mm |
| Cartridge axial width | 2.0000 mm |
| Clearance from roller end to cartridge inner face | 0.2500 mm |
| Cartridge centre station from roller midplane | 14.2466 mm |
| Resulting support span | 28.4932 mm |
| Cartridge outer diameter | 12.0000 mm |
| Roller bore scenario | 8.0885 mm |
| Pin scenario | 7.8885 mm |
| Cartridge radial wall | 1.9557 mm |

The scenario provides two cartridge positions for each of 9 rollers on each of 8 wheel assemblies: **144 total envelope objects**. The calculated cartridge radial envelope is 42.6132 mm, leaving 1.5868 mm to the nominal 44.2 mm tread envelope. The adjacent cartridge centre spacing is larger than the 12 mm outer diameter in the radial placement screen.

## CAD implementation and collision checks

The separate scene is built from the validated eight-wheel axial-width packaging scene:

- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_cartridge_envelope_variant_v1.blend`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_inboard_cartridge_envelope_v1.py`
- Independent reopen validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_inboard_cartridge_envelope_v1.py`
- Build report: `simulation/results/compact_v2_mecanum_inboard_cartridge_envelope_v1.json`
- Validation report: `simulation/results/compact_v2_mecanum_inboard_cartridge_envelope_v1_validation.json`

The builder screened all 144 cartridge envelopes against all 168 existing Mecanum mesh components across the eight wheel assemblies. World-space AABBs reduced this to 576 candidate pairs; Blender BVH surface-overlap checks found zero intersecting object pairs. The independent validator reopened the saved scene, verified all 144 unique robot/wheel/roller/end combinations and the critical dimensions, then repeated the component collision screen. It also screened cartridge-to-cartridge pairs; no AABB candidate pair or surface intersection was found.

## Important geometry boundary

The source roller bodies and 3 mm axle-pin proxies remain unchanged. Their existing roller bore is 3.2 mm; the 8.0885 mm bore and 7.8885 mm pin are redesign scenario dimensions only. The cartridge meshes therefore must not be interpreted as an assembly ready to insert into the current rollers.

No connected spider, carrier, support lug, attachment, material, fastening, bearing, fit, lubrication, axial retention or service method is defined. The collision screen does not establish stiffness, load transfer, fatigue life, bearing life, contact stress, thermal behaviour, manufacturing feasibility or loaded motion. No loaded movement, vehicle lifting, structural release or manufacturing is authorized.

## Result

`INDEPENDENT_REOPEN_VALIDATION_PASSED_ENVELOPE_ONLY` confirms only that the 144 ideal annular envelopes are correctly represented in the saved Blender scene and do not intersect the screened existing Mecanum components or one another. The next design gate is a connected carrier topology that can transfer cartridge reactions to the wheel structure while clearing the skewed roller barrels; that topology must then receive its own exact geometry and structural validation.
