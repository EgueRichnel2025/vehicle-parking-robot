# Compact V2 — M5 internal crush-sleeve packaging study (V1)

**Status:** packaging geometry only. No material, preload, sleeve strength, bolt capacity or manufacturing release is selected.

## Why the sleeves were added

The current root-beam proxy has a 54 × 16 mm outer section with an internal cavity. The Blender section audit samples approximately 2.976 mm top skin, 0.960 mm bottom skin and 12.064 mm inner-face gap at the four existing M5 rows. Each M5 through-bolt crosses the two separated skins. No internal compression sleeve existed in the previous scene.

The new variant places one annular sleeve around each M5 shank to bridge the cavity and provide a direct compression column between the inside faces. It is an additional scene; the previous positive axial-stop scene remains unchanged.

## Geometry

| Parameter | Candidate value |
|---|---:|
| Count | 4 sleeves |
| Outer diameter | 8.0 mm |
| Inner diameter | 5.5 mm |
| Radial wall | 1.25 mm |
| Length | 12.064 mm |
| Bottom contact plane | Z = −7.040 mm |
| Top contact plane | Z = +5.024 mm |
| Annular end-face area | 26.51 mm² |
| Radial clearance to 5 mm M5 shank | 0.25 mm |
| Minimum clearance to proxy inner side web | 1.088 mm |

Sleeve centres reuse the existing four-hole pattern: X = 7/31 mm and Y = ±15 mm in the root-local frame. Their end faces align to the inside surfaces measured in the proxy mesh. The 8 mm outside diameter leaves at least 1.088 mm radial clearance to the inside side web using the worst-side-wall thickness observed in the eight-beam audit.

## Validation

The independent Blender reopen validator checks the saved output hash, four sleeve count, object-parenting, four reused hole centres, closed one-component positive-volume meshes, OD, length, end-plane contact positions, bolt-shank radial clearance and inner side-web clearance. All checks pass.

The scene and render are:

- `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_m5_crush_sleeve_study_v1.blend`
- `assets/renders/compact_v2_distal_reeving_m5_crush_sleeve_study_v1/m5_internal_crush_sleeves.png`

## What this does and does not solve

The sleeves introduce a plausible compression bridge so M5 bolt preload need not pull the two beam skins together across the open cavity. The concept still relies on accurate sleeve length and parallel, flat contact faces. A sleeve that is too short will not carry compression; one that is too long can jack the skins apart or distort the joint.

The sleeves do not reinforce the thin lower skin against local bearing/tear-out, do not prove the load split between skins, and do not resolve bolt bending across the cavity. No material or tolerance is selected. Cable tensions and block reactions remain hypothetical sensitivity inputs. Physical arm geometry, gauge, local reinforcement and material must still be measured or sourced from a traceable drawing.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_distal_reeving_m5_crush_sleeve_study_v1.py`
- Build report: `cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v1.json`
- Validator: `simulation/experiments/mechanical-design/validate_compact_v2_distal_reeving_m5_crush_sleeve_study_v1.py`
- Validation report: `cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v1_validation.json`
- Tests: `tests/test_compact_v2_distal_reeving_m5_crush_sleeve_study_v1.py`
