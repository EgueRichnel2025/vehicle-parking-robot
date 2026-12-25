# Compact V2 — external root axial-key packaging study (V1)

**Status:** positive-axial-key geometry and sampled telescope clearance passed; no material, capacity or manufacturing release is selected.

## Architecture change

The earlier positive axial-stop concept used four vertical M5 through-bolts at root-local Y = ±15 mm. The exact collision audit showed those shafts passed through the 40 × 12 mm Stage-1 guide channel and intersected the moving telescope at both stowed end states. The M5 crush sleeves had the same conflict. Those placements are blocked.

V1 instead uses the existing external collar/cheek package. Two small key lugs are integrated into each external side cheek. Matching shallow blind pockets are cut from the outer side faces of the beam proxy. The keys engage the pockets' axial faces, so the collar gains a geometric axial restraint without placing vertical shanks or sleeves in the telescope channel.

## Geometry

| Feature | Candidate geometry |
|---|---:|
| External clamp cheeks | Existing proxy, one each side |
| Key lugs | 4 total, 2 per side |
| Each key lug | 7.4 × 4.5 × 7.4 mm |
| Key centres along beam | X = 112 and 130 mm |
| Key centre height | Z = 0 mm |
| Matching side pockets | 8 × 3.8 × 8 mm cutter envelopes |
| Actual pocket embed into side wall | 3.5 mm |
| Cutter breakout beyond outside face | 0.3 mm |
| Minimum residual proxy side web | 3.304 mm |
| Key inner edge to guide-channel boundary | 3.512 mm |
| Pocket clearance to upper/lower guide-channel faces | 1.024 / 3.040 mm |

The pocket cutter extends slightly beyond the external wall face to make the recess open to the outside, while its inboard face leaves about 3.3 mm of the proxy side web. The key has 0.3 mm nominal axial and vertical clearance inside the pocket and 0.1 mm overlap into the clamp cheek for the Boolean union. Those dimensions are geometric packaging allowances, not released manufacturing tolerances.

## Geometry quality and clearance validation

The builder creates a new scene from the external root-clamp base. The root beam and both modified side cheeks remain closed, single-component, positive-volume mesh solids. Each cheek contains two integrated key lugs. The key/cheek solids have zero exact Boolean intersection with the beam parent material at the pocketed interface.

The independent validator reopens the saved scene and compares 20 external clamp meshes plus the modified beam against Stage 1 and Stage 2 at frames 1, 61, 121, 181 and 241:

- 210 exact Boolean intersection pairs;
- 42 pairs at each sampled frame;
- zero collisions at every sampled frame;
- zero key/cheek-to-beam solid intersections.

This confirms sampled packaging clearance only; it is not continuous collision detection and does not establish loaded deflection or dynamic yaw clearance.

## Load-path caveat

The four keys create a plausible positive axial interface between the external clamp cheeks and the root beam. They do **not** yet establish a qualified complete load path from the support booms into the keys. The bridge links and clamp cheeks still contain adjacent/overlapping proxy interfaces whose real joints, welds, fasteners and stiffness are not designed. The key-pocket faces, remaining side web and clamp body have no capacity calculation yet.

## Next engineering steps

1. Calculate per-key bearing and side-web net-section demand over balanced, one-side and single-key load sharing. Keep the inherited cable-force multipliers explicitly hypothetical.
2. Check local key bending, pocket-edge tear-out/block shear, side-web stress concentration and fatigue using measured beam geometry and traceable material data.
3. Define a physical clamp-to-support-bridge joint, including weld/bolt details, access and inspection.
4. Re-run continuous swept collision and yaw-envelope clearance after the actual operating range and stops are defined.

The external key geometry is retained as the current packaging direction, not as a released design. No loaded movement, vehicle lifting or manufacturing is authorized.

## Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_external_root_axial_key_study_v1.py`
- Build report: `cad/reports/robot/compact_v2_external_root_axial_key_study_v1.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_root_axial_key_study_v1.py`
- Validation report: `cad/reports/robot/compact_v2_external_root_axial_key_study_v1_validation.json`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_root_axial_key_study_v1.blend`
- Render: `assets/renders/compact_v2_external_root_axial_key_study_v1/external_root_axial_keys.png`
- Tests: `tests/test_compact_v2_external_root_axial_key_study_v1.py`
