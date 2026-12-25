# Compact V2 — distal-anchor cable reeving vehicle CAD study (V1)

**Status:** one-arm integrated CAD mock-up and proxy clearance validation passed; support and rope design remain unqualified.  
**Module:** front-left arm only.  
**Motion:** simultaneous 3:1 Stage-2 absolute travel relative to Stage 1.

## 1. What the scene contains

The scene retains the complete Compact V2 proxy vehicle and adds the distal-anchor cable system to the actual front-left arm coordinate frame:

- Two stationary 8 × 8 mm support booms: the extension boom runs from the root return station at x=149 mm to the fixed extension block at x=400 mm; the retraction boom runs from x=149 mm to the fixed retraction block at x=600 mm.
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

These are geometry/proxy results only. They are not measurements against a scanned production vehicle and do not establish dynamic cable sag, service tolerances or structural capacity.

## 4. Structural support is still the largest open issue

The two fixed pulley blocks are located well beyond the root beam:

- Extension fixed block x=400 mm, 251 mm beyond the root beam distal face and 43 mm beyond the fully extended Stage-1 tip.
- Retraction fixed block x=600 mm, 451 mm beyond the root beam distal face and 51 mm beyond the fully extended Stage-2 tip.

The scene contains simple 8 × 8 mm boom and plate envelopes. It does not identify real chassis crossmembers or provide a measured mounting datum, weld group, bolt pattern, gusset, local reinforcement or load path. The root saddle ties only illustrate how a support might meet the root beam; they are not approved attachments. If the long stationary booms cannot be attached rigidly to the chassis without excessive bending or interference, the distal reeving topology must be rejected or redesigned.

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

## 6. Evidence files

- Builder: simulation/experiments/mechanical-design/build_compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.py
- Validator: simulation/experiments/mechanical-design/validate_compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.py
- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.blend
- Build report: cad/reports/robot/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.json
- Validation: cad/reports/robot/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1_validation.json
- Renders: assets/renders/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1/
- Dynamic envelope screen: simulation/experiments/mechanical-design/screen_compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.py and simulation/results/compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.json
- Tests: tests/test_compact_v2_telescopic_distal_anchor_vehicle_study_v1.py

## 7. Release limits

No wire rope, sheave, multigroove block, bearing, tensioner, actuator, support weld/bolt, material or fastener is selected. The booms and plates are package envelopes only. No cable strength/fatigue, support stress, weld/bolt group, FEA, loaded motion, vehicle lifting or manufacturing release is authorized.
