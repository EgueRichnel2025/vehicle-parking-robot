# Hyundai Elantra SE 2025 + compact parking robot v2 — integration preview

## Editable scenes
- Retracted / insertion state: `elantra_se_2025_robot_compact_v2_retracted_assembly_v1.blend`
- Deployed / tyre-engagement state: `elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend`

## Renders
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_retracted_isometric.png`
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_retracted_top.png`
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_deployed_isometric.png`
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_deployed_top.png`

## Architecture reused
Two compact-split-frame v2 robots per car: one at the front axle and one at the rear. Each robot carries four pivoting/telescoping arms to service the left and right tyres. The retracted CAD envelope is 620 × 384 × 90 mm; the conceptual CAD export uses 90 mm drive wheels and four arms. The deployed export's two tyre-reference meshes per robot were excluded from the integration scene because the Elantra body scene already contains its four tyres.

## Coordinate alignment
The robot GLTF is exported in millimetres with a VTK coordinate convention. It was transformed to metres and Blender Z-up, then aligned to the Elantra body scene whose front is at negative X. Robot axle centres are X = −1.360 m (front) and +1.360 m (rear). The body scene's four tyre centres remain at the published wheelbase and tracks.

## Preliminary geometry observations
The deployed robot envelope reaches to approximately ±0.703 m laterally. The target inner sidewall positions derived from 195/65 R15 and the published tracks are approximately ±0.699 m at the front and ±0.704 m at the rear. This is a useful placement check, not proof of a real contact patch or tyre-pressure limit.

The existing underbody screening report gives estimated minimum AABB gaps of 65 mm (front) and 75 mm (rear) when installed, and 58 mm on the entry sweeps. Those values are based on assumed component positions/sections. The published 139.7 mm minimum ground-clearance value must not be treated as a uniform free passage under the entire vehicle.

## Limits
These assemblies demonstrate geometric placement only. They do not validate exact underbody clearance, mechanical contact, loads, tire deformation, lift synchronisation, stability, structural strength, braking, or real-world operation. The vehicle body itself is a stylized visual model rather than OEM CAD.
