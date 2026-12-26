# Compact V2 — positive axial-stop joint strength screen (V1)

**Status:** parametric demand and geometric sensitivity screen only. No material or fastener grade is selected, and no joint capacity is qualified.  
**Scope:** front-left root bracket, existing M5 root bolt group, M6 clamp-side screws, backing plate and twin tie straps.

## 1. Why the screen was expanded

The positive-stop concept created a load path that does not depend on collar friction alone. The next question is not simply whether the bolts are strong enough: the actual failure modes depend on the fastener shear plane, material thickness, thread engagement, hole-edge distances and the direction of joint separation.

The M6 screws are oriented across the beam width (Y), while the nominal support reaction is along the beam axis (X). The current idealized reaction therefore puts the M6 screws primarily in transverse shear and puts the strap/cheek interfaces in bearing. Thread pull-out is a separate potential failure if the joint pries apart and loads the screws axially along Y; that separating load has not yet been derived.

The current cable scene is not a full continuous-rope topology. Line tensions and the 2/4/6 block-reaction multipliers remain sensitivity inputs rather than established design loads.

## 2. Geometry updates from edge-distance screening

The initial root-bracket model was adjusted to give more material around the fastening holes while retaining the existing M5 hole coordinates:

| Feature | Updated envelope | Minimum centreline-to-edge distance | 1.5D screening value |
|---|---|---:|---:|
| M5 backing plate, Ø5.5 clearance holes | x = −1…39 mm | 8.00 mm | 7.50 mm |
| M6 tapped cheek, nominal Ø6 thread | x = 100…140 mm | 10.00 mm | 9.00 mm |
| M6 tie strap, Ø6.5 clearance holes | x = 32…140.75 mm | 10.75 mm | 9.75 mm |

The M5 root hole centres in the beam itself remain 7 mm from the leading beam edge. For a nominal 5 mm fastener this is 0.5 mm short of the 7.5 mm (1.5D) screening distance. The beam hole location is inherited from the earlier root interface; changing it requires revisiting the beam/pad interface rather than silently moving only the backing-plate holes.

The two M6 screws in each strap have 20 mm pitch, or 3.33D. NASA RP-1228 describes 4D as a nominal fastener spacing guideline; the current 20 mm pitch is below that nominal guidance and needs a joint-layout review. It is not treated as an automatic failure criterion.

The 1.5D edge distance is a general design guideline from NASA RP-1228, not a substitute for the applicable design code, material-specific bearing/tear-out calculations, or a qualified joint design.

## 3. Load cases and idealized calculations

The screen reconstructs the 90 sensitivity cases from the preceding bolt-group demand study:

- Rope line tension: 5–250 N per strand.
- Fixed-block reaction factors: 2, 4 and 6.
- Balanced, 50% imbalance and one-side-heavy cases.

The M5 root bolt group uses the actual 24 × 30 mm hole pattern and the same elastic direct-plus-torsional shear distribution as the preceding study. The M6 load share is split equally between two screws per strap. Both M5 and M6 screw shear stresses are reported using the gross shank area and the basic external-thread root area, because the actual shear-plane location relative to thread runout has not been selected.

Bearing demand uses the nominal `F/(d·t)` screen. The beam bearing demand is shown over effective wall-thickness sensitivities of 1.5, 2, 3, 4 and 16 mm because the current 16 mm solid-looking beam envelope does not establish the real load-bearing wall thickness.

The strap net-section proxy subtracts a Ø6.5 mm M6 hole from the 16 mm strap height. The backing-plate net-section proxy subtracts two Ø5.5 mm holes from its 82 mm width. Neither calculation represents local stress concentrations, hole ovalization or a detailed plate model.

## 4. Reference demands at 250 N/strand and factor 6

| Demand | Balanced | 50% imbalance | One-side-heavy |
|---|---:|---:|---:|
| Total root-group shear | 3,000 N | 3,000 N | 3,000 N |
| Root-group torsion | 0 N·mm | 48,000 N·mm | 96,000 N·mm |
| Maximum M5 bolt shear | 750 N | 1,298 N | 1,894 N |
| Maximum M5 gross-shank shear stress | 38.2 MPa | 66.1 MPa | 96.5 MPa |
| Maximum M5 thread-root shear stress | 59.1 MPa | 102.3 MPa | 149.3 MPa |
| Maximum M6 screw shear | 750 N | 1,125 N | 1,500 N |
| Maximum M6 gross-shank shear stress | 26.5 MPa | 39.8 MPa | 53.1 MPa |
| Maximum M6 thread-root shear stress | 41.9 MPa | 62.9 MPa | 83.8 MPa |
| Maximum tie-strap net axial stress | 31.6 MPa | 47.4 MPa | 63.2 MPa |

For the one-side-heavy case, nominal bearing screens are:

