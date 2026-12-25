# Compact V2 — distal reeving root-clamp interface study (V1)

**Status:** reopened Blender geometry and nominal interface screen passed; packaging study only.  
**Module:** front-left arm only.  
**Parent design:** distal-anchor 3:1 cable reeving vehicle study V1.

## 1. Why this variant exists

The previous distal-reeving mock-up used two simple root saddle/tie envelope blocks to connect the long fixed-support booms to the arm-root region. Those blocks did not define a credible attachment interface: they had no fastener layout, no clamp faces and no explicit clearance around the root return-block housings.

This variant replaces those two placeholder ties with a four-sided root-beam clamp and two outboard lateral bridge rails. The earlier distal-reeving scene is left unchanged and remains available as the parent study.

## 2. Reference beam and clamp envelope

The front-left raised-path arm beam proxy is a 149 × 54 × 16 mm rectangular envelope. In the beam-root coordinate frame used by the cable study its nominal section bounds are:

- Axial span: x = 0…149 mm.
- Width: y = −27…+27 mm.
- Height: z = −8…+8 mm.

The candidate clamp sits at x = 104…138 mm, giving a 34 mm axial length. It consists of:

- A 3 mm top cap, z = +8…+11 mm, across y = −44…+44 mm.
- A 5 mm bottom cap, z = −13…−8 mm, across y = −44…+44 mm.
- A 5 mm negative-side cheek, y = −33…−28 mm.
- A 5 mm positive-side cheek, y = +28…+33 mm.
- Four M6 placeholder stacks at x = 112/130 mm and y = −36/+36 mm: Ø6 mm shafts from z = −17.5…+9.5 mm, low-profile Ø11 mm heads from z = +9.5…+11 mm, and nuts from z = −17.5…−13 mm.
- Four Ø6.5 mm clearance bores in each cap, plus four Ø11.5 mm low-profile head recesses in the top cap. The recesses are 1.5 mm deep and leave 1.5 mm nominal material below them.

The nominal side-cheek to beam gap is 1 mm on each side. The cap faces touch the beam proxy at their nominal top and bottom faces. With Ø6.5 mm holes, the nearest nominal cap-edge margin is 4.75 mm in both the axial and width directions. These are only geometric assumptions; they are not tolerance specifications.

## 3. Lateral support bridge interface

Two bridge rails leave the clamp near its distal end and overlap the existing 14 × 14 mm stationary support booms in all three axes:

- Positive-Y bridge: x = 128…162 mm, y = +42…+60 mm, z = −19…−5 mm.
- Negative-Y bridge: x = 128…162 mm, y = −60…−42 mm, z = −19…−5 mm.

The bridge rails have 13 mm of axial overlap with their support booms, 13 mm of lateral overlap on the extension side (about 13 mm on the retraction side), and 14 mm of vertical overlap. Two 10 mm-long link webs join the rails back into the cap region; they overlap both the bridge and top cap in all three axes. The extension and retraction root-return-block housings remain in place.

The independent reopen screen measured these nominal AABB gaps and contact overlaps in the beam-root frame:

| Interface | Minimum gap |
|---|---:|
| Positive bridge to extension root-return housing | 1.00 mm |
| Negative bridge to retraction root-return housing | 1.00 mm |
| Clamp axial end to either root-return housing | 4.00 mm |
| Negative side cheek to beam side | 1.00 mm |
| Positive side cheek to beam side | 1.00 mm |
| Top/bottom cap to beam | nominal contact |

AABB intersection of the bridge/boom and bridge-link/cap pairs now proves that the CAD envelopes actually touch/overlap rather than merely appear connected. The remaining 1 mm bridge-to-return-housing gaps are tight packaging margins, not manufacturing tolerances. Geometric overlap does not specify whether the real connection will be welded, bolted or machined, and it does not establish local strength, rope fleet-angle clearance or maintenance access.

## 4. Reopened scene validation

The independent validator opens the saved `.blend` file rather than relying only on the build-time checks. It confirms:

