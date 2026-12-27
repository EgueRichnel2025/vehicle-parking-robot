# Compact V2 — external axial-key cap interlock V3

**Status:** independent CAD reopen, discrete telescope clearance, selected vehicle-proxy envelope and exact mortise/headwell void-separation checks passed. Structural strength, actual fastener fit and manufacturing release remain open.

## Why V3 was created

The V2 upper-cap/cheek interlock had two remaining geometric concerns:

1. The top mortise and the M6 headwell were slightly overlapping in their projected plan geometry (nominal land about −0.0115 mm), because their Z ranges overlap by 1.25 mm.
2. The original Ø11.5 mm headwell was smaller than the 11.54 mm across-corners value stored in the source hardware report, although the saved head meshes were simplified Ø11 mm cylinders.

V3 moves the cheek tongues and cap mortises 1 mm inboard and increases the M6 headwell diameter to Ø12 mm, including through the 2 mm roof doubler.

## V3 geometry changes

| Parameter | V2 | V3 |
|---|---:|---:|
| Tongue/mortise centre | |Y| = 30.5 mm | |Y| = 29.5 mm |
| Upper/lower cap mortise count | 8 | 8 |
| M6 headwell diameter | Ø11.5 mm | Ø12.0 mm |
| M6 shaft clearance | Ø6.5 mm | Ø6.5 mm |
| Cap outside top | Z = 13 mm | Z = 13 mm |
| Upper roof above blind mortise | 2.25 mm | 2.25 mm |
| Nominal X/Y/Z tongue clearance | 0.20/0.20/0.125 mm | 0.20/0.20/0.125 mm |

The four existing vertical M6 through-bolts remain at X = 112/130 mm and Y = ±36 mm. The two bridge links and two lateral rails remain Boolean-unified with the upper cap proxy. The V2 two-millimetre roof doubler is retained.

The inward mortise shift retains 0.5 mm nominal inboard cheek ligament at the 2 mm tongue width. The builder derives this as `29.5 − 2.0/2 − 28.0 = 0.5 mm` relative to the Y = 28 mm root-beam reference plane. This is a geometric stand-off only; it is not, by itself, a verified tear-out section or a strength-verified edge distance.

## Nominal land and head fit

With mortise centre |Y|=29.5 mm, mortise envelope 4.4 × 2.4 mm and a Ø12 mm headwell at the M6 axis |Y|=36 mm, the planar distance from the nearest mortise corner to the headwell centre gives a nominal residual land of **0.5215 mm** after subtracting the 6 mm headwell radius.

A separate exact Boolean audit recreates all four mortise and headwell cutter pairs against the saved V3 scene. It finds:

- four tested mortise/headwell pairs;
- zero exact cutter-volume intersections;
- minimum planar land 0.5215 mm for all four symmetric pairs.

This establishes nominal geometric separation in the proxy. It does not prove the remaining cap material has sufficient bending, bearing or fatigue capacity.

The Ø12 mm headwell provides nominal 0.23 mm radial clearance to the 11.54 mm source across-corners metadata, if that metadata is the true outer head envelope. The real fastener head type remains unselected, and socket/driver access is not validated.

## Independent CAD validation

The separate V3 reopen validator confirms:

- four primary structural solids are present, closed, single-component meshes with positive volume;
- all eight cheek tongues and eight cap mortises remain present;
- nominal tongue/mortise clearances remain positive;
- upper mortise roof remains 2.25 mm and the outside cap top is Z = 13 mm;
- all 12 M6 shaft/head/nut proxy meshes remain clear of both cap solids;
- the two cheeks fit both caps without solid interpenetration;
- the existing M6 centres and Ø6.5 mm shaft clearance pattern are preserved;
- 160 exact Boolean intersections against Stage 1 and Stage 2 at frames 1, 61, 121, 181 and 241 show zero collisions (32 tested pairs per frame).