| Location | Calculated demand |
|---|---:|
| M5 backing plate, 4 mm | 94.7 MPa |
| M5 adapter pad, 5 mm nominal plate | 75.8 MPa |
| M5 beam, 1.5 mm effective wall | 252.5 MPa |
| M5 beam, 2 mm effective wall | 189.4 MPa |
| M5 beam, 3 mm effective wall | 126.3 MPa |
| M5 beam, 4 mm effective wall | 94.7 MPa |
| M5 beam, full 16 mm envelope | 23.7 MPa |
| M6 strap, 5 mm | 50.0 MPa |
| M6 cheek, 8 mm | 31.3 MPa |

The beam wall-thickness sensitivity is particularly important: the same bolt demand produces very different bearing stress depending on whether the physical beam is a thin-wall section or a solid block. The CAD envelope cannot resolve that without measured section data.

## 5. M6 tapped-thread pull-out — separate axial-prying scenario

NASA RP-1228 gives an empirical tapped-hole pull-out approximation:

`P = π × dm × Fs × Le / 3`

where `dm` is approximately the thread pitch diameter, `Fs` is the material shear stress, and `Le` is effective thread engagement. The one-third factor is empirical and accounts for thread mismatch; the manual explains that ideal perfectly matched threads would use one-half instead.

For the M6×1 basic pitch diameter of approximately 5.35 mm and the nominal 8 mm cheek thickness, the sensitivity capacities are:

| Assumed internal-material shear strength | Approximate axial pull-out per M6 screw |
|---|---:|
| 25 MPa | 1.12 kN |
| 40 MPa | 1.79 kN |
| 50 MPa | 2.24 kN |
| 75 MPa | 3.36 kN |
| 100 MPa | 4.48 kN |
| 150 MPa | 6.72 kN |
| 200 MPa | 8.96 kN |

For a hypothetical axial prying/separation load of 1.5 kN on one M6 screw, with 8 mm effective engagement, the required internal-material shear strength would be approximately:

| Screening factor | Required shear strength |
|---|---:|
| 1.5 | 50.2 MPa |
| 2.0 | 66.9 MPa |
| 3.0 | 100.4 MPa |

This is not the same load as the 1.5 kN transverse M6 screw shear in the one-side-heavy case. The current model has not derived any axial prying force along the screw axis. The 8 mm engagement is also an upper-bound geometric concept: tap lead, incomplete first/last threads, chamfer, thread class and manufacturing tolerances may reduce effective full-thread engagement.

## 6. Geometry guidance versus actual capacity

The backing plate and both M6 interfaces now meet the nominal 1.5D centreline-to-edge screening distance. The existing beam root M5 hole remains 0.5 mm below that guideline, and the M6 pitch remains below the manual's nominal 4D spacing. The manual also notes that fastener-group load sharing is affected by clearance and positional tolerances; the present elastic equal-sharing model therefore remains an approximation.

No fastener grade, parent material, shear allowable, bearing allowable, preload or safety factor has been selected. No thread class, actual tap engagement, thread runout, shoulder length or locking detail has been fixed. Gross and thread-root shear are demand estimates only; no bolt capacity or combined interaction check is claimed.

## 7. Next engineering blockers

1. Measure the actual outer beam section and effective material thickness at the four M5 root holes. The beam bearing/edge tear-out detail is currently the most important geometry uncertainty.
2. Define the continuous-rope topology and solve the actual vector resultants at both fixed blocks. This replaces the arbitrary 2/4/6 multipliers and 5–250 N/strand assumptions.
3. Specify M5 and M6 fastener type/grade and locate the shear planes relative to smooth shanks and threads. The current M6 shear-plane/thread-runout arrangement is not specified.
4. Derive any out-of-plane prying or separation load on the M6 screws before treating the tapped-hole pull-out numbers as a real load case.
5. Check bearing, edge tear-out, net-section, block shear, backing-plate bending, cheek bending, strap bending, bolt-group interaction, fatigue and local beam/pad flexibility with verified material allowables.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## 8. Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.py`
- JSON: `simulation/results/compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.json`
- CSV: `simulation/results/compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.csv`
- Test: `tests/test_compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.py`
- Geometry builder: `simulation/experiments/mechanical-design/build_compact_v2_distal_reeving_positive_axial_stop_study_v1.py`
- Reopen validator: `simulation/experiments/mechanical-design/validate_compact_v2_distal_reeving_positive_axial_stop_study_v1.py`
- Vehicle proxy screen: `cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_vehicle_clearance_v1.json`

## 9. Engineering reference

Richard T. Barrett, *Fastener Design Manual*, NASA Reference Publication 1228 (1990), especially the section “Calculating Pullout Load for Threaded Hole” and the “Fastener Edge Distance and Spacing” guidance. The pull-out equation and edge-distance guidance are empirical/general engineering guidance and must be reconciled with the selected fastener/material standards for the final design.
