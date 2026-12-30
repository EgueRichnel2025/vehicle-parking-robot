# Compact V2 Mecanum split wheel-module interface — v1

## Candidate architecture

Move only the Mecanum wheel-side components (rollers, axle pins, carriers, side plates, retainers, drive-wheel ring and hub ring) outward by 6.5 mm per side. Keep the reducer, controller envelope and continuous output-shaft centerline in their baseline positions. Extend each output shaft coaxially by 6.5 mm to maintain engagement with the shifted hub ring.

This is a reversible geometry study only. The source scene is unchanged; the candidate is a separate Blender file.

## Exact-solid results

| Interface | Audited | Positive intersections | Boolean errors | Total positive volume (mm³) |
|---|---:|---:|---:|---:|
| Through-pin / matching base | 72 | 0 | 0 | 0.000000 |
| Drive-wheel ring / matching base | 8 | 0 | 0 | 0.000000 |
| Extended output shaft / matching base | 8 | 8 | 0 | 115981.929055 |
| Fixed gearbox / matching base | 8 | 0 | 0 | 0.000000 |

## Output-shaft / hub-ring insertion

The eight output shafts remain coaxial with the moved annular hub rings. The **vertex-derived nominal radial clearance estimate** is **0.100 mm minimum**; the maximum radial centerline offset is **0.000002 mm**; and the minimum **world-AABB axial overlap** is **8.000 mm**. Exact shaft/hub Boolean intersections are zero for all eight pairs.

The radial estimate uses the minimum hub-mesh vertex radius and the shaft bounding-box radius. The axial overlap is derived from world-space bounding boxes. Neither is an exact surface-distance or tolerance-stack qualification; material, temperature, lubrication, wear, bearing and torque transfer remain unqualified.

## Global packaging screen

The wheel-side selection moved **888 visible and hidden mesh objects** across eight corners. The selective-shift BVH screen reported **32 baseline pairs**, **0 after the shift**, **0 new static pairs**, and **0 new cross-module pairs**.

The per-side wheel-center shift changes left/right separation by **13.0 mm**. This is not yet compared with an approved track/contact-target specification.

## Decision

The selective wheel-side shift is a better packaging hypothesis than moving the complete drive module: it clears the Mecanum through-pin and drive-ring intersections without translating the gearbox envelopes.

However, the **eight continuous output shafts still intersect the four proxy base rails** at essentially the baseline volume. A frame passage/portal and reinforcement concept remain mandatory; this study deliberately does not cut the rails.

## Remaining gates

- Design and validate the output-shaft frame portal and its reinforcement/load path.
- Confirm whether the shaft can be manufactured as a one-piece extension or requires a torque-transmitting coupling, and design its bearing support.
- Qualify the nominal 0.10 mm radial shaft/hub clearance through tolerancing, material, temperature, lubrication and wear requirements.
- Revalidate wheel track, wheel-center registration, contact patch, chassis/body envelope, steering, suspension and mobility targets after the 13 mm total track change.
- Complete roller support, axial retention, thrust path, tolerance, stress, fatigue, motion and physical validation.
- Keep ROB-02 and MOB-01 BLOCKED until those gates pass.

## Limitations

- This is a static proxy-scene packaging screen, not a production CAD release or a physical survey.
- The eight 22 mm-class output shafts still intersect the four welded proxy base rails; the selective wheel shift does not solve their required frame passage.
- The shaft extension is a coaxial geometric placeholder, not a specified material, spline, key, clamp, weld, fastener or fatigue-qualified joint.
- The existing shaft-to-base exact-solid intersection volume remains as before; a passage/portal and its reinforcement require a separate structural design basis.
- The 6.5 mm per-side shift increases left/right wheel-center separation by 13.0 mm; wheel track, contact patch, vehicle envelope, steering, suspension, stability and mobility targets are not revalidated.
- BVH screens are surface-intersection tests after AABB broad phase; they are not minimum-distance, tolerance-stack, solid-containment or motion-clearance proofs.
- Shaft/hub radial clearance is estimated from the minimum hub-mesh vertex radius and shaft bounding-box radius; axial overlap is derived from world-space AABBs. Neither is an exact surface-distance or tolerance-stack qualification.
- No chassis holes, slots, reliefs or material removal are applied. No stress, fatigue, deflection, FEA, manufacturing or physical testing is performed.
- ROB-02 and MOB-01 remain BLOCKED; bearing/retention/thrust paths and mechanical load paths are not released.

## Candidate scene

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_split_wheel_module_outboard_extension_candidate_v1.blend`

## Machine-readable evidence

`simulation/results/compact_v2_mecanum_split_wheel_module_interface_v1.json`
