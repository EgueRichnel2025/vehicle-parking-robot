# Compact V2 Mecanum outboard-drive / inboard captive-nut candidate V1

## Decision context

The earlier complete through-fastener candidate put the screw heads on the vehicle-inboard faces. The corrected physical-side audit determined that all144 head-drive faces point toward the vehicle centreline. A 2.8 mm AF driver-bit proxy encountered base and raised-arm geometry on8 of16 interfaces.

A separate outboard nut-socket screen was also corrected to use the physical `face_side` direction. It recorded1,736 blocked shell rays out of10,368, with Mecanum rollers as the only identified blockers. This was partial circumferential obstruction, not a solid wall on every interface.

A flipped arrangement with the head outside and a blind anchor in the vehicle base was screened next. The outboard head and driver access fit geometrically at all144 sites, but only46 of144 base-ray locations offered an8 mm nominal substrate path. That prevented a uniform base-tapped architecture.

This candidate therefore moves the drive head to the vehicle-outboard face of the existing side plate and captures a small hexagonal nut between the existing2 mm monoblock and a0.5 mm recessed seat in the cap. It avoids requiring an accessible tool on the inboard nut end.

## Candidate architecture

Each of the144 fastening sites contains:

1. An outboard Ø8.0 ×1.0 mm head, recessed into an Ø8.4 ×0.75 mm counterbore in the existing3 mm side plate.
2. A3 mm smooth through-shank aligned with the existing Ø3.2 mm openings in the plate, monoblock and cap.
3. A custom hexagonal captive-nut envelope,5.3 mm across flats,3.2 mm central clearance bore and2.5 mm axial thickness.
4. A5.5 mm across-flats hexagonal pocket through the2.0 mm monoblock, plus a0.5 mm deep continuation into the cap mating face. The combined pocket depth is2.5 mm, matching the captive-nut envelope thickness.
5. A3.0 mm across-flats internal-hex drive recess,0.5 mm deep, in the outboard head.

The small captive nut sits with nominal0.1 mm clearance per flat inside its5.5 mm AF pocket. The pocket geometrically resists rotation; the surrounding monoblock and cap capture it axially. The geometry is a custom envelope concept, not a selected standard nut.

## Dimensions and clearances

| Feature | Candidate geometry |
|---|---:|
| Number of interfaces / sites | 16 / 144 |
| Outboard head counterbore | Ø8.4 ×0.75 mm deep |
| Remaining side-plate floor | 2.25 mm |
| Outboard head | Ø8.0 ×1.0 mm |
| Head projection beyond side plate | 0.25 mm |
| Head internal hex | 3.0 mm AF ×0.5 mm deep |
| Remaining head floor | 0.50 mm |
| Smooth shank envelope | Ø3.0 mm |
| Existing outer-layer through openings | Ø3.2 mm |
| Captive-nut cavity in monoblock | 5.5 mm AF ×2.0 mm deep |
| Cap continuation of nut seat | 5.5 mm AF ×0.5 mm deep |
| Combined captive-nut seat | 5.5 mm AF ×2.5 mm |
| Captive-nut envelope | 5.3 mm AF, Ø6.1199 mm circumdiameter |
| Captive-nut central clearance | Ø3.2 mm |
| Captive-nut axial thickness | 2.5 mm |

| Interface | Nominal clearance |
|---|---:|
| Ø8.0 mm head inside Ø8.4 mm counterbore | 0.20 mm radial |
| 3.0 mm AF head recess to hypothetical 2.8 mm AF bit | 0.10 mm per flat |
| 5.3 mm AF captive nut inside 5.5 mm AF pocket | 0.10 mm per flat |
| Ø3.0 mm shank inside Ø3.2 mm layer openings | 0.10 mm radial |
| Shank tip beyond inboard nut face | 0.20 mm |

## Pocket-size topology sensitivity

The through-hex nut cavity was tested before rebuilding the candidate. At a representative `Front / front_left / LEFT` monoblock interface, exact Boolean cuts through all nine fastening sites produced:

| Nut-pocket size | Monoblock connected components |
|---:|---:|
| 6.2 mm AF | 5 |
| 5.8 mm AF | 2 |
| 5.5 mm AF | 1 |
| 5.2 mm AF | 1 |
| 5.0 mm AF | 1 |
| 4.8 mm AF | 1 |
| 4.6 mm AF | 1 |