The separate vehicle-envelope audit includes 14 selected front chassis/underbody/body proxies, including hidden keep-out volumes. It finds zero AABB overlaps; the nearest selected proxy is the front yaw-bearing housing at 108 mm AABB distance. This is not a full vehicle or dynamic-yaw clearance certification.

## V3 tolerance screen

The nominal land is sensitive to relative XY position and feature-size tolerances. A separate worst-case sensitivity screen uses independent errors for the mortise and headwell centres, mortise size growth and headwell diameter growth.

For an illustrative ±0.01 mm per-feature XY position band, ±0.01 mm mortise-size band and ±0.01 mm headwell-diameter band, the worst-case residual land is about **0.483 mm**, the inboard cheek ligament about **0.475 mm**, and radial head clearance to the 11.54 mm metadata envelope about **0.22 mm**. These remain positive but reduce the nominal margins. This is a tolerance sensitivity example, not a released machining specification.

The rounded-root-flare V2 concept is now subject to an explicit source/scene provenance gate (`ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED`); the earlier under-sampled contour cannot be treated as a validated rounded rectangle. Any report with a mismatched scene hash is stale. See `compact-v2-external-axial-key-rounded-root-flare-profile-integrity-v1.md`.

The sharp-sided V1 root-flare workstreams and the separately gated rounded V2 profile are consolidated in `compact-v2-external-axial-key-root-flare-decision-record-v1.md`. The register distinguishes geometric verification, analytical load sensitivity and the absence of structural/manufacturing release.

## Follow-on V3 fit, contact and tool-access screens

The geometry revision has since received several independent sensitivity studies. They are retained as screening evidence, not design release:

