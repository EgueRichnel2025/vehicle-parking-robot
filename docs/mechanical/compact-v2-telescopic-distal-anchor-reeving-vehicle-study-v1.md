# Compact V2 — distal-anchor cable reeving vehicle CAD study (V1)

**Status:** one-arm integrated CAD mock-up and proxy clearance validation passed; support and rope design remain unqualified.  
**Module:** front-left arm only.  
**Motion:** simultaneous 3:1 Stage-2 absolute travel relative to Stage 1.

## 1. What the scene contains

The scene retains the complete Compact V2 proxy vehicle and adds the distal-anchor cable system to the actual front-left arm coordinate frame:

- Two stationary 14 × 14 mm support-boom envelope candidates: the extension boom runs from the root return station at x=149 mm to the fixed extension block at x=400 mm; the retraction boom runs from x=149 mm to the fixed retraction block at x=600 mm.
- Root-end and distal-end mounting plates for both booms.
- Two root-beam saddle/tie envelope blocks intended to connect the root plates to the fixed root guide.
- Fixed multi-groove block housings at x=400 and x=600 mm, plus the two root return block housings at x=149 mm.
- Three sheave discs in each extension and retraction block station, three root return sheaves per side, and three Stage-1 distal moving sheaves per side.
- A distal Stage-1 crosshead, a distal Stage-2 anchor crosshead, and two Stage-2 distal rope termination clamps.
- Ten straight rope-span proxies, distinguished by extension and retraction direction.
- The original front-left mechanical lock pins, retimed to engage in the fully nested and fully deployed end positions and withdraw during travel.

The scene opens at frame 121 (fully extended) so the fixed blocks, moving blocks, support booms and cable lanes are visible together.

## 2. Motion and retained overlaps

The one-arm animation uses:

| Frame | Stage 1 | Stage 2 absolute | Stage 2 relative |
|---:|---:|---:|---:|
| 1 | 0 mm | 0 mm | 0 mm |
| 61 | 48 mm | 144 mm | 96 mm |
| 121 | 96 mm | 288 mm | 192 mm |
| 181 | 48 mm | 144 mm | 96 mm |
| 241 | 0 mm | 0 mm | 0 mm |

This is a simultaneous-motion law, not the original sequential V2 profile. At full travel, the root/Stage-1 overlap remains 53 mm and Stage-1/Stage-2 overlap remains 69 mm. The eight front-left pin shafts are re-timed: four lock at stow, four lock at full extension, and all are withdrawn during movement.

## 3. Reopened scene checks

The independent validator reopens the saved .blend file and checks:

- 44 generated hardware meshes are closed, single-component and positive-volume.
- All 44 cable/support hardware meshes are parented to the front-left yaw rotor, so they inherit its coordinate transform.
- The Stage-1/Stage-2 carrier positions match the five round-trip poses.
- The front-left pins match their inserted/withdrawn states at all five poses.
- The generated hardware geometry has no AABB overlap with the 176 Mecanum meshes or 8 rail/access-cover meshes.
- The generated hardware has no detected overlap with the 25 underbody proxy models.

The static full-extension CAD scene reports:

| Clearance family | Result |
|---|---:|
| Mecanum proxy AABB gap | 71.695 mm minimum |
| Rail/access proxy AABB gap | 129.059 mm minimum |
| Underbody proxy gap | 6.712 mm minimum |

A separate dynamic proxy envelope screen reconstructs the rope paths and block envelopes at 21 frames, including the complete round trip. With the two support booms, plates, root saddle ties and return block housings included, it reports no Mecanum, rail or underbody proxy collisions. Its minima are 71.694 mm, 129.059 mm and 7.658 mm respectively.

These are geometry/proxy results only. They are not measurements against a scanned production vehicle and do not establish dynamic cable sag, service tolerances or structural capacity. The current Blender source has static ±90° yaw-root orientations but no yaw animation/action or defined operating-angle range. Therefore no dynamic yaw-angle clearance sweep is claimed; the cable package only inherits the rotor transform through parenting.

## 4. Structural support is still the largest open issue

The two fixed pulley blocks are located well beyond the root beam:

- Extension fixed block x=400 mm, 251 mm beyond the root beam distal face and 43 mm beyond the fully extended Stage-1 tip.
- Retraction fixed block x=600 mm, 451 mm beyond the root beam distal face and 51 mm beyond the fully extended Stage-2 tip.