- The saved scene hash matches the build report, and the parent scene is unchanged.
- The root-clamp collection contains 20 generated meshes.
- All 20 meshes are closed, single-component and positive-volume.
- All generated parts are parented to the front-left yaw rotor.
- Four bolt shafts, four low-profile heads and four nut placeholders are present. Each shaft spans both cap interfaces, the head is flush with the 3 mm top cap, and the nut sits below the bottom cap.
- Both cap meshes retain four Ø6.5 mm clearance bores; the top cap also has four Ø11.5 mm head recesses with 1.5 mm nominal residual thickness.
- The two root-return-block housings remain present.
- Both bridge rails overlap their respective 14 × 14 mm support booms in X/Y/Z (about 13 × 13 × 14 mm).
- Both link webs overlap their bridge rail and the top cap in X/Y/Z.
- The nominal 1 mm side and bridge/housing gaps, 4 mm clamp/housing axial gap and 4.75 mm minimum clearance-hole edge margin are reproduced on reopen.
- The scene is saved at frame 121 (full extension).

The independent validation status is `ROOT_CLAMP_SCENE_REOPENED_GEOMETRY_AND_INTERFACE_SCREEN_PASSED_STUDY_ONLY`. A separate 21-frame proxy screen also reports zero Mecanum, rail/access or underbody collisions for the 20 clamp meshes; the minimum underbody proxy margin is 3.50 mm. This is a proxy-only screen, not a production-vehicle fit certification.

## 5. What this does not prove

This is not a qualified clamp or a released mechanical joint. The M6 items are placeholders; the low-profile head/recess dimensions are packaging assumptions, not a selected fastener standard. No bolt grade, grip length, thread engagement, torque, preload, friction coefficient, anti-slip capacity or fatigue life has been selected or calculated. No local beam-wall stress, clamp bending, bridge bending, fastener-group action, contact-pressure distribution, fretting, weld detail or FEA is included.

The beam itself is still a packaging proxy. Its real cross-section, internal guide channels, wall thickness, material, surface condition and allowable clamp pressure must be measured before a clamp concept can be engineered. The nominal zero-clearance cap faces and 1 mm side gaps are not manufacturing tolerances.

This original collar-only scene predates the later positive-axial-stop candidate. In this scene, axial retention still depends on friction. The follow-on `compact-v2-distal-reeving-positive-axial-stop-study-v1.md` introduces a separate U-shaped M5/M6 bolted reaction bracket that bypasses friction kinematically; its fastener capacities remain unqualified. The bridges are still only packaging envelopes, and the connection into the distal block plates and full rope reaction path needs detail design. The full route, sheave grooves, rope terminations, equalization, tensioning and load cases remain open.

This scene covers one front-left arm only. No dynamic yaw-angle envelope, loaded motion, eight-arm replication, structural release, manufacturing release or vehicle lifting is authorized.

## 6. Evidence files

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_distal_reeving_root_clamp_interface_study_v1.py`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_distal_reeving_root_clamp_interface_study_v1.py`
- New scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_root_clamp_interface_study_v1.blend`
- Build report: `cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1.json`
- Reopen validation: `cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1_validation.json`
- Render: `assets/renders/compact_v2_distal_reeving_root_clamp_interface_study_v1/root_clamp_lateral_bridge_closeup.png`
- Vehicle proxy clearance screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_root_clamp_vehicle_clearance_v1.py` and `cad/reports/robot/compact_v2_distal_reeving_root_clamp_vehicle_clearance_v1.json`
- Tests: `tests/test_compact_v2_distal_reeving_root_clamp_interface_study_v1.py`, `tests/test_compact_v2_distal_reeving_root_clamp_vehicle_clearance_v1.py`
- Clamp friction/load-transfer sensitivity screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_clamp_friction_load_transfer_v1.py` and JSON/CSV under `simulation/results/`
- Load-transfer note: `docs/mechanical/compact-v2-distal-reeving-clamp-friction-load-transfer-screen-v1.md`