- The four-tongue elastic group model covers 180 cheek-group cases and 2,160 per-tongue rows. Its full-contact worst nominal projected-face demand is about 169.9 MPa; a separate partial-engagement point-support case reaches 5.704 kN and 672.3 MPa. These are idealized model outputs, not local finite-element stresses or material capacities. See `compact-v2-external-axial-key-v3-tongue-group-demand-v1.md` and `compact-v2-external-axial-key-v3-tongue-contact-sequence-screen-v1.md`.
- Combined feature-position and size tolerance screening covers 126 V3 fit cases. At hypothetical ±0.01 mm position and ±0.01 mm size bands, the Z one-sided gap ranges from 0.095 to 0.155 mm; the across-interface spread is 0.06 mm. See `compact-v2-external-axial-key-v3-tongue-fit-tolerance-screen-v1.md`.
- The V3 selective-shim sweep covers 768 cases. One illustrative parameter set (±0.05 mm position, ±0.01 mm size, 0.025 mm shim increment and ±0.005 mm measurement uncertainty) gives a 0.035 mm conservative residual bound. It is not a released tolerance or shim schedule. See `compact-v2-external-axial-key-v3-selective-shim-stack-screen-v1.md`.
- The M6 axial tubular-tool screen covers 80 envelopes. With the inherited 11.54 mm across-corners head metadata and 0.05 mm inner radial clearance, only 0.18 mm radial tool-wall thickness remains before nominal contact with the Ø12 mm bore. The actual through-bolt head and installation tool are still unselected. See `compact-v2-external-axial-key-v3-m6-axial-tool-access-screen-v1.md`.
- The tongue-root nominal section screen evaluates 2,700 support subsets. The simple 4 × 2 mm rectangle gives 444.5 MPa corner-normal proxy under the full-contact worst case and 1,519.5 MPa for a compatible two-tongue partial-contact point-support case. The latter is particularly sensitive to the idealized contact assumptions; this is not a physical stress prediction. See `compact-v2-external-axial-key-v3-tongue-root-section-demand-screen-v1.md`.
- A relative-stiffness sweep evaluates 14,580 four-tongue load-sharing cases. With normalized support-stiffness factors from 0.5 to 2 (maximum ratio 4:1), the nominal root-normal proxy reaches 653.6 MPa (1.47× the equal-stiffness result for the same wrench); the maximum amplification in a separate lower-load case is 1.58×. All-equal stiffness reproduces the existing group screen exactly. This remains a linear rigid-body point-spring sensitivity, not measured joint stiffness or physical contact validation. See `compact-v2-external-axial-key-v3-tongue-stiffness-imbalance-screen-v1.md`.
- A separate tapered-root-flare CAD concept adds eight 5×3 mm root footprints with matching 5.4×3.4 mm lower mortise-entry reliefs. Four modified solids remain closed, cheek/cap and M6 exact intersections are zero, and 160 discrete moving-stage checks across five frames show no collision. The relief leaves a 0.60 mm web between X stations and 0.95 mm Z separation to the M6 headwell start. This geometry has not been strength-qualified and does not replace the V3 baseline. See `compact-v2-external-axial-key-tapered-root-flare-cad-study-v1.md`.
- The sharp-sided V1 flare now has a separate geometry-derived anisotropic beam-compliance load-sharing screen across 180 V3 cheek-group wrenches. It models axial compliance, bending and transverse shear, and compares against the saved equal-isotropic point-support reactions. It remains an analytical sensitivity (not FEA) and holds the source wrenches fixed. See `compact-v2-external-axial-key-tapered-root-flare-anisotropic-load-share-v1.md`.
- A second study independently varies each of the four sharp V1 tongue section sizes at normalized scales 0.95/1.00/1.05, recalculating its beam stiffness from section geometry. It evaluates 14,580 cases across the 180 V3 source wrenches and reports both absolute root demand and amplification relative to equal geometry. The scale factors are illustrative, not drawing tolerances. See `compact-v2-external-axial-key-tapered-root-flare-geometry-variation-v1.md`.
- The sharp V1 all-telescope audit checks all 16 saved stage proxies at five discrete frames (1,280 clamp/stage pairs); the vehicle audit checks 14 selected vehicle proxies at the saved study frame. Both are discrete proxy-envelope screens only. See `compact-v2-external-axial-key-tapered-root-flare-all-telescope-envelope-v1.md` and `compact-v2-external-axial-key-tapered-root-flare-vehicle-envelope-v1.md`.
- A higher-resolution sharp V1 telescope audit now checks all 241 integer frames of the saved animation: 61,696 pairs and 377 exact Boolean checks, with no exact collision above 0.001 mm³. Its tightest positive AABB gap is 1.20 mm at frame 69; it does not prove sub-frame continuous clearance. See `compact-v2-external-axial-key-tapered-root-flare-all-frame-envelope-v2.md`.
- A separate yaw sensitivity screen checks all 16 clamp/fastener proxies against 14 selected vehicle proxies at 91 integer-degree offsets from 0° to 90° relative to the saved −90° rotor pose. No AABB overlap is found; the minimum positive AABB distance is 75.64 mm. The yaw span is an exploratory scenario, not an established operating range or hard-stop definition. See `compact-v2-external-axial-key-tapered-root-flare-yaw-envelope-v1.md`.
- The sharp V1 M6 service screen checks four assumed straight 5 mm AF hex-key corridors against four structural clamp solids. It does not qualify the actual fastener head, engagement or torque-tool swing. See `compact-v2-external-axial-key-tapered-root-flare-m6-tool-access-v1.md`.
- Root-section trade-off studies evaluate six uniform root-size candidates and nine independent X/Y candidates, re-solving 180 source groups for each candidate. Their positive residual web values are geometric only, not strength limits. See `compact-v2-external-axial-key-tapered-root-flare-section-tradeoff-v1.md` and `compact-v2-external-axial-key-tapered-root-flare-xy-tradeoff-v1.md`.
- A partial-contact screen enumerates 2,700 non-empty tongue subsets: 1,260 are wrench-compatible and 1,440 incompatible under its least-squares numerical criterion. It is not a unilateral contact solver. A three-threshold SVD study finds the numerical rank and compatibility labels invariant across 1e-12, 1e-10 and 1e-8. See `compact-v2-external-axial-key-tapered-root-flare-partial-contact-v1.md` and `compact-v2-external-axial-key-tapered-root-flare-rank-tolerance-v1.md`.
- A rounded-corner successor adds plan radii 0.4/0.2 mm to the root/body and 0.6 mm to each lower entry relief. The first sequential-union attempt was rejected after a non-manifold result; the corrected builder batches all four flare shells into one exact cheek UNION. The independent reopen validator then passed: four solids manifold, all cheek/cap and M6 proxy intersections zero, and 160 exact moving-stage pairs collision-free. Its 0.60 mm cap web remains unqualified. See `compact-v2-external-axial-key-rounded-root-flare-cad-study-v2.md`.
- An all-telescope stage audit for the rounded-corner concept screens 1,280 clamp/stage pairs at five frames, covering all 16 saved stage proxies (front/rear, four corners, both stages). 1,271 pairs have disjoint AABBs; the nine remaining pairs receive exact Boolean intersections, all zero. This is still discrete proxy geometry, not continuous yaw or loaded clearance. See `compact-v2-external-axial-key-rounded-root-flare-all-telescope-envelope-v1.md`.
- The rounded-root-flare clamp's four structural solids were also checked against fourteen selected front vehicle proxies at frame 121: 56 AABB pairs, zero overlaps. The nearest selected proxy remains the yaw-bearing housing at 108 mm; minimum positive axis gaps across the set are X=93, Y=10.6 and Z=57.5 mm. This is selected-proxy evidence only. See `compact-v2-external-axial-key-rounded-root-flare-vehicle-envelope-v1.md`.

