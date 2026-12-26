# Compact V2 — external axial-key to M6 cheek-screw transfer screen (V1)

**Status:** elastic bolt-group demand screen only. No M6 grade, preload, torque or joint capacity is selected.

## Purpose

The external axial keys are integrated into the two clamp side cheeks. Those cheeks connect to the clamp tie straps through two M6 screws per side. The preceding axial-key study resolved key reactions but did not pass those loads through the M6 joint. This screen performs that transfer using the key reaction vectors and the current cheek/screw geometry.

## Geometry and assumptions

Each cheek has two M6 tapped holes at X = 110 and 130 mm, with the screw axes along Y and Z = +3.5 mm. The cheek spans Y = 28…36 mm on the positive side and −36…−28 mm on the negative side. The reference plane for thread engagement is assumed at the middle of that 8 mm cheek thickness (Y = ±32 mm).

The key-centre line is at Z = −1 mm in axial-key V2; the vertical eccentricity to the M6 screw line is 4.5 mm. Key Y coordinates are ±25.85 mm, giving a nominal inboard-to-thread-plane offset of 6.15 mm. M6 spacing is 20 mm (3.33D), below the generic 4D spacing guide previously noted; this remains a layout concern.

For each side, the two key force vectors are summed and their moments are computed about the M6 group centroid. Equal screw stiffness is assumed. The model distributes direct X shear, a Z-shear couple to resist moment about Y, and axial Y tension/compression to resist moment about Z. The symmetric pair produces zero residual Mx in the source cases, but this is explicitly retained in the report so any non-zero value would be visible.

## Critical hypothetical case

The inherited high sensitivity scenario is 250 N per cable strand, reaction factor 6, one-side-heavy retraction. The loaded negative-side cheek receives approximately:

- total key axial force: 3,156.1 N;
- moment about the M6 group Y-axis: −14,202.5 N·mm;
- moment about the M6 group Z-axis: −14,220.7 N·mm.

The two M6 screws on that side each receive:

| Demand per screw | Result |
|---|---:|
| X shear | 1,578.1 N |
| Z shear | ±710.1 N |
| resultant shear | 1,730.5 N |
| axial Y load | +711.0 N tension on one screw; −711.0 N compression/contact on the other |
| thread-root nominal shear stress | 96.71 MPa |
| thread-root nominal axial tension stress | 39.74 MPa on the tension screw |
| thread-root combined von Mises demand | 172.15 MPa maximum |

Using the NASA RP-1228 empirical thread-pullout approximation with an assumed 8 mm engagement, the tensile screw's internal-material shear strength required at a screening factor of 2 is approximately 31.73 MPa. This is a sensitivity calculation only. The 8 mm engagement is the entire nominal cheek thickness, before allowance for incomplete threads, entry chamfer, runout or manufacturing tolerance.

## Equilibrium checks

All 90 source key-group cases are transferred to both cheeks and their two M6 screws, giving 1,080 per-screw/per-screening-factor rows. The computed two-bolt group reactions close the in-plane force and moment balance for each cheek to numerical precision:

- force errors are zero in the stored calculations;
- moment-about-Y/Z error is below `1.9×10⁻¹² N·mm`;
- Mx residual is zero for the symmetric key-pair geometry in these source cases.

This verifies the algebraic distribution, not the actual mechanical joint. The model assumes both bolts engage with equal stiffness and that the cheek/strap bearing faces provide the compression reaction.

## Limitations

- Cable tensions and block reaction factors remain hypothetical; no continuous-rope force-vector model or measured line tension is available.
- The effective M6 threaded-plane location is assumed at the middle of the 8 mm cheek. Actual thread engagement, contact plane, head/strap stack and runout are not dimensioned.
- Clearance, preload and cheek flexibility can produce unequal load sharing; the equal-stiffness model may understate a single-fastener peak.
- No local cheek bending, strap bearing, M6 hole bearing/tear-out, prying, face-contact pressure, fatigue, corrosion or nonlinear contact is evaluated.
- The M6 root-area stresses are nominal demand values; no fastener class or allowable is selected.
- The key, cheek and bridge remain proxy geometry. Physical section and materials are not verified.

The next step is to establish the actual cheek/strap interface stiffness and contact footprint, then check local bearing/tear-out and fatigue with the real materials and fastener specification. No loaded movement, vehicle lifting, structural or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_root_axial_key_m6_transfer_v1.py`
- JSON: `simulation/results/compact_v2_external_root_axial_key_m6_transfer_v1.json`
- CSV: `simulation/results/compact_v2_external_root_axial_key_m6_transfer_v1.csv`
- Tests: `tests/test_compact_v2_external_root_axial_key_m6_transfer_v1.py`
- Key group input: `simulation/results/compact_v2_external_root_axial_key_group_demand_v1.json`
- M6 geometry source: `cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json`