The6.2 and5.8 mm pockets were rejected because they separated the monoblock. The5.5 mm AF pocket was the largest tested size preserving a single connected monoblock in that sensitivity screen. The rebuilt candidate and independent reopen validator then checked all16 monoblocks, not just the representative interface.

## CAD artefacts

- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend`
- Candidate scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_outboard_drive_captive_nut_candidate_v1.blend`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1.py`
- Build report: `simulation/results/compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1.py`
- Validation report: `simulation/results/compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1_validation.json`
- Regression tests: `tests/test_mecanum_outboard_drive_captive_nut_candidate_v1.py`
- Pocket-size sensitivity screen: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_captive_nut_pocket_size_v1.py`
- Pocket-size screen report: `simulation/results/compact_v2_mecanum_captive_nut_pocket_size_screen_v1.json`
- Pocket-size screen tests: `tests/test_mecanum_captive_nut_pocket_size_screen_v1.py`
- Supporting base-anchor feasibility screen: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_flipped_drive_and_base_anchor_feasibility_v1.py`

Reproduce from the repository root:

    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1.py
    blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1.py
    pytest -q tests/test_mecanum_outboard_drive_captive_nut_candidate_v1.py

## Independent reopen validation

The validator reopens the saved Blender scene and checks all16 caps, monoblocks and side plates, plus144 captive nuts and144 outboard head/shank proxies.

| Check | Result |
|---|---:|
| Caps watertight, single component | 16 / 16 |
| Monoblocks watertight, single component | 16 / 16 |
| Side plates watertight, single component | 16 / 16 |
| Captive nuts watertight, single component | 144 / 144 |
| Outboard fastener envelopes watertight, single component | 144 / 144 |
| Counterbore / nut-seat / pocket / head-drive ray failures | 0 |
| Nut-to-monoblock intersections | 0 |
| Bolt-to-nut intersections | 0 |
| Bolt-to-monoblock / cap / internal-wheel intersections | 0 |
| Bolt-to-bolt intersections | 0 |
| Head-to-roller intersections | 0 |
| Driver-bit corridor samples / hits | 1,872 / 0 |
| Raised-arm frames / AABB candidate pairs | 181 / 0 |
| Minimum raised-arm-to-fastener AABB clearance | 7.929 mm |

The nut-to-cap seat and head-to-sideplate bearing interfaces each record144 sets of coplanar BVH contact pairs. These are the intended seating planes, not positive-volume collision failures. The validator separately checks their axial contact-plane deviations (maximum below0.001 mm), the nut extents, pocket seat depths and head/counterbore geometry.

The driver access screen tests one centre ray and12 circumferential rays at the circumscribed radius of a hypothetical2.8 mm AF bit, from each outboard head face through a15 mm axial corridor. All1,872 sampled rays are clear. This is a discrete bit-tip corridor screen; it does not prove clearance for a ratchet head, powered driver body, hand or torque reaction.

The raised-arm study checks32 arm meshes and40 animated path objects over181 saved frames. It is an AABB sweep and not an exact swept-volume or loaded-motion proof.

## Axial and radial package

The candidate measures43.241877 mm in maximum axial width against the44.0 mm nominal package limit, leaving0.758123 mm margin. The maximum radial head extent is29.297 mm, inside the44.2 mm tread radius.

## Interpretation and unresolved engineering work

This is the first fastening candidate in this sequence with a coherent one-sided assembly approach in the current wheel-side package: the driver approaches the head from the vehicle-outboard side, while the reaction nut is held in a captured hex pocket rather than requiring a second axial socket corridor.

The topology and sampled fit screens pass, but the remaining0.5 mm head floor and0.75 mm cap floor have not been justified by strength calculations. The2.25 mm side-plate floor beneath the head counterbore also needs local bearing, bending and pull-through assessment. The5.5 mm AF pocket reduces the monoblock section and its stress concentration has not been analysed. The captive-nut anti-rotation pocket is geometry only; it is not a qualified retention feature or threaded insert specification.

No fastener standard, thread form, material, coating, grade, locking method, preload, tightening torque, bearing pressure, local stress, fatigue life, joint capacity or fastener-group load sharing is selected or validated. No loaded movement, structural release or manufacturing release is authorized.