Regression evidence: all **194 tests** matching the axial-key studies pass, and the full repository suite now passes **1,289 tests** (including the V3 tongue-root, stiffness, flare-sizing and separate CAD-concept tests). The new V3 sensitivity, Blender builder and independent validator scripts pass Python bytecode compilation. A local FEA/meshing solver was not available on the target PC, so the section-demand calculations remain analytical proxies. Passing software or Boolean checks do not establish physical strength, fastener fit or manufacturing readiness.

## What remains unresolved

- The 0.5 mm nominal inboard cheek ligament is small and has no net-section, bearing, edge-tear-out, local bending or fatigue calculation.
- The 0.5215 mm nominal land between the mortise and Ø12 headwell is geometry only; local three-dimensional stress and machining tolerance remain unverified.
- The 11.54 mm source head metadata is not reconciled to a selected physical fastener drawing. The saved head meshes are simplified cylinders.
- The headwell continues to the outside Z = 13.1 mm, leaving the head proxy recessed about 2 mm below the cap surface. Socket/driver access and tool swing are not validated.
- The bridge monolith is Boolean-unified proxy geometry, not a selected one-piece machining, forming or weldment process.
- Dynamic yaw, continuous swept motion, full vehicle coverage, loaded deflection and cable-force validation remain open.
- All inherited cable-force and group-demand values remain hypothetical sensitivities.

No structural release, loaded operation, vehicle lifting or manufacturing release is authorized.

## Evidence

- Base builder: `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_interlock_study_v3_base.py`
- Base validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_interlock_study_v3_base.py`
- Final builder: `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_interlock_study_v3.py`
- Final validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_interlock_study_v3.py`
- Vehicle audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_cap_vehicle_envelope_v3.py`
- Exact cutter audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.py`
- Tolerance screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_land_tolerance_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3.blend`
- Render: `assets/renders/compact_v2_external_axial_key_cap_interlock_study_v3/external_axial_key_cap_interlock.png`
- Build/validation/vehicle/land/tolerance reports: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3*.json`, `cad/reports/robot/compact_v2_external_axial_key_cap_vehicle_envelope_v3.json`, `cad/reports/robot/compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.json`, `simulation/results/compact_v2_external_axial_key_v3_land_tolerance_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_cap_interlock_study_v3.py`, `tests/test_compact_v2_external_axial_key_cap_vehicle_envelope_v3.py`, `tests/test_compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.py`, `tests/test_compact_v2_external_axial_key_v3_land_tolerance_v1.py`
