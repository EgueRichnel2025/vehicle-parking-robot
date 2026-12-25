# Compact V2 — M5 internal crush-sleeve variant V2 (Ø8 / Ø5.8)

**Status:** alternate packaging candidate. It is not a material or manufacturing selection.

## Motivation

The V1 sleeve uses OD8/ID5.5 mm. A separate bore-clearance sensitivity showed that, under an illustrative ±0.2 mm per-feature tolerance case, its remaining radial clearance around the nominal M5 shank can fall to 0.05 mm. The same screen indicates that increasing the sleeve ID to 5.8 mm gives 0.20 mm remaining radial clearance in that scenario.

## Geometry

V2 changes only the bore diameter; all four sleeve centres, OD, axial length and end contact planes remain the same as V1:

| Parameter | V1 | V2 |
|---|---:|---:|
| Outer diameter | 8.0 mm | 8.0 mm |
| Inner diameter | 5.5 mm | 5.8 mm |
| Radial wall thickness | 1.25 mm | 1.10 mm |
| Annular area | 26.51 mm² | 23.84 mm² |
| Nominal radial clearance to 5 mm shank | 0.25 mm | 0.40 mm |
| Remaining radial clearance at ±0.2 mm per-feature sensitivity | 0.05 mm | 0.20 mm |

The OD8 sleeve retains 1.088 mm minimum radial clearance to the inner side webs in the current proxy. The length remains 12.064 mm, matched nominally to the proxy inner-face gap; the independent tolerance-stack screen shows that this exact nominal match does not guarantee end contact after dimensional variation.

## Validation

The V2 builder creates a separate scene from the positive axial-stop source. The independent validator reopens that scene and verifies the scene hash, four closed annular meshes, one connected component per sleeve, original M5 locations, rotor attachment, OD, ID, axial length, inner-face contact planes and clearance to the web and M5 shank. All validation checks pass.

Files:
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_m5_crush_sleeve_study_v2.blend`
- Render: `assets/renders/compact_v2_distal_reeving_m5_crush_sleeve_study_v2/m5_internal_crush_sleeves.png`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_distal_reeving_m5_crush_sleeve_study_v2.py`
- Validator: `simulation/experiments/mechanical-design/validate_compact_v2_distal_reeving_m5_crush_sleeve_study_v2.py`
- Reports: `cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v2*.json`
- Tests: `tests/test_compact_v2_distal_reeving_m5_crush_sleeve_study_v2.py`

## Trade-off and limitations

The wider bore improves assembly clearance but reduces annular compression area by about 10%. The 5.8 mm ID is therefore only a fit candidate. No compressive capacity, buckling, contact pressure, sleeve bending, physical gauge, bolt tolerance, fit class, material or preload has been verified. The axial length still needs a measured/matched assembly strategy. No structural, loaded-motion, vehicle-lifting or manufacturing release is authorized.