The current package mock-up uses 14 × 14 mm square boom envelopes, 18 × 18 × 18 mm root mounting plates, 20 × 20 × 20 mm distal mounting plates and 28 × 22 × 20 mm root saddle ties. These are package/stiffness study assumptions, not selected structural components. It does not identify real chassis crossmembers or provide a measured mounting datum, weld group, bolt pattern, gusset, local reinforcement or load path. The root saddle ties only illustrate how a support might meet the root beam; they are not approved attachments. If the long stationary booms cannot be attached rigidly to the chassis without excessive bending or interference, the distal reeving topology must be rejected or redesigned.

## 5. Remaining mechanical design gates

1. Select measured chassis attachment datums for the 400 mm and 600 mm fixed blocks.
2. Design and size the support booms, root saddles, distal plates, welds/bolts and local load introduction.
3. Design the actual three-groove blocks and continuous rope routing, including wrap arcs, crossover, fleet angle, groove profile and side plates.
4. Design end-cap/anchor interfaces on Stage 1 and Stage 2 and verify fastening access and local reinforcement.
5. Select a rope construction and supplier-approved minimum sheave D/d, terminations, fatigue life and corrosion protection.
6. Design preload, equalization, adjustment and slack/broken-rope detection.
7. Select and size the root-side Stage-1 actuator against the 3:1 cable reaction and actual deployment load envelope.
8. Replicate for all eight arms; prove synchronized operation, fault response and pin interlocks.

The 3:1 relation gives an ideal Stage-1 reaction about three times the Stage-2 cable tension. The drive load path must be calculated from actual deployment forces; motor torque or cable tension is not to replace the independent mechanical locks as the vehicle-lift safety path.

## 6. Support boom stiffness screen

A separate first-order Euler–Bernoulli cantilever screen treats each long support boom as an axially loaded member with a 16 mm eccentric end-moment arm. It samples illustrative rope tensions of 5–250 N per strand, reaction multipliers of 2/4/6 and sections of 8–40 mm. With the long 451 mm retraction boom and one boom sharing a 6T resultant:

| Assumed rope tension per strand | Resultant on boom | 8 × 8 mm deflection | 14 × 14 mm deflection |
|---:|---:|---:|---:|
| 10 N | 60 N | 1.43 mm | — |
| 25 N | 150 N | 3.58 mm | — |
| 100 N | 600 N | — | 1.53 mm |

For the 14 × 14 mm case at 600 N, the estimated combined normal stress is 24.05 MPa in this simplified model, below the study's illustrative 150 MPa screening limit. This does not qualify the beam: actual rope tension and block reaction are unknown, the eccentricity is only a packaging estimate, and the E=200 GPa / Fy=250 MPa values are generic placeholders. Joints, plate bending, torsion, buckling, dynamic shock, fatigue, welds, bolts and chassis flexibility are omitted.

The 14 × 14 mm size is therefore retained as the current CAD envelope for further investigation, not selected as a finished section. Higher tension assumptions may require a larger section; the screen shows approximately 16.5 mm square to keep the 451 mm retraction boom below 2 mm deflection at 250 N/strand and a 6T reaction. The section sweep indicates a 24 mm section still clears the proxy margin, but leaves only about 2.95 mm of underbody allowance.

## 7. Evidence files

- Builder: simulation/experiments/mechanical-design/build_compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.py
- Validator: simulation/experiments/mechanical-design/validate_compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.py
- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.blend
- Build report: cad/reports/robot/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.json
- Validation: cad/reports/robot/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1_validation.json
- Renders: assets/renders/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1/
- Dynamic envelope screen: simulation/experiments/mechanical-design/screen_compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.py and simulation/results/compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.json
- Support stiffness screen: simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_support_boom_stiffness_v1.py and its JSON/CSV under simulation/results/
- Support section/vehicle clearance sweep: simulation/experiments/mechanical-design/sweep_compact_v2_distal_reeving_support_boom_sections_v1.py and its JSON/CSV under simulation/results/
- Yaw parenting/range audit: simulation/experiments/mechanical-design/audit_compact_v2_distal_reeving_yaw_motion_readiness_v1.py and cad/reports/robot/compact_v2_distal_reeving_yaw_motion_readiness_v1.json
- Tests: tests/test_compact_v2_telescopic_distal_anchor_vehicle_study_v1.py, tests/test_compact_v2_distal_reeving_support_boom_stiffness_v1.py, tests/test_compact_v2_distal_reeving_yaw_motion_readiness_v1.py

## 8. Release limits

No wire rope, sheave, multigroove block, bearing, tensioner, actuator, support weld/bolt, material or fastener is selected. The booms and plates are package envelopes only. No cable strength/fatigue, support stress, weld/bolt group, FEA, loaded motion, vehicle lifting or manufacturing release is authorized.
